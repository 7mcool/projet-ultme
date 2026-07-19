"""Synergie des outils de contexte OMNI existants sur les setups zone-based.

Lit les feeds déjà produits par le VPS dans Common/Files et les combine EN SYNERGIE :
- Trading Central (AI_TC_<KEY>.txt : biais [-1,+1]) — MESURÉ : ALIGNED = meilleur edge OMNI (PF 1.27),
  CONTRA = veto (PF 0.705). → veto si TC fortement opposé au sens de la zone ; boost si aligné.
- TradingView (AI_TV_<KEY>.txt : note [-1,+1]) — 2e porte OR/veto (bande 0.5 = strong buy/sell officielle).
- Macro (AI_MACRO.txt), News (AI_NEWS.txt), Risk IA (AI_RISK.txt) — contexte / sizing / kill-switch.

Ancrage honnête : TC/TV = VETO/CONFIRM défensif + contexte (pas un prédicteur magique). Le filtrage
d'ENTRÉE par IA/ML reste mesuré NUL et exclu. Tout ce qui est incertain va au flux ÉTUDE (humain), pas
en durcissement aveugle de l'exécution.
"""
from __future__ import annotations

import os

from . import macro as macro_mod


def tc_key(symbol: str) -> str:
    """Clé feed (BTCUSD) depuis le symbole broker (BTCUSDm) : préfixe alphanumérique majuscule sans suffixe 'm'."""
    s = symbol.upper()
    if s.endswith("M"):
        s = s[:-1]
    return s


def _read_float(bridge_dir: str, name: str) -> float | None:
    try:
        with open(os.path.join(bridge_dir, name), "r", encoding="utf-8", errors="ignore") as f:
            txt = f.read().strip().split("|")[0].strip()
        return float(txt)
    except (OSError, ValueError):
        return None


def read_synergy(bridge_dir: str, symbol: str) -> dict:
    key = tc_key(symbol)
    # Macro DXY (indice dollar) mappé pour CE symbole ; repli sur AI_MACRO.txt si pas de lien/DXY absent.
    dxy = macro_mod.dxy_state(bridge_dir)
    sym_macro = macro_mod.symbol_macro(symbol, dxy)
    return {
        "tc": _read_float(bridge_dir, f"AI_TC_{key}.txt"),
        "tv": _read_float(bridge_dir, f"AI_TV_{key}.txt"),
        "macro": sym_macro if sym_macro is not None else _read_float(bridge_dir, "AI_MACRO.txt"),
        "macro_dxy": dxy,                                    # état dollar brut (contexte/affichage)
        "news": _read_float(bridge_dir, "AI_NEWS.txt"),
        # is not None (pas `or`) : un 0.0 par-symbole légitime (IA = risque nul) ne doit PAS retomber sur le global.
        "ai_risk": (lambda s: s if s is not None else _read_float(bridge_dir, "AI_RISK.txt"))(
            _read_float(bridge_dir, f"AI_RISK_{key}.txt")),
    }


def synergy_verdict(direction: int, syn: dict, contra_min: float = 0.30) -> dict:
    """Combine TC/TV en synergie. direction 1 long / -1 short.
    Retourne {veto, confidence, context} : veto si TC OU TV FORTEMENT opposé (mesuré perdant)."""
    tc = syn.get("tc")
    tv = syn.get("tv")
    veto = False
    reasons = []
    conf = 0.0

    if tc is not None:
        if tc * direction <= -contra_min:            # TC contre le sens, fort → veto (PF 0.705 mesuré)
            veto = True
            reasons.append(f"TC contra {tc:+.2f}")
        elif tc * direction >= contra_min:            # TC aligné fort → boost (PF 1.27 mesuré)
            conf += 0.4
            reasons.append(f"TC aligné {tc:+.2f}")
    if tv is not None:
        if tv * direction <= -0.5:                    # TV strong opposé → veto
            veto = True
            reasons.append(f"TV contra {tv:+.2f}")
        elif tv * direction >= 0.5:
            conf += 0.3
            reasons.append(f"TV aligné {tv:+.2f}")

    # Macro DXY : CONFLUENCE SOUPLE seulement (macro mesuré faible AUC≈0.5) → petit boost si aligné,
    # simple ANNOTATION si contra, JAMAIS de veto (ancrage honnête : le dollar ne pilote pas l'entrée).
    macro = syn.get("macro")
    if macro is not None:
        if macro * direction >= 0.30:
            conf += 0.15
            reasons.append(f"macro DXY aligné {macro:+.2f}")
        elif macro * direction <= -0.30:
            reasons.append(f"macro DXY contra {macro:+.2f} (info, pas de veto)")

    ctx = " · ".join(reasons) if reasons else "TC/TV neutres/absents"
    return {"veto": veto, "confidence": round(conf, 2), "context": ctx,
            "tc": tc, "tv": tv, "macro": syn.get("macro"), "macro_dxy": syn.get("macro_dxy"),
            "news": syn.get("news")}
