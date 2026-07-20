"""Écriture des feeds lus par l'EA : POI_<SYM>.txt (setups armés) + BIAS_<SYM>.txt. Écriture ATOMIQUE.

L'EA (src/OmniZoneExec.mqh : ZX_ReadPoi/ZX_SyncOrders) lit POI_<SYM>.txt et pose UN ordre LIMITE par
setup armé non bloqué ; il annule les pending dont le setup_id a disparu du feed (désarmé/expiré/mitigé).
"""
from __future__ import annotations

import os
import time

from .types import Bias, Setup


def _atomic_write(path: str, text: str) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def poi_line(s: Setup, generated_ts: int, expiry_ts: int, block: str = "") -> str:
    stable_expiry = int((s.meta or {}).get("expiry_ms") or expiry_ts)
    return (f"setup_id={s.zone_id}|side={s.side}|dir={s.direction}|entry={s.entry}|sl={s.sl}|tp={s.tp}"
            f"|risk_pct={s.risk_pct}|armed=1|tf={s.tf}|confirm={s.confirm_mode}|score={s.confirm_score}"
            f"|pd={s.pd_side}|swept={1 if s.swept else 0}|block={block}"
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
    stable = []
    for line in lines:
        stable.append("|".join(p for p in line.split("|")
                               if not p.startswith(("generated=", "score="))))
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
    # Le blocage COMPTE prime ; sinon on transmet celui du setup (ex. plafond par horizon). L'EA ne
    # pose donc pas un ordre qu'un garde-fou d'horizon retient, sans qu'on perde la mesure du setup.
    lines = [poi_line(s, generated_ts, expiry_ts, block=(block_reason or s.guard_reason or ""))
             for s in uniq]
    sig = _poi_signature(lines)
    now = time.time()
    if (_last_poi_sig.get(symbol) == sig
            and now - _last_poi_write.get(symbol, 0.0) < _HEARTBEAT_S):
        return                       # contenu utile inchangé ET battement récent → pas de réécriture
    _last_poi_sig[symbol] = sig
    _last_poi_write[symbol] = now
    _atomic_write(os.path.join(bridge_dir, f"POI_{symbol}.txt"), "\n".join(lines) + ("\n" if lines else ""))
