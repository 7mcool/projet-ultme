"""🧪 Rendu « Modules en mesure » : l'état de chaque procès de mesure, en français humain.

Règle d'or du projet : un outil ne gagne du poids QUE par la mesure. Cette vue rend chaque
procès VISIBLE — moteurs, variantes de plan, confluences, verdicts du gate — et dit
honnêtement ce qui n'est pas (encore) mesurable.
"""
from __future__ import annotations

from . import gate_view, texts

_VARIANT_FR = {
    "baseline_1r": "Plan réel (TP 1R fixe — la règle mesurée)",
    "baseline_2r": "Même entrée, TP à 2R (l'objectif doublé)",
    "baseline_3r": "Même entrée, TP à 3R",
    "entry_035_1r": "Entrée moins profonde (−0.35 ATR), TP 1R",
    "entry_market_1r": "Entrée AU MARCHÉ au moment du signal, TP 1R",
    "context_target1": "Sortie au 1er niveau technique (R1/S1)",
    "context_target2": "Sortie au 2e niveau technique (R2/S2)",
    "context_target3": "Sortie au 3e niveau technique (R3/S3)",
    "tc_target1": "Sortie au 1er objectif Trading Central",
    "tc_target2": "Sortie au 2e objectif Trading Central",
    "tc_target3": "Sortie au 3e objectif Trading Central",
}

_ENGINE_FR = {
    "trend": "Moteur TENDANCE (zones D1→H4, le moteur principal)",
    "range": "Moteur RANGE (retour à la moyenne aux bords — shadow pur)",
    "d1": "Zones D1 (swing long — shadow pur)",
}


def _line_stats(n, wins, sum_r) -> str:
    n = int(n or 0)
    if n == 0:
        return "pas encore de résultat"
    return f"{n} résolus · {int(wins or 0)} gagnés · {sum_r} R"


def render_modules(snap: dict | None) -> str:
    if not snap:
        return "La base de mesure n'est pas joignable pour le moment."
    days = snap.get("days", 90)
    # Le seuil de jugement est RÉGLABLE (contrat G3) : on l'annonce tel qu'il est appliqué,
    # jamais un « 30 » gravé dans le texte alors que le cerveau en applique un autre.
    gate_data = gate_view.load()
    min_n = int(gate_data.get("min_n") or gate_view.DEFAULT_MIN_N)
    # AÉRATION (demande utilisateur 20/07) : une ligne vide AVANT et APRÈS chaque titre de
    # section, et une ligne vide entre les entrées — le rendu doit se parcourir des yeux.
    lines: list[str] = [
        "🧪 LES PROCÈS DE MESURE EN COURS",
        "",
        "Chaque outil doit PROUVER sa valeur par la mesure avant d'avoir du poids.",
        "",
        f"Fenêtre : {days} derniers jours.",
        f"Verdict automatique : n≥{min_n} requis ; PF<1.0 ou espérance<0 →",
        "l'outil est rétrogradé en observation.",
        "",
        texts.HORIZONS_PLAIN,
        "",
        "— 🚂 MOTEURS —",
        "",
    ]
    # Les 3 moteurs connus sont TOUJOURS affichés : un procès jamais démarré doit se voir,
    # pas disparaître en silence (angle mort corrigé le 20/07).
    by_engine = {e.get("moteur"): e for e in (snap.get("engines") or [])}
    for key, name in _ENGINE_FR.items():
        e = by_engine.pop(key, None)
        lines.append(f"• {name}")
        if e is None:
            lines.append("   aucune donnée encore (mesure pas démarrée ou aucun setup)")
        else:
            lines.append(f"   {_line_stats(e.get('n'), e.get('wins'), e.get('sum_r'))}"
                         f" · {int(e.get('pending') or 0)} en cours")
        lines.append("")
    for e in by_engine.values():
        lines.append(f"• {e.get('moteur')}")
        lines.append(f"   {_line_stats(e.get('n'), e.get('wins'), e.get('sum_r'))}"
                     f" · {int(e.get('pending') or 0)} en cours")
        lines.append("")

    lines += ["— 🎯 VARIANTES DE PLAN (résolues par le rejeu M1 du VPS) —", ""]
    if snap.get("variants"):
        for v in snap["variants"]:
            name = v.get("variant_name") or "?"
            label = _VARIANT_FR.get(name, name)
            fin = int(v.get("final_count") or 0)
            if fin == 0:
                stats = f"{int(v.get('observed') or 0)} observés, aucun résultat final"
            else:
                pf = v.get("profit_factor")
                stats = (f"{fin} finis · {int(v.get('winners') or 0)} gagnés · "
                         f"{v.get('sum_r')} R" + (f" · PF {pf}" if pf is not None else ""))
            lines.append(f"• {label}\n   {stats}")
    else:
        lines.append("• (aucune variante résolue pour l'instant)")

    lines += ["", "— ➕ CONFLUENCES EN OBSERVATION (espérance des setups qui les portaient) —", ""]
    if snap.get("confluences"):
        for c in snap["confluences"]:
            lines.append(f"• {c['label']}\n   {_line_stats(c.get('n'), c.get('wins'), c.get('sum_r'))}")
    else:
        lines.append("• (pas encore de setups résolus porteurs)")

    lines += ["", "— ⚖️ VERDICTS DU GATE (par étiquette en base, 90 j) —", ""]
    if snap.get("gate"):
        for g in snap["gate"]:
            n = int(g.get("n") or 0)
            pf = g.get("pf")
            if n < min_n:
                verdict = f"EN MESURE ({n}/{min_n} résolus)"
            elif (pf is not None and float(pf) < 1.0):
                verdict = "RÉTROGRADÉ en observation (PF<1)"
            else:
                verdict = "VALIDE (continue)"
            lines.append(f"• {g.get('tag')} : {_line_stats(n, g.get('wins'), g.get('sum_r'))}"
                         f"\n   → {verdict}")
    else:
        lines.append("• (aucun verdict encore)")

    # ⚖️ LE JUGE (contrat G1) : le verdict PUBLIÉ par le cerveau, panier par panier
    # (brique + horizon). Fichier absent/cassé → le bloc le dit, il n'invente rien.
    lines += ["", gate_view.render_verdicts(gate_data).rstrip()]

    lines += [
        "",
        "— 🚫 NON MESURÉS, dit honnêtement —",
        "",
        "• Break-even, trailing, prise partielle : règle jamais pré-enregistrée →",
        "   aucun résultat fabriqué (et pour mémoire : mesurés PERDANTS sur l'ancien flux).",
        "",
        "• A/B du veto order-flow (armé vs bloqué) : PRÉVU, pas encore câblé — les",
        "   verdicts OF sont annotés mais aucune série séparée n'est résolue à ce jour.",
        "",
        f"Ces procès avancent tout seuls ; les verdicts tombent quand n≥{min_n}. Rien n'est",
        "promu sans preuve — c'est la règle.",
    ]
    return "\n".join(lines)
