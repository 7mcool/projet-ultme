#!/usr/bin/env python3
"""Shared Trading Central scoring for OMNI bridge files.

The score is not a trade decision. It is a confluence value for OMNI:
fresh, coherent, attractive TC setups can vote in their direction; weak,
unfavorable or contradictory TC data becomes neutral instead of a misleading
small directional vote.
"""
import json
import os
import re
import urllib.request
import datetime as dt


def safe_float(v, default=0.0):
    try:
        if v is None or v == "":
            return default
        return float(v)
    except Exception:
        return default


def numbers(v):
    if v is None:
        return []
    if isinstance(v, (int, float)):
        return [float(v)]
    if isinstance(v, str):
        return [float(x) for x in re.findall(r"(?<![A-Za-z])[-+]?\d+(?:\.\d+)?", v)]
    if isinstance(v, list):
        out = []
        for x in v:
            out += numbers(x)
        return out
    if isinstance(v, dict):
        out = []
        for x in v.values():
            out += numbers(x)
        return out
    return []


def clean_text(v, limit=140):
    s = str(v or "").replace("|", "/").replace("\n", " ").replace("\r", " ").strip()
    return re.sub(r"\s+", " ", s)[:limit]


def local_time_label(v, offset_hours=None):
    if offset_hours is None:
        offset_hours = float(os.environ.get("TC_LOCAL_OFFSET_HOURS", "1"))
    if not v:
        return ""
    try:
        s = str(v).replace("Z", "+00:00")
        x = dt.datetime.fromisoformat(s)
        if x.tzinfo is None:
            x = x.replace(tzinfo=dt.timezone.utc)
        local = x.astimezone(dt.timezone(dt.timedelta(hours=offset_hours)))
        sign = "+" if offset_hours >= 0 else "-"
        return local.strftime("%Y-%m-%d %H:%M") + f" GMT{sign}{abs(offset_hours):g}"
    except Exception:
        return ""


def playwright_proxy():
    """Return a Playwright proxy config from TC_PROXY_* env vars, or None."""
    server = os.environ.get("TC_PROXY_SERVER", "").strip()
    if not server:
        return None
    cfg = {"server": server}
    username = os.environ.get("TC_PROXY_USERNAME", "").strip()
    password = os.environ.get("TC_PROXY_PASSWORD", "").strip()
    bypass = os.environ.get("TC_PROXY_BYPASS", "").strip()
    if username:
        cfg["username"] = username
    if password:
        cfg["password"] = password
    if bypass:
        cfg["bypass"] = bypass
    return cfg


def trend_dir(trend):
    t = str(trend or "").lower()
    if any(word in t for word in ("bull", "haus", "upside", "advance", "rebound", "rise")):
        return 1
    if any(word in t for word in ("bear", "bais", "downside", "decline", "drop", "fall")):
        return -1
    return 0


def entry_mid(v):
    vals = numbers(v)
    if len(vals) >= 2:
        return (vals[0] + vals[1]) / 2.0
    return vals[0] if vals else 0.0


def best_target(targets, direction, entry):
    best = 0.0
    best_dist = 1.0e100
    for target in numbers(targets):
        dist = direction * (target - entry)
        if dist > 0 and dist < best_dist:
            best = target
            best_dist = dist
    return best


def first_num(v):
    vals = numbers(v)
    return vals[0] if vals else 0.0


def rules_score(rec, max_published_hours=12.0):
    age = safe_float(rec.get("published_age_h"), -1.0)
    if age < 0:
        return {
            "bias": 0.0,
            "confidence": 0,
            "action": "NEUTRAL",
            "score_model": "rules_v2",
            "score_reason": "date_publication_inconnue",
            "horizon_relation": "unknown",
        }
    if age > max_published_hours:
        return {
            "bias": 0.0,
            "confidence": 0,
            "action": "STALE",
            "score_model": "rules_v2",
            "score_reason": f"publication_ancienne_{age:.1f}h",
            "horizon_relation": "unknown",
        }

    direction = trend_dir(rec.get("trend"))
    if direction == 0:
        return {
            "bias": 0.0,
            "confidence": 0,
            "action": "NEUTRAL",
            "score_model": "rules_v2",
            "score_reason": "tendance_tc_absente",
            "horizon_relation": "unknown",
        }

    rr = safe_float(rec.get("rr_value", rec.get("rr")), 0.0)
    assess = str(rec.get("rr_assessment", rec.get("assessment", "")) or "").lower()
    quality = 0.0
    reasons = []
    hard_wait = False
    horizon_relation = "unknown"

    if assess in ("attractive", "favorable"):
        quality += 0.45
        reasons.append("assessment_attractif")
    elif assess in ("neutral", "neutre", "fair"):
        quality += 0.20
        reasons.append("assessment_neutre")
    elif assess in ("unfavorable", "unattractive"):
        quality -= 0.30
        hard_wait = True
        reasons.append("assessment_defavorable")
    elif assess:
        quality += 0.05
        reasons.append("assessment_inconnu")
    else:
        reasons.append("assessment_absent")

    if rr >= 3.0:
        quality += 0.25
        reasons.append("rr_tres_fort")
    elif rr >= 2.0:
        quality += 0.20
        reasons.append("rr_fort")
    elif rr >= 1.7:
        quality += 0.12
        reasons.append("rr_correct")
    elif rr >= 1.3:
        quality -= 0.10
        hard_wait = True
        reasons.append("rr_limite")
    elif rr > 0:
        quality -= 0.25
        hard_wait = True
        reasons.append("rr_faible")
    else:
        quality -= 0.05
        reasons.append("rr_absent")

    entry = entry_mid(rec.get("entry_range", rec.get("entry")))
    pivot = first_num(rec.get("pivot"))
    target = best_target(rec.get("targets"), direction, entry) if entry else 0.0
    level_score = 0.0

    if entry and pivot:
        stop_ok = direction * (entry - pivot) > 0
        if stop_ok:
            level_score += 0.12
            reasons.append("pivot_stop_coherent")
        else:
            level_score -= 0.25
            hard_wait = True
            reasons.append("pivot_stop_incoherent")
    else:
        level_score -= 0.04
        reasons.append("pivot_ou_entree_absent")

    if entry and target:
        level_score += 0.12
        reasons.append("target_coherent")
    elif entry:
        level_score -= 0.12
        hard_wait = True
        reasons.append("target_absent_ou_mauvais_cote")

    if entry and pivot and target and direction * (entry - pivot) > 0:
        risk = abs(entry - pivot)
        reward = abs(target - entry)
        calc_rr = reward / risk if risk > 0 else 0.0
        if calc_rr >= 1.7:
            level_score += 0.12
            reasons.append("rr_niveaux_ok")
        elif calc_rr > 0:
            level_score -= 0.12
            hard_wait = True
            reasons.append("rr_niveaux_faible")

    quality += level_score

    # TC fournit souvent un plan intraday et une lecture short-term differente.
    # Le short-term ne doit ni inverser le plan intraday ni etre ignore : il
    # mesure la qualite de la confluence entre horizons. Une opposition plafonne
    # le vote primaire a WEAK, ce qui laisse OMNI observer le setup en shadow.
    secondary = []
    st_dir = trend_dir(rec.get("short_term_trend"))
    st_age = safe_float(rec.get("short_term_age_h"), -1.0)
    if st_dir and (st_age < 0 or st_age <= 168.0):
        secondary.append(st_dir)
    insights_dir = trend_dir(rec.get("insights_trend"))
    if insights_dir and insights_dir not in secondary:
        secondary.append(insights_dir)
    if secondary:
        aligned = sum(1 for d in secondary if d == direction)
        opposed = sum(1 for d in secondary if d == -direction)
        if opposed and not aligned:
            quality -= 0.18
            horizon_relation = "conflict"
            reasons.append("horizons_tc_opposes")
        elif aligned and not opposed:
            quality += 0.08
            horizon_relation = "aligned"
            reasons.append("horizons_tc_alignes")
        else:
            quality -= 0.08
            horizon_relation = "mixed"
            reasons.append("horizons_tc_mixtes")

    if hard_wait and rr < 1.7:
        quality = min(quality, 0.24)
    if horizon_relation == "conflict":
        quality = min(quality, 0.61)

    if quality >= 0.80:
        mag = 0.95
        action = "STRONG"
    elif quality >= 0.62:
        mag = 0.75
        action = "GOOD"
    elif quality >= 0.42:
        mag = 0.50
        action = "WEAK"
    else:
        mag = 0.0
        action = "WATCH_ONLY" if hard_wait else "NEUTRAL"

    conf = int(max(0, min(100, round(quality * 100))))
    return {
        "bias": round(direction * mag, 3),
        "confidence": conf,
        "action": action,
        "score_model": "rules_v2",
        "score_reason": ",".join(reasons[:8]),
        "horizon_relation": horizon_relation,
    }


def maybe_ai_score(rec, base):
    if os.environ.get("TC_AI_SCORING", "0") != "1":
        base["ai_score"] = "off"
        return base
    key = os.environ.get("DEEPSEEK_KEY", "")
    if not key:
        base["ai_score"] = "missing_key"
        return base

    direction = trend_dir(rec.get("trend"))
    if direction == 0 or base.get("action") == "STALE":
        base["ai_score"] = "skipped"
        return base

    system = (
        "Tu scores une analyse Trading Central pour un EA en shadow. "
        "Tu ne promets aucun gain et tu ne crees pas de signal. "
        "Tu dois dire si TC est exploitable comme confluence directionnelle. "
        "Si RR/assessment/niveaux sont contradictoires ou defavorables, rends le score neutre. "
        "Reponds en JSON strict: bias entre -1 et 1, confidence 0-100, action, reason."
    )
    payload = {
        "model": os.environ.get("TC_AI_MODEL", "deepseek-chat"),
        "temperature": 0,
        "max_tokens": 220,
        "messages": [
            {"role": "system", "content": system},
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "tc_record": rec,
                        "base_rules": base,
                        "instruction": "Ne retourne un biais oppose a la tendance TC que si les niveaux montrent clairement que la lecture directionnelle TC est inutilisable; sinon neutralise.",
                    },
                    ensure_ascii=False,
                ),
            },
        ],
    }
    try:
        req = urllib.request.Request(
            "https://api.deepseek.com/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + key},
        )
        raw = urllib.request.urlopen(req, timeout=35).read().decode("utf-8", "replace")
        content = json.loads(raw)["choices"][0]["message"].get("content", "").strip()
        start, end = content.find("{"), content.rfind("}")
        d = json.loads(content[start : end + 1] if start >= 0 and end >= start else content)
        ai_bias = max(-1.0, min(1.0, safe_float(d.get("bias"), base["bias"])))
        ai_conf = int(max(0, min(100, safe_float(d.get("confidence"), base["confidence"]))))
        ai_reason = clean_text(d.get("reason"), 120)
        # Guardrail: TC confluence must not flip direction automatically. A disagreement
        # means "neutralize", not "vote the opposite way".
        if direction * ai_bias < 0:
            base.update(
                {
                    "bias": 0.0,
                    "confidence": min(base.get("confidence", 0), ai_conf),
                    "action": "AI_CONFLICT_NEUTRAL",
                    "ai_score": "used_neutralized",
                    "ai_reason": ai_reason or "ia_opposee_a_la_tendance_tc",
                }
            )
            return base
        if ai_conf >= 65:
            blended = 0.65 * safe_float(base.get("bias"), 0.0) + 0.35 * ai_bias
            base.update(
                {
                    "bias": round(max(-0.95, min(0.95, blended)), 3),
                    "confidence": max(base.get("confidence", 0), ai_conf),
                    "action": clean_text(d.get("action"), 32) or base.get("action", ""),
                    "ai_score": "used_blend",
                    "ai_reason": ai_reason,
                }
            )
        else:
            base["ai_score"] = "low_confidence"
            base["ai_reason"] = ai_reason
    except Exception as exc:
        base["ai_score"] = "error"
        base["ai_reason"] = clean_text(type(exc).__name__, 40)
    return base


def score_tc_record(rec, max_published_hours=12.0):
    result = rules_score(rec, max_published_hours=max_published_hours)
    return maybe_ai_score(rec, result)


def score_fields(score):
    return {
        "bias": f"{safe_float(score.get('bias')):.3f}",
        "score_model": clean_text(score.get("score_model"), 24),
        "score_action": clean_text(score.get("action"), 32),
        "score_confidence": str(int(safe_float(score.get("confidence"), 0))),
        "score_reason": clean_text(score.get("score_reason"), 160),
        "score_horizon_relation": clean_text(score.get("horizon_relation"), 16),
        "ai_score": clean_text(score.get("ai_score"), 32),
        "ai_reason": clean_text(score.get("ai_reason"), 120),
    }


# ---------------------------------------------------------------------------
# Enrichissement ADDITIF de la ligne AI_TC_DETAIL_<SYM>.txt (format k=v|k=v).
# Partage par tc_fetch_pw.py (PC) et tc_signals.py (VPS) -> une seule source,
# les deux restent synchrones. AUCUNE regle de scoring n'est modifiee ici.
# Consommateurs verifies (tous ignorent les cles inconnues) :
#   - EA TCField : StringSplit('|') + match "cle=" ancre en position 0 ;
#   - ai_pairs.sh : tr '|' '\n' + grep '^cle=' ;
#   - tc_archive_common.parse_detail : split('|') + split('=',1).
# Regle stricte valeurs : JAMAIS de '|' (separateur detail), ';' (separateur
# CSV cote EA) ni retour ligne -> remplaces par '/', ',' et ' '. Le '=' est
# aussi remplace (':') par prudence pour les textes libres.
# ---------------------------------------------------------------------------

DETAIL_HORIZONS = (("ih", "intraday"), ("st", "shortTerm"), ("jr", "journey"))
DETAIL_COMMENT_KEYS = ("story", "comment", "commentary", "analysis", "text", "summary", "paragraph")
DETAIL_PROB_PARTS = ("prob", "confidence", "likelihood", "strength", "quality")


def detail_safe(v, limit=120):
    """Valeur sure pour la ligne DETAIL : pas de '|', ';', '=', ni retour ligne."""
    s = str(v if v is not None else "")
    s = (s.replace("|", "/").replace(";", ",").replace("=", ":")
          .replace("\r", " ").replace("\n", " ").replace("\t", " "))
    return re.sub(r"\s+", " ", s).strip()[:limit]


def _fmt_nums_detail(vals, limit=6):
    clean = []
    for v in vals:
        if v not in clean:
            clean.append(v)
    return ",".join(f"{x:.6g}" for x in clean[:limit])


def _detail_age_h(v):
    if not v:
        return -1.0
    try:
        s = str(v).replace("Z", "+00:00")
        x = dt.datetime.fromisoformat(s)
        if x.tzinfo is None:
            x = x.replace(tzinfo=dt.timezone.utc)
        return max(0.0, (dt.datetime.now(dt.timezone.utc) - x.astimezone(dt.timezone.utc)).total_seconds() / 3600.0)
    except Exception:
        return -1.0


def _event_payload(ev, name):
    v = (ev or {}).get(name, {}) or {}
    return v.get(name, v) if isinstance(v, dict) else {}


def _horizon_fields(pfx, p):
    rr = p.get("riskRewardRatio") or {}
    strat = p.get("recommendedStrategy") or {}
    age = _detail_age_h(p.get("dateTime"))
    targets = strat.get("targetPrices") or p.get("targetPrices")
    return [
        (pfx + "_trend", detail_safe(str(p.get("trend") or "").lower(), 20)),
        (pfx + "_published", detail_safe(p.get("dateTime"), 40)),
        (pfx + "_age_h", f"{age:.1f}" if age >= 0 else ""),
        (pfx + "_rr", detail_safe(rr.get("value"), 20)),
        (pfx + "_assessment", detail_safe(str(rr.get("assessment") or "").lower(), 30)),
        (pfx + "_pivot", detail_safe(p.get("pivot"), 30)),
        (pfx + "_targets", _fmt_nums_detail(numbers(targets))),
        (pfx + "_title", detail_safe(p.get("title"), 80)),
    ]


def _collect_texts_probs(node, texts, probs, depth=0):
    """Scan recursif d'un payload TC : textes longs + cles probabilite/confiance."""
    if depth > 6:
        return
    if isinstance(node, dict):
        for k, v in node.items():
            kl = str(k).lower()
            if not kl.startswith(("score_", "ai_")):  # jamais nos propres champs
                if any(part in kl for part in DETAIL_PROB_PARTS):
                    val = _fmt_nums_detail(numbers(v), 8) if isinstance(v, (dict, list)) else detail_safe(v, 40)
                    if val != "":
                        probs.append((str(k), val))
            if isinstance(v, str):
                if kl in DETAIL_COMMENT_KEYS or len(v) > 100:
                    t = detail_safe(v, 500)
                    if t and t not in texts:
                        texts.append(t)
            elif isinstance(v, (dict, list)):
                _collect_texts_probs(v, texts, probs, depth + 1)
    elif isinstance(node, list):
        for v in node:
            _collect_texts_probs(v, texts, probs, depth + 1)


def _payload_keys_summary(ev, limit=300):
    parts = []
    for name, raw in (ev or {}).items():
        p = _event_payload(ev, name)
        if isinstance(p, dict) and p:
            keys = ",".join(str(k) for k in list(p.keys())[:12])
            parts.append(f"{name}({keys})")
        elif isinstance(raw, list):
            parts.append(f"{name}[{len(raw)}]")
        else:
            parts.append(str(name))
    return detail_safe(",".join(parts), limit)


def enrich_detail_fields(ev):
    """Cles ADDITIVES pour AI_TC_DETAIL : blocs par horizon (ih_/st_/jr_, mt_ si
    TC publie un jour mediumTerm), comment (textes longs), tc_* (probabilite/
    confiance trouvees dans les payloads) et payload_keys (diagnostic).

    Retourne un dict ordonne {cle: valeur str} a APPENDRE en fin de ligne.
    Ne renomme/retire JAMAIS une cle existante (compat EA/ai_pairs/tc_archive).
    """
    ev = ev or {}
    out = {}
    for pfx, name in DETAIL_HORIZONS:
        p = _event_payload(ev, name)
        if isinstance(p, dict) and p:
            for k, v in _horizon_fields(pfx, p):
                out[k] = v
    # mediumTerm opportuniste : aucun event 'mediumTerm'/'mt' observe a ce jour
    # dans le stream fibi ; s'il apparait, on le capture — sinon on n'invente rien.
    mt_name = next((k for k in ev if str(k).lower() in ("mediumterm", "medium_term", "mt")), None)
    if mt_name:
        p = _event_payload(ev, mt_name)
        if isinstance(p, dict) and p:
            for k, v in _horizon_fields("mt", p):
                out[k] = v
    texts, probs = [], []
    for name in ev:
        _collect_texts_probs(ev.get(name), texts, probs)
    if texts:
        out["comment"] = detail_safe(" / ".join(texts), 500)
    for k, v in probs:
        kk = "tc_" + re.sub(r"[^A-Za-z0-9_]", "_", str(k))[:40]
        if kk not in out:
            out[kk] = v
        if sum(1 for c in out if c.startswith("tc_")) >= 8:
            break
    out["payload_keys"] = _payload_keys_summary(ev)
    return out
