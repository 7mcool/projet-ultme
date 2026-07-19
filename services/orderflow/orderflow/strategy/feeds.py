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
    return (f"setup_id={s.zone_id}|side={s.side}|dir={s.direction}|entry={s.entry}|sl={s.sl}|tp={s.tp}"
            f"|risk_pct={s.risk_pct}|armed=1|tf={s.tf}|confirm={s.confirm_mode}|score={s.confirm_score}"
            f"|pd={s.pd_side}|swept={1 if s.swept else 0}|block={block}"
            f"|generated={generated_ts}|expiry={expiry_ts}")


def write_feeds(bridge_dir: str, symbol: str, bias: Bias, setups: list[Setup],
                expiry_ts: int, block_reason: str = "", shadow_tags: set[str] | None = None) -> None:
    if not bridge_dir:
        return
    bias_txt = f"d1={bias.d1}|h4={bias.h4}|dir={bias.direction}|veto={1 if bias.veto else 0}|note={bias.note}"
    _atomic_write(os.path.join(bridge_dir, f"BIAS_{symbol}.txt"), bias_txt)

    seen: set[str] = set()
    uniq = [s for s in setups if not (s.zone_id in seen or seen.add(s.zone_id))]   # dedup défensif par setup_id
    generated_ts = int(time.time() * 1000)

    def _blk(s: Setup) -> str:
        # blocage compte (par symbole) prioritaire ; sinon SHADOW par brique si la mesure l'a désactivée (gate B1) :
        # l'ordre n'est PAS posé mais le setup reste écrit/mesuré. shadow_tags vide (défaut/observation) = aucun effet.
        if block_reason:
            return block_reason
        if shadow_tags and s.tag in shadow_tags:
            return "SHADOW_GATE"
        return ""

    lines = [poi_line(s, generated_ts, expiry_ts, block=_blk(s)) for s in uniq]
    _atomic_write(os.path.join(bridge_dir, f"POI_{symbol}.txt"), "\n".join(lines) + ("\n" if lines else ""))
