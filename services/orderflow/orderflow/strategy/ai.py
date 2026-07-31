"""Analyse DeepSeek structurée et strictement Shadow.

L'IA décrit un scénario déjà produit par le moteur. Elle peut proposer un poids
contrefactuel, mais ce poids est seulement enregistré pour comparaison : il ne
modifie ni le feed POI, ni le risque, ni l'exécution.
"""
from __future__ import annotations

import html
import json
import logging
from typing import Any

import httpx

from ..config import settings

log = logging.getLogger("orderflow.strategy.ai")

_VERDICTS = {"ALIGNED", "NEUTRAL", "CONTRADICTED", "INSUFFICIENT_DATA"}
_ACTIONS = {"KEEP", "REDUCE", "SKIP", "WAIT", "INSUFFICIENT_DATA"}
_REGIMES = {"TREND", "RANGE", "VOLATILE", "TRANSITION", "UNKNOWN"}
_FRESH_STATUSES = {"OK", "NOT_APPLICABLE"}

_SYS = """
Tu es l'analyste contradicteur d'un système de trading en mode SHADOW.
Tu ne passes aucun ordre et tu ne promets aucun gain. Tu analyses uniquement les
données fournies, sans inventer de prix, de news, de statistique ni de source.

Réponds avec UN SEUL objet JSON valide, sans markdown, avec exactement ces clés :
{
  "verdict": "ALIGNED|NEUTRAL|CONTRADICTED|INSUFFICIENT_DATA",
  "confidence": 0.0,
  "score_10": 0.0,
  "proposed_risk_multiplier": 1.0,
  "recommended_action": "KEEP|REDUCE|SKIP|WAIT|INSUFFICIENT_DATA",
  "market_regime": "TREND|RANGE|VOLATILE|TRANSITION|UNKNOWN",
  "thesis": "texte court",
  "confirms": ["fait mesurable"],
  "invalidates": ["fait mesurable"],
  "risks": ["risque concret"],
  "monitor_next": ["condition observable a surveiller"],
  "history_assessment": "ce que disent les resultats historiques fournis",
  "opposite_case": "meilleur argument factuel contre ton verdict",
  "rationale": "raison du verdict",
  "data_quality": "COMPLETE|PARTIAL|INSUFFICIENT"
}

Règles :
- Le multiplicateur est une HYPOTHÈSE SHADOW, jamais une instruction d'exécution.
- Il doit rester entre 0.25 et 1.50.
- S'il manque une source, si une source est périmée, si une garde est active ou
  si une source contredit le scénario, il ne doit jamais dépasser 1.00.
- Une valeur supérieure à 1.00 n'est permise que si toutes les sources présentes
  sont fraîches, cohérentes et alignées, avec une raison factuelle.
- Les statistiques historiques fournies portent toujours leur taille d'echantillon.
  Si n est faible, dis-le et ne transforme jamais une tendance en certitude.
- Compare la configuration exacte, la paire et la famille sans les melanger.
- recommended_action est une hypothese SHADOW qui sera confrontee au resultat mesure.
- Distingue absence de preuve et preuve contraire.
- Utilise un français simple. Cite les niveaux fournis et reste concis.
""".strip()


def model_for(deep: bool) -> str:
    return settings.deepseek_model_pro if deep else settings.deepseek_model


def should_ask(score100: int | None, stars: int | None,
               min_score: int = 75, min_stars: int = 4) -> bool:
    """Contrat L4 : l'avis DeepSeek n'est demandé QUE si score100 >= min_score OU stars >= min_stars.

    Avant, chaque setup unique déclenchait un appel (≈25/jour) pour commenter des signaux standards
    que personne n'étudie. L'IA reste SHADOW : ce seuil ne change AUCUNE décision d'entrée, il évite
    seulement de payer un avis sur un scénario dont la confluence ne mérite pas d'être discutée."""
    try:
        s = int(score100 or 0)
    except (TypeError, ValueError):
        s = 0
    try:
        n = int(stars or 0)
    except (TypeError, ValueError):
        n = 0
    return s >= int(min_score) or n >= int(min_stars)


def skip_reason(score100: int | None, stars: int | None,
                min_score: int = 75, min_stars: int = 4) -> str:
    """Raison COURTE et factuelle du non-appel (affichée dans le message d'étude). '' si appelée."""
    if should_ask(score100, stars, min_score, min_stars):
        return ""
    return (f"score {int(score100 or 0)}/100 et {int(stars or 0)}⭐ "
            f"— seuils d'appel : {int(min_score)}/100 ou {int(min_stars)}⭐")


def _clip_number(value: Any, lo: float, hi: float, default: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return round(max(lo, min(hi, number)), 4)


def _short_text(value: Any, limit: int = 800) -> str:
    return str(value or "").strip()[:limit]


def _short_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [_short_text(item, 300) for item in value[:5] if _short_text(item, 300)]


def _source_issues(setup) -> list[str]:
    """Liste déterministe des données absentes/périmées au moment du signal."""
    meta = setup.meta or {}
    issues: list[str] = []
    for name, data in (meta.get("source_status") or {}).items():
        if not isinstance(data, dict):
            issues.append(f"{name}:INVALID")
            continue
        status = str(data.get("status") or "UNKNOWN").upper()
        if status not in _FRESH_STATUSES:
            issues.append(f"{name}:{status}")

    calendar = ((meta.get("news") or {}).get("source_status") or {})
    if isinstance(calendar, dict):
        status = str(calendar.get("status") or "UNKNOWN").upper()
        if status not in _FRESH_STATUSES:
            issues.append(f"calendar:{status}")

    for tf, data in (meta.get("bar_health") or {}).items():
        status = str((data or {}).get("status") or "UNKNOWN").upper()
        if status != "OK":
            issues.append(f"bars_{tf}:{status}")

    of_status = str(meta.get("of_status") or "NOT_APPLICABLE").upper()
    if of_status not in _FRESH_STATUSES:
        issues.append(f"orderflow:{of_status}")
    return sorted(set(issues))


def _rich_context(setup) -> str:
    meta = setup.meta or {}
    payload = {
        "shadow_only": True,
        "signal": {
            "symbol": setup.symbol,
            "direction": setup.direction,
            "timeframe": setup.tf,
            "zone_type": setup.kind,
            "zone_side": setup.side,
            "entry": setup.entry,
            "sl": setup.sl,
            "tp": setup.tp,
            "planned_rr": setup.rr,
            "risk_pct_reference": setup.risk_pct,
            "guard_reason": setup.guard_reason,
        },
        "technical_context": {
            "bias_d1": setup.bias_d1,
            "bias_h4": setup.bias_h4,
            "premium_discount": setup.pd_side,
            "fib_position": setup.fib_pos,
            "sweep": setup.swept,
            "confirmation": setup.confirm_mode,
            "confirmation_score": setup.confirm_score,
            "current_price": meta.get("cur_price"),
            "distance_atr": meta.get("dist_atr"),
            "atr": setup.atr,
            "pivots": meta.get("pivots"),
            "tp_scenarios": meta.get("tp_scenarios"),
            "liquidity": meta.get("liquidity"),
            "fusion": meta.get("fusion"),
            "ichimoku_bias": meta.get("ichimoku_bias"),
            "abnormal_candle": meta.get("abnormal_candle"),
            "session": (meta.get("shadow") or {}).get("session"),
            "killzone": (meta.get("shadow") or {}).get("killzone"),
        },
        "external_context": {
            "synergy_summary": meta.get("synergy"),
            "tc_detail": meta.get("tc_detail"),
            "values": meta.get("external_snapshot"),
            "macro_dxy": meta.get("macro_dxy"),
            "calendar_news": meta.get("news"),
            "source_status": meta.get("source_status"),
            "orderflow_status": meta.get("of_status"),
            "orderflow_score": meta.get("of_score"),
        },
        "measured_history": meta.get("historical_evidence"),
        "account_state": meta.get("account_snapshot"),
        "safety": {
            "execution_mode": meta.get("execution_mode"),
            "zone_live": meta.get("zone_live"),
            "gate_enabled": meta.get("gate_enabled"),
            "gate_note": meta.get("gate_note"),
            "source_issues_computed": _source_issues(setup),
            "synergy_contradiction_observed": meta.get("synergy_veto_observed"),
        },
    }
    # Borne explicite : évite qu'un commentaire TC anormalement long gonfle
    # silencieusement le coût de chaque appel.
    return json.dumps(payload, ensure_ascii=False, default=str)[:16000]


def _extract_json(text: str) -> dict:
    raw = text.strip()
    if raw.startswith("```"):
        lines = raw.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        raw = "\n".join(lines).strip()
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        start, end = raw.find("{"), raw.rfind("}")
        if start < 0 or end <= start:
            raise
        value = json.loads(raw[start:end + 1])
    if not isinstance(value, dict):
        raise ValueError("DeepSeek response is not an object")
    return value


def normalize_analysis(raw: dict, setup) -> dict:
    verdict = str(raw.get("verdict") or "INSUFFICIENT_DATA").upper()
    if verdict not in _VERDICTS:
        verdict = "INSUFFICIENT_DATA"
    issues = _source_issues(setup)
    guard = bool(setup.guard_reason or (setup.meta or {}).get("guard_reason"))
    contradiction = bool((setup.meta or {}).get("synergy_veto_observed"))
    multiplier = _clip_number(raw.get("proposed_risk_multiplier"), 0.25, 1.50, 1.0)
    amplification_eligible = (
        verdict == "ALIGNED" and not issues and not guard and not contradiction
    )
    if not amplification_eligible:
        multiplier = min(multiplier, 1.0)

    quality = str(raw.get("data_quality") or "").upper()
    if quality not in {"COMPLETE", "PARTIAL", "INSUFFICIENT"}:
        quality = "INSUFFICIENT" if verdict == "INSUFFICIENT_DATA" else (
            "PARTIAL" if issues else "COMPLETE")
    if issues and quality == "COMPLETE":
        quality = "PARTIAL"

    action = str(raw.get("recommended_action") or "").upper()
    if action not in _ACTIONS:
        action = {
            "ALIGNED": "KEEP",
            "NEUTRAL": "WAIT",
            "CONTRADICTED": "SKIP",
            "INSUFFICIENT_DATA": "INSUFFICIENT_DATA",
        }[verdict]
    regime = str(raw.get("market_regime") or "UNKNOWN").upper()
    if regime not in _REGIMES:
        regime = "UNKNOWN"

    return {
        "status": "OK",
        "verdict": verdict,
        "confidence": _clip_number(raw.get("confidence"), 0.0, 1.0, 0.0),
        "score_10": _clip_number(raw.get("score_10"), 0.0, 10.0, 0.0),
        "proposed_risk_multiplier": multiplier,
        "recommended_action": action,
        "market_regime": regime,
        "amplification_eligible": amplification_eligible,
        "source_issues": issues,
        "data_quality": quality,
        "thesis": _short_text(raw.get("thesis")),
        "confirms": _short_list(raw.get("confirms")),
        "invalidates": _short_list(raw.get("invalidates")),
        "risks": _short_list(raw.get("risks")),
        "monitor_next": _short_list(raw.get("monitor_next")),
        "history_assessment": _short_text(raw.get("history_assessment")),
        "opposite_case": _short_text(raw.get("opposite_case")),
        "rationale": _short_text(raw.get("rationale")),
    }


async def analyze(setup, deep: bool = False, timeout: float = 60.0) -> dict:
    """Retourne toujours un résultat persistable, y compris en cas d'échec."""
    model = model_for(deep)
    if not settings.deepseek_api_key:
        return {
            "status": "SKIPPED_NO_KEY",
            "model": model,
            "verdict": "INSUFFICIENT_DATA",
            "proposed_risk_multiplier": 1.0,
        }
    request: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": _SYS},
            {"role": "user", "content": _rich_context(setup)},
        ],
        "max_tokens": 900,
    }
    if not deep:
        request["temperature"] = 0.2
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                f"{settings.deepseek_base_url}/chat/completions",
                headers={"Authorization": f"Bearer {settings.deepseek_api_key}"},
                json=request,
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
        result = normalize_analysis(_extract_json(content), setup)
        result["model"] = model
        return result
    except (httpx.HTTPError, KeyError, IndexError, TypeError,
            ValueError, json.JSONDecodeError) as exc:
        log.warning("DeepSeek shadow analysis failed: %s", type(exc).__name__)
        return {
            "status": "ERROR",
            "error_type": type(exc).__name__,
            "model": model,
            "verdict": "INSUFFICIENT_DATA",
            "proposed_risk_multiplier": 1.0,
            "source_issues": _source_issues(setup),
        }


def _bullets(items: list[str]) -> str:
    """Une puce par ligne : une énumération se LIT, elle ne se subit pas en pavé."""
    return "\n".join(f"   • {html.escape(x)}" for x in items)


def format_analysis(setup, result: dict) -> str:
    """Message Telegram sûr : tout texte produit par l'IA est échappé.

    STRUCTURE (20/07) : sections courtes, une ligne vide entre chaque, français professionnel.
    L'ancien format empilait 8 lignes collées et devenait illisible dès que l'IA était bavarde."""
    labels = {
        "ALIGNED": "aligné",
        "NEUTRAL": "neutre",
        "CONTRADICTED": "contradictoire",
        "INSUFFICIENT_DATA": "données insuffisantes",
    }
    verdict = labels.get(result.get("verdict"), "données insuffisantes")
    quality = {"COMPLETE": "complètes", "PARTIAL": "partielles",
               "INSUFFICIENT": "insuffisantes"}.get(result.get("data_quality"), "")
    action = {
        "KEEP": "conserver le plan",
        "REDUCE": "réduire le poids",
        "SKIP": "écarter le plan",
        "WAIT": "attendre une confirmation",
        "INSUFFICIENT_DATA": "données insuffisantes",
    }.get(result.get("recommended_action"), "données insuffisantes")
    regime = {
        "TREND": "tendance",
        "RANGE": "range",
        "VOLATILE": "volatil",
        "TRANSITION": "transition",
        "UNKNOWN": "indéterminé",
    }.get(result.get("market_regime"), "indéterminé")

    blocs: list[str] = [
        f"🤖 <b>AVIS IA — {html.escape(setup.symbol)}</b>\n"
        "Analyse SHADOW : elle commente le plan, elle ne le décide pas.",
        "<b>LECTURE</b>\n"
        f"   • Verdict : <b>{verdict}</b>\n"
        f"   • Note : {result.get('score_10', 0):.1f}/10 · confiance "
        f"{result.get('confidence', 0) * 100:.0f}%\n"
        f"   • Action à mesurer : <b>{action}</b> · régime {regime}\n"
        f"   • Poids proposé : <b>×{result.get('proposed_risk_multiplier', 1.0):.2f}</b> "
        "(enregistré seulement, aucun effet sur un ordre)",
    ]
    if result.get("thesis"):
        blocs.append("<b>LA THÈSE</b>\n" + f"   {html.escape(result['thesis'])}")
    if result.get("confirms"):
        blocs.append("<b>CE QUI SOUTIENT LE PLAN</b>\n" + _bullets(result["confirms"]))
    if result.get("invalidates"):
        blocs.append("<b>CE QUI L'INVALIDERAIT</b>\n" + _bullets(result["invalidates"]))
    if result.get("risks"):
        blocs.append("<b>LES RISQUES</b>\n" + _bullets(result["risks"]))
    if result.get("history_assessment"):
        blocs.append("<b>CE QUE DIT L'HISTORIQUE MESURÉ</b>\n"
                     + f"   {html.escape(result['history_assessment'])}")
    if result.get("opposite_case"):
        blocs.append("<b>MEILLEUR ARGUMENT CONTRAIRE</b>\n"
                     + f"   {html.escape(result['opposite_case'])}")
    if result.get("monitor_next"):
        blocs.append("<b>À SURVEILLER ENSUITE</b>\n" + _bullets(result["monitor_next"]))
    if result.get("rationale"):
        blocs.append("<b>POURQUOI CE VERDICT</b>\n" + f"   {html.escape(result['rationale'])}")
    donnees = []
    if quality:
        donnees.append(f"   • Données fournies : {quality}")
    if result.get("source_issues"):
        donnees.append("   • À surveiller : " + html.escape(", ".join(result["source_issues"])))
    if donnees:
        blocs.append("<b>QUALITÉ DES DONNÉES</b>\n" + "\n".join(donnees))
    return "\n\n".join(blocs)


async def comment(setup, deep: bool = False, timeout: float = 60.0) -> str:
    """Compatibilité avec les anciens appelants."""
    result = await analyze(setup, deep=deep, timeout=timeout)
    return format_analysis(setup, result) if result.get("status") == "OK" else ""
