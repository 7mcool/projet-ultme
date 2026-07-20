"""DXY LIVE (synthétique) : le broker démo n'a PAS de symbole DXY tradable → on RECONSTRUIT l'indice dollar à
partir des barres H4 des majors déjà exportées par l'EA (BARS_<major>_H4.csv dans le bridge), et on écrit
BARS_DXY_H4.csv que `strategy/macro.py` consomme (EMA50 → biais dollar per-symbole).

Formule ICE Dollar Index (poids officiels), SEK indisponible (poids 4.2 %) → on l'omet (impact directionnel négligeable) :
  DXY = 50.14348112 · EURUSD^-0.576 · USDJPY^0.136 · GBPUSD^-0.119 · USDCAD^0.091 · USDCHF^0.036
On calcule DXY sur les CLOSE (et OPEN) alignés par timestamp ; high/low = enveloppe open/close (macro n'utilise que le close).
Lancé par cron (`python -m orderflow.strategy.dxy_synth`). Idempotent : réécrit le fichier à chaque passage.

BUG CORRIGÉ 20/07 — UNE major figée gelait TOUT le DXY : l'indice n'était calculé que sur l'INTERSECTION des
timestamps des 5 majors. Le 20/07 au matin, l'export GBPUSDm était bloqué à 00:00 ; l'intersection retombait
donc sur 00:00 et BARS_DXY_H4.csv se terminait 8 h dans le passé → macro.dxy_state renvoyait STALE et le
contexte dollar disparaissait de TOUS les symboles. Correction : on n'utilise que les majors dont la dernière
barre est FRAÎCHE (au plus une bougie de retard sur la plus fraîche), avec un MINIMUM de 3 majors, et on
JOURNALISE lesquelles ont été écartées (l'info remonte aussi dans SOURCES_STATUS.json, contrat K1).
"""
from __future__ import annotations

import logging
import os
import time

from ..config import settings
from . import bars as bars_mod

log = logging.getLogger("orderflow.strategy.dxy_synth")

# (symbole broker, exposant). Poids ICE officiels (hors SEK).
_LEGS = [("EURUSDm", -0.576), ("USDJPYm", 0.136), ("GBPUSDm", -0.119), ("USDCADm", 0.091), ("USDCHFm", 0.036)]
_K = 50.14348112
_H4_MS = 4 * 3600 * 1000
MIN_LEGS = 3               # en dessous, l'indice ne représente plus le dollar : on préfère ne rien écrire
MIN_BARS = 60              # profondeur minimale par major (EMA50 exploitable)

# Dernier état de reconstruction (lu par sources_index pour le détail du contrat K1).
# Volontairement un simple dict module : la reconstruction est un cron mono-processus.
LAST_BUILD: dict = {"ts": 0.0, "kept": [], "dropped": {}, "bars": 0}


def _dxy(prices: dict[str, float], legs: list[tuple[str, float]] | None = None) -> float | None:
    """Indice dollar sur les majors fournies. `legs` permet de recalculer sur un sous-ensemble
    (une major figée est écartée) — les exposants sont alors RENORMALISÉS pour conserver la même
    sensibilité globale, sinon un DXY à 3 majors bougerait deux fois moins et l'écart prix/EMA50
    (donc la « force » du dollar) serait mécaniquement sous-estimé."""
    use = legs if legs is not None else _LEGS
    if not use:
        return None
    scale = sum(abs(e) for _, e in _LEGS) / sum(abs(e) for _, e in use)
    v = _K
    for sym, exp in use:
        p = prices.get(sym)
        if not p or p <= 0:
            return None
        v *= p ** (exp * scale)
    return v


def select_legs(last_ts: dict[str, int], counts: dict[str, int],
                tolerance_ms: int = _H4_MS) -> tuple[list[str], dict[str, str]]:
    """(majors gardées, {major écartée: raison}). PUR → testable.

    Une major est écartée si son historique est trop court, ou si sa dernière barre a plus d'UNE
    bougie de retard sur la plus fraîche des majors (= export figé côté EA)."""
    dropped: dict[str, str] = {}
    usable = {}
    for sym, _ in _LEGS:
        if counts.get(sym, 0) < MIN_BARS:
            dropped[sym] = f"historique insuffisant ({counts.get(sym, 0)} barres)"
            continue
        usable[sym] = last_ts.get(sym, 0)
    if not usable:
        return [], dropped
    ref = max(usable.values())
    kept = []
    for sym, ts in usable.items():
        lag_h = round((ref - ts) / 3_600_000.0, 1)
        if ref - ts > tolerance_ms:
            dropped[sym] = f"export figé ({lag_h} h de retard)"
        else:
            kept.append(sym)
    kept.sort(key=lambda s: [x for x, _ in _LEGS].index(s))   # ordre stable = formule reproductible
    return kept, dropped


def last_build_detail() -> str:
    """Résumé lisible du dernier passage (pour le contrat K1 / le message de signal)."""
    kept, dropped = LAST_BUILD.get("kept") or [], LAST_BUILD.get("dropped") or {}
    if not kept and not dropped:
        return "jamais reconstruit"
    base = f"{len(kept)}/{len(_LEGS)} majors"
    if dropped:
        base += " · écartées : " + ", ".join(f"{s} ({r})" for s, r in sorted(dropped.items()))
    return base


def build(bridge_dir: str) -> int:
    """Reconstruit BARS_DXY_H4.csv depuis les majors FRAÎCHES. Retourne le nombre de barres écrites
    (0 si moins de MIN_LEGS majors exploitables — on préfère un DXY absent à un DXY faux)."""
    legs = {sym: {b.ts: b for b in bars_mod.read_bars(bridge_dir, sym, "H4")} for sym, _ in _LEGS}
    counts = {sym: len(m) for sym, m in legs.items()}
    last_ts = {sym: (max(m) if m else 0) for sym, m in legs.items()}
    kept, dropped = select_legs(last_ts, counts)
    LAST_BUILD.update(ts=time.time(), kept=list(kept), dropped=dict(dropped), bars=0)
    if dropped:
        log.warning("DXY synth : majors écartées %s", dropped)
    if len(kept) < MIN_LEGS:
        log.warning("DXY synth : seulement %d major(s) exploitable(s) (min %d) — pas de reconstruction",
                    len(kept), MIN_LEGS)
        return 0
    use_legs = [(s, e) for s, e in _LEGS if s in kept]
    common = set.intersection(*[set(legs[s]) for s in kept])   # timestamps présents pour les majors GARDÉES
    rows = []
    for ts in sorted(common):
        close = _dxy({sym: legs[sym][ts].close for sym in kept}, use_legs)
        opn = _dxy({sym: legs[sym][ts].open for sym in kept}, use_legs)
        if close is None or opn is None:
            continue
        hi, lo = max(opn, close), min(opn, close)
        rows.append((ts, opn, hi, lo, close))
    if len(rows) < MIN_BARS:
        log.warning("DXY synth : %d barres communes < %d — pas de reconstruction", len(rows), MIN_BARS)
        return 0
    rows = rows[-400:]                                            # même profondeur que l'EA (400 H4)
    path = os.path.join(bridge_dir, "BARS_DXY_H4.csv")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("ts;open;high;low;close;volume\n")
        for ts, o, h, l, c in rows:
            f.write(f"{ts};{o:.3f};{h:.3f};{l:.3f};{c:.3f};0\n")
    os.replace(tmp, path)
    LAST_BUILD["bars"] = len(rows)
    log.info("DXY synth écrit : %d barres, dernier close=%.3f (%s)", len(rows), rows[-1][4],
             last_build_detail())
    return len(rows)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    build(settings.crypto_bridge_dir)
