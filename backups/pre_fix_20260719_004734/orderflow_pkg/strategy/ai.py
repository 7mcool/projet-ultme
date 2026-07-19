"""Analyse IA (DeepSeek) pour le flux « signaux à étudier » — IA À FOND, mais HONNÊTE.

Rôle : produire une ANALYSE STRUCTURÉE et UTILE d'un setup pour aider l'humain à décider s'il le prend
MANUELLEMENT (thèse + niveaux + ce qui confirme/invalide + macro/news + risques). Ce N'EST PAS une porte
d'entrée mécanique (le filtrage IA d'entrée est mesuré NUL, AUC≈0.50) ni un conseil financier. Réservé aux
setups hi-qualité (⭐⭐⭐⭐+) → DeepSeek PRO (reasoner) pour un vrai raisonnement. Timeout + repli vide.
"""
from __future__ import annotations

import logging

import httpx

from ..config import settings

log = logging.getLogger("orderflow.strategy.ai")

_SYS = (
    "Tu es un analyste de trading SMC/ICT expérimenté, précis et HONNÊTE. On te donne un setup zone-based "
    "COMPLET, déjà décidé mécaniquement (compte DÉMO). Rédige une analyse STRUCTURÉE et vraiment UTILE, en "
    "français simple mais technique, pour qu'un humain décide s'il le prend manuellement ailleurs.\n"
    "Structure EXACTEMENT ainsi (garde les emojis comme titres, 1-3 phrases par section) :\n"
    "🎯 <b>Thèse</b> : pourquoi ce trade tient (biais top-down, zone, confluences).\n"
    "🔑 <b>Niveaux à surveiller</b> : entrée/SL/TP, pivots et niveaux ronds proches, ce qui doit se passer.\n"
    "✅ <b>Confirme</b> / ❌ <b>Invalide</b> : le déclencheur qui valide, et ce qui tue l'idée.\n"
    "🌍 <b>Contexte & news</b> : lecture macro (dollar/DXY) + INTERPRÈTE la news à venir (toutes impacts) : "
    "est-ce un catalyseur POTENTIELLEMENT EN FAVEUR du trade, un RISQUE contre, ou neutre ? dis comment en tirer parti ou s'en protéger.\n"
    "⚖️ <b>R:R & verdict honnête</b> : rapport gain/risque, et une réserve franche (ne promets RIEN).\n"
    "Cite les CHIFFRES du setup. Dis les risques sans édulcorer. Pas de conseil financier."
)


def _rich_context(setup) -> str:
    m = setup.meta or {}
    fus = m.get("fusion") or {}
    conf = " · ".join(fus.get("labels") or []) or "aucune"
    tps = m.get("tp_scenarios") or []
    tp_txt = " ; ".join(f"{t.get('name')} {t.get('price')} ({t.get('r')}R)" for t in tps) or f"TP {setup.tp}"
    macro = (m.get("macro_dxy") or {})
    return (
        f"Instrument : {setup.symbol} — {m.get('horizon', 'swing')}\n"
        f"Sens : {setup.direction} · zone {setup.kind} en {setup.pd_side} · sweep={setup.swept} · qualité {m.get('stars')}/5\n"
        f"Biais top-down : Jour={setup.bias_d1} 4h={setup.bias_h4} · Ichimoku={m.get('ichimoku_bias')}\n"
        f"Synergie externe : {m.get('synergy')}\n"
        f"Macro DXY (dollar) : dir={macro.get('dir')} force={macro.get('strength')} (prix {macro.get('price')} vs EMA {macro.get('ema')})\n"
        f"News : {(m.get('news') or {}).get('label') or 'rien de majeur en vue'}\n"
        f"Confluences (cours) : {conf}\n"
        f"Prix actuel {m.get('cur_price')} · statut {m.get('status')} · distance entrée {m.get('dist_atr')}·ATR\n"
        f"Plan : entrée {setup.entry} · SL {setup.sl} · objectifs {tp_txt}\n"
        f"Premium/discount (fib range) {m.get('pd_range_fib')} · ADR {m.get('adr')} · TP dans l'ADR : {m.get('adr_tp_ok')}\n"
        f"Pivots {m.get('pivots')}"
    )


async def comment(setup, deep: bool = False, timeout: float = 60.0) -> str:
    """deep=True → DeepSeek PRO (reasoner, raisonnement profond) pour le haut de gamme ; sinon FLASH (chat)."""
    key = settings.deepseek_api_key
    if not key:
        return ""
    model = settings.deepseek_model_pro if deep else settings.deepseek_model   # ← corrige : on utilise VRAIMENT le modèle profond
    try:
        async with httpx.AsyncClient(timeout=timeout) as c:
            r = await c.post(
                f"{settings.deepseek_base_url}/chat/completions",
                headers={"Authorization": f"Bearer {key}"},
                json={"model": model,
                      "messages": [{"role": "system", "content": _SYS},
                                   {"role": "user", "content": _rich_context(setup)}],
                      "temperature": 0.4, "max_tokens": 700},
            )
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"].strip()
    except (httpx.HTTPError, KeyError, IndexError) as e:
        log.warning("DeepSeek comment échoue: %s", type(e).__name__)
        return ""
