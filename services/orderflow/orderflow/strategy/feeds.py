"""Écriture des feeds lus par l'EA : POI_<SYM>.txt (setups armés) + BIAS_<SYM>.txt. Écriture ATOMIQUE.

L'EA (src/OmniZoneExec.mqh : ZX_ReadPoi/ZX_SyncOrders) lit POI_<SYM>.txt et pose UN ordre LIMITE par
setup armé non bloqué ; il annule les pending dont le setup_id a disparu du feed (désarmé/expiré/mitigé).
"""
from __future__ import annotations

import os
import time

from . import risk_guards as risk_guards_mod
from .types import Bias, Setup


def _atomic_write(path: str, text: str) -> None:
    tmp = path + ".tmp"
    # newline="\n" : l'EA compare les champs à l'ÉGALITÉ STRICTE (ZX_field ne trim pas) — sous
    # Windows le mode texte traduirait \n en \r\n et collerait un \r au dernier champ de chaque
    # ligne. Sur le VPS Linux (prod), octets identiques.
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def poi_line(s: Setup, generated_ts: int, expiry_ts: int, block: str = "",
             block_soft: str = "") -> str:
    """Ligne de feed lue par l'EA. Contrat L1/L2 (20/07) : deux champs de plus, le reste inchangé.
      order_kind = "limit" (scénario A, repli) | "stop" (scénario B, cassure confirmée)
      trigger    = prix de déclenchement du scénario B (0 si limite)
      block      = blocage DUR (l'EA n'ouvre pas ET annule l'ordre existant)
      block_soft = blocage SOUPLE (capacité du compte) : l'EA ignore ce champ, donc l'ordre déjà posé
                   SURVIT ; la raison reste écrite pour la lecture humaine et la mesure."""
    m = s.meta or {}
    stable_expiry = int(m.get("expiry_ms") or expiry_ts)
    order_kind = "stop" if str(m.get("order_kind", "limit")) == "stop" else "limit"
    try:
        trigger = float(m.get("trigger") or 0.0)
    except (TypeError, ValueError):
        trigger = 0.0
    # QUALITÉ transmise à l'EA (20/07) : elle ne change RIEN au plan, elle sert uniquement de
    # dérogation à la garde de rythme (« un bon signal passe quand même », décision utilisateur).
    try:
        q100 = int(m.get("score100") or 0)
    except (TypeError, ValueError):
        q100 = 0
    try:
        stars = int(m.get("stars") or 0)
    except (TypeError, ValueError):
        stars = 0
    return (f"setup_id={s.zone_id}|side={s.side}|dir={s.direction}|entry={s.entry}|sl={s.sl}|tp={s.tp}"
            f"|risk_pct={s.risk_pct}|armed=1|tf={s.tf}|confirm={s.confirm_mode}|score={s.confirm_score}"
            f"|pd={s.pd_side}|swept={1 if s.swept else 0}"
            f"|order_kind={order_kind}|trigger={trigger}"
            f"|block={block}|block_soft={block_soft}"
            f"|q100={q100}|stars={stars}"
            # UNE IDÉE = UNE POSITION : identifiant du scénario JUMEAU (A↔B de la même zone).
            # L'EA s'en sert pour ne jamais tenir les deux à la fois (leçon USDCHF du 21/07).
            f"|twin={m.get('twin', '')}"
            f"|generated={generated_ts}|expiry={stable_expiry}")


# Dernière empreinte UTILE écrite par symbole (anti-churn 2026-07-19) : on ne réécrit le POI que
# si le contenu qui GOUVERNE les ordres change (entry/sl/tp/armed/block…). Les champs volatils
# (`generated`, `score` order-flow) changent à chaque cycle sans conséquence exécutoire — les
# réécrire réveillait l'EA toutes les ~30 s pour rien.
# MAIS `generated` est AUSSI le battement de fraîcheur de l'EA (ZoneFeedMaxAgeMinutes=15 : une
# ligne plus vieille est PÉRIMÉE → annulation). Leçon du 19/07 23h07 : à force de ne plus écrire,
# le feed a « vieilli » et l'EA a tout annulé. → On réécrit aussi quand le dernier écrit date de
# plus de _HEARTBEAT_S (4 min, confortablement < 15 min).
_HEARTBEAT_S = 240.0
_last_poi_sig: dict[str, str] = {}
_last_poi_write: dict[str, float] = {}


def _poi_signature(lines: list[str]) -> str:
    # `block_soft` est INFORMATIF (l'EA ne l'exécute pas) : un compteur de capacité qui oscille ne
    # doit pas provoquer une réécriture à chaque cycle. Il est de toute façon rafraîchi au prochain
    # vrai changement ou au battement de fraîcheur (≤ 4 min).
    stable = []
    for line in lines:
        stable.append("|".join(p for p in line.split("|")
                               if not p.startswith(("generated=", "score=", "block_soft=",
                                                    "q100=", "stars="))))
    return "\n".join(stable)


def write_feeds(bridge_dir: str, symbol: str, bias: Bias, setups: list[Setup],
                expiry_ts: int, block_reason: str = "") -> None:
    if not bridge_dir:
        return
    bias_txt = f"d1={bias.d1}|h4={bias.h4}|dir={bias.direction}|veto={1 if bias.veto else 0}|note={bias.note}"
    _atomic_write(os.path.join(bridge_dir, f"BIAS_{symbol}.txt"), bias_txt)

    seen: set[str] = set()
    uniq = [s for s in setups if not (s.zone_id in seen or seen.add(s.zone_id))]   # dedup défensif par setup_id
    generated_ts = int(time.time() * 1000)
    # Le blocage COMPTE prime ; sinon on transmet celui du setup (ex. plafond par horizon).
    # LOT 2 : on TRIE désormais dur/souple (risk_guards.split_block). Un plafond de capacité
    # (cluster / horizon / exposition) ne part plus dans `block=` : il ne doit PAS faire annuler un
    # ordre déjà posé — il retient seulement la pose d'un NOUVEL ordre.
    lines = []
    for s in uniq:
        hard, soft = risk_guards_mod.split_block(block_reason, s.guard_reason or "")
        # « Ne pas poser un NOUVEL ordre » ≠ « annuler l'ordre existant ». Quand le cerveau SAIT
        # qu'aucun ordre n'est encore posé sur cette zone (meta["order_placed"] is False), une
        # raison de capacité peut redevenir un blocage dur : il n'y a RIEN à annuler, et l'EA
        # s'abstient simplement de poser. Dans le doute (flag absent), on reste SOUPLE — le défaut
        # doit protéger l'ordre déjà en place, c'est tout le sens du LOT 2.
        if soft and not hard and (s.meta or {}).get("order_placed") is False:
            hard, soft = soft, ""
        lines.append(poi_line(s, generated_ts, expiry_ts, block=hard, block_soft=soft))
    sig = _poi_signature(lines)
    now = time.time()
    if (_last_poi_sig.get(symbol) == sig
            and now - _last_poi_write.get(symbol, 0.0) < _HEARTBEAT_S):
        return                       # contenu utile inchangé ET battement récent → pas de réécriture
    _last_poi_sig[symbol] = sig
    _last_poi_write[symbol] = now
    _atomic_write(os.path.join(bridge_dir, f"POI_{symbol}.txt"), "\n".join(lines) + ("\n" if lines else ""))
