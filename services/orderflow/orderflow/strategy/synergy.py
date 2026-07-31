"""Synergie des outils de contexte OMNI existants sur les setups zone-based.

Lit les feeds déjà produits par le VPS dans Common/Files et les combine EN SYNERGIE :
- Trading Central (AI_TC_<KEY>.txt : biais [-1,+1]) — l'alignement et la
  contradiction sont enregistrés comme variables Shadow à mesurer.
- TradingView (AI_TV_<KEY>.txt : note [-1,+1]) — 2e porte OR/veto (bande 0.5 = strong buy/sell officielle).
- Macro (AI_MACRO.txt), News (AI_NEWS.txt), Risk IA (AI_RISK.txt) — contexte / sizing / kill-switch.

Ancrage honnête : TC/TV restent du contexte tant que l'échantillon Shadow n'établit
pas leur valeur hors échantillon. Aucun chiffre historique n'est codé comme vérité.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import time

from . import macro as macro_mod
from ..config import settings


def tc_key(symbol: str) -> str:
    """Clé feed (BTCUSD) depuis le symbole broker (BTCUSDm) : préfixe alphanumérique majuscule sans suffixe 'm'."""
    s = symbol.upper()
    if s.endswith("M"):
        s = s[:-1]
    return s


def _read_fresh_float(bridge_dir: str, name: str, max_age_s: float,
                      lo: float, hi: float) -> dict:
    path = os.path.join(bridge_dir, name)
    try:
        age_s = max(0.0, time.time() - os.path.getmtime(path))
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            txt = f.read().strip().split("|")[0].strip()
        value = float(txt)
    except (OSError, ValueError):
        return {"value": None, "status": "MISSING_OR_INVALID", "age_h": None}
    if value < lo or value > hi:
        return {"value": None, "status": "INVALID", "age_h": round(age_s / 3600, 2)}
    if max_age_s <= 0 or age_s > max_age_s:
        return {"value": None, "status": "STALE", "age_h": round(age_s / 3600, 2)}
    return {"value": value, "status": "OK", "age_h": round(age_s / 3600, 2)}


def _read_fresh_text(bridge_dir: str, name: str, max_age_s: float,
                     limit: int = 500) -> str | None:
    path = os.path.join(bridge_dir, name)
    try:
        age_s = max(0.0, time.time() - os.path.getmtime(path))
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            value = f.read().strip()
    except OSError:
        return None
    if not value or max_age_s <= 0 or age_s > max_age_s:
        return None
    return value[:limit]


def _read_fresh_json(bridge_dir: str, name: str, max_age_s: float) -> dict:
    path = os.path.join(bridge_dir, name)
    try:
        age_s = max(0.0, time.time() - os.path.getmtime(path))
        with open(path, "r", encoding="utf-8", errors="strict") as f:
            value = json.load(f)
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {"value": None, "status": "MISSING_OR_INVALID", "age_h": None}
    age_h = round(age_s / 3600, 2)
    if not isinstance(value, dict):
        return {"value": None, "status": "INVALID", "age_h": age_h}
    if max_age_s <= 0 or age_s > max_age_s:
        return {"value": None, "status": "STALE", "age_h": age_h}
    return {"value": value, "status": "OK", "age_h": age_h}


def _read_tc_detail(bridge_dir: str, key: str, max_age_h: float) -> dict:
    path = os.path.join(bridge_dir, f"AI_TC_DETAIL_{key}.txt")
    try:
        age_h = max(0.0, time.time() - os.path.getmtime(path)) / 3600.0
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            raw = f.read().strip()
    except OSError:
        return {"status": "DETAIL_MISSING", "age_h": None, "fields": {}}
    fields = {}
    for part in raw.split("|"):
        if "=" in part:
            k, v = part.split("=", 1)
            fields[k] = v
    if age_h > max_age_h:
        return {"status": "DETAIL_STALE", "age_h": round(age_h, 2), "fields": fields}
    if (
        fields.get("tc_coverage", "").lower() == "none"
        or fields.get("score_action", "").upper() == "NO_COVERAGE"
        or fields.get("assessment", "").lower() == "no_coverage"
    ):
        return {"status": "NO_COVERAGE", "age_h": round(age_h, 2), "fields": fields}
    published_age_h = None
    published = fields.get("published", "").strip()
    if published:
        try:
            parsed = dt.datetime.fromisoformat(published.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=dt.timezone.utc)
            published_age_h = max(
                0.0,
                (dt.datetime.now(dt.timezone.utc) - parsed.astimezone(dt.timezone.utc)).total_seconds()
                / 3600.0,
            )
        except ValueError:
            published_age_h = None
    if published_age_h is None:
        try:
            published_age_h = float(fields.get("published_age_h", ""))
        except ValueError:
            published_age_h = None
    if published_age_h is None:
        return {"status": "PUBLISHED_AGE_UNKNOWN", "age_h": round(age_h, 2), "fields": fields}
    if published_age_h > max_age_h or fields.get("freshness", "").lower() not in ("fresh", ""):
        return {
            "status": "PUBLISHED_STALE",
            "age_h": round(age_h, 2),
            "published_age_h": published_age_h,
            "fields": fields,
        }
    return {
        "status": "OK",
        "age_h": round(age_h, 2),
        "published_age_h": round(published_age_h, 2),
        "fields": fields,
    }


def read_synergy(bridge_dir: str, symbol: str) -> dict:
    key = tc_key(symbol)
    # Macro DXY (indice dollar) mappé pour CE symbole ; repli sur AI_MACRO.txt si pas de lien/DXY absent.
    tc = _read_fresh_float(bridge_dir, f"AI_TC_{key}.txt",
                           settings.strategy_tc_max_age_hours * 3600, -1.0, 1.0)
    tc_detail = _read_tc_detail(bridge_dir, key, settings.strategy_tc_max_age_hours)
    if tc["status"] == "OK" and tc_detail["status"] != "OK":
        tc = {
            "value": None,
            "status": tc_detail["status"],
            "age_h": tc_detail.get("age_h"),
            "published_age_h": tc_detail.get("published_age_h"),
        }
    elif tc["status"] == "OK":
        try:
            detail_bias = float(tc_detail["fields"].get("bias", ""))
        except ValueError:
            detail_bias = None
        if detail_bias is None or abs(detail_bias - tc["value"]) > 0.001:
            tc = {"value": None, "status": "DETAIL_BIAS_MISMATCH", "age_h": tc.get("age_h")}
    tv = _read_fresh_float(bridge_dir, f"AI_TV_{key}.txt",
                           settings.strategy_tv_max_age_hours * 3600, -1.0, 1.0)
    macro_risk = _read_fresh_float(bridge_dir, "AI_MACRO.txt",
                                   settings.strategy_macro_max_age_hours * 3600, 0.2, 1.5)
    pair_ai = _read_fresh_float(bridge_dir, f"AI_RISK_{key}.txt",
                                settings.strategy_ai_max_age_hours * 3600, 0.2, 2.0)
    pair_ai_reason = _read_fresh_text(
        bridge_dir, f"AIWHY_{key}.txt",
        settings.strategy_ai_max_age_hours * 3600)
    pair_ai_context = _read_fresh_json(
        bridge_dir, f"AI_CONTEXT_{key}.json",
        settings.strategy_ai_max_age_hours * 3600)
    if pair_ai["value"] is None:
        pair_ai = _read_fresh_float(bridge_dir, "AI_RISK.txt",
                                    settings.strategy_ai_max_age_hours * 3600, 0.2, 2.0)
    news = _read_fresh_float(bridge_dir, "AI_NEWS.txt",
                             settings.strategy_news_max_age_minutes * 60, 0.2, 2.0)
    dxy = macro_mod.dxy_state(bridge_dir, max_age_hours=settings.strategy_macro_max_age_hours)
    sym_macro = macro_mod.symbol_macro(symbol, dxy)
    return {
        "tc": tc["value"],
        "tv": tv["value"],
        "macro": sym_macro,
        "macro_risk": macro_risk["value"],
        "macro_dxy": dxy,                                    # état dollar brut (contexte/affichage)
        "news": news["value"],
        "ai_risk": pair_ai["value"],
        "ai_reason": pair_ai_reason,
        "ai_context": pair_ai_context["value"],
        "source_status": {
            "tc": tc, "tc_detail": tc_detail, "tv": tv, "macro_risk": macro_risk, "ai_risk": pair_ai,
            "ai_context": pair_ai_context, "news": news,
            "dxy": {"status": dxy.get("status"), "age_h": dxy.get("age_h")},
        },
        "tc_detail": tc_detail.get("fields", {}),
    }


def synergy_verdict(direction: int, syn: dict, contra_min: float = 0.30) -> dict:
    """Combine TC/TV en synergie. direction 1 long / -1 short.

    Le verdict est observé en Shadow. La porte dure n'est appliquée que si la
    configuration explicite du runner l'autorise.
    """
    tc = syn.get("tc")
    tv = syn.get("tv")
    veto = False
    reasons = []
    conf = 0.0

    if tc is not None:
        if tc * direction <= -contra_min:
            veto = True
            reasons.append(f"TC contra {tc:+.2f}")
        elif tc * direction >= contra_min:
            conf += 0.4
            reasons.append(f"TC aligné {tc:+.2f}")
    if tv is not None:
        if tv * direction <= -0.5:                    # TV strong opposé → veto
            veto = True
            reasons.append(f"TV contra {tv:+.2f}")
        elif tv * direction >= 0.5:
            conf += 0.3
            reasons.append(f"TV aligné {tv:+.2f}")

    # Macro DXY : confluence souple seulement. Elle est annotée et mesurée,
    # jamais transformée ici en porte dure.
    macro = syn.get("macro")
    if macro is not None:
        if macro * direction >= 0.30:
            conf += 0.15
            reasons.append(f"macro DXY aligné {macro:+.2f}")
        elif macro * direction <= -0.30:
            reasons.append(f"macro DXY contra {macro:+.2f} (info, pas de veto)")

    statuses = syn.get("source_status") or {}
    stale = [name.upper() for name, data in statuses.items()
             if isinstance(data, dict) and data.get("status") not in (None, "OK")]
    if stale:
        reasons.append("sources neutralisees: " + ",".join(stale))
    ctx = " · ".join(reasons) if reasons else "TC/TV neutres/absents"
    return {"veto": veto, "confidence": round(conf, 2), "context": ctx,
            "tc": tc, "tv": tv, "macro": syn.get("macro"), "macro_dxy": syn.get("macro_dxy"),
            "news": syn.get("news"), "source_status": statuses}
