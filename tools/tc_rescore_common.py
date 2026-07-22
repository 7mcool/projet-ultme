#!/usr/bin/env python3
"""Recompute AI_TC_<SYM>.txt from existing AI_TC_DETAIL_<SYM>.txt files."""
import os
from collections import OrderedDict

from tc_scoring import score_tc_record, score_fields, local_time_label


COMMON = os.environ.get(
    # 22/07 : lit via docker exec / dans le conteneur (chemin CONTENEUR) → MT5_COMMON_DIR_CONTAINER,
    # distinct de MT5_COMMON_DIR_HOST (scripts qui lisent le volume depuis l'hôte).
    "MT5_COMMON_DIR_CONTAINER",
    "/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files",
)
MAX_PUBLISHED_HOURS = float(os.environ.get("TC_MAX_PUBLISHED_HOURS", "12"))


def parse_detail(text):
    out = OrderedDict()
    for part in (text or "").strip().split("|"):
        if "=" not in part:
            continue
        k, v = part.split("=", 1)
        out[k] = v
    return out


def detail_line(fields):
    preferred = [
        "asof",
        "published",
        "published_local_gmt1",
        "published_age_h",
        "freshness",
        "tc_pair",
        "symbol",
        "symbol_key",
        "bias",
        "score_model",
        "score_action",
        "score_confidence",
        "score_reason",
        "score_horizon_relation",
        "ai_score",
        "ai_reason",
        "trend",
        "horizon",
        "rr",
        "assessment",
        "pivot",
        "entry",
        "targets",
        "support",
        "resistance",
        "title",
        "source",
    ]
    keys = [k for k in preferred if k in fields] + [k for k in fields.keys() if k not in preferred]
    return "|".join(f"{k}={fields.get(k, '')}" for k in keys)


def main():
    changed = 0
    for name in sorted(os.listdir(COMMON)):
        if not name.startswith("AI_TC_DETAIL_") or not name.endswith(".txt"):
            continue
        path = os.path.join(COMMON, name)
        fields = parse_detail(open(path, encoding="utf-8", errors="replace").read())
        sym = fields.get("symbol_key") or name[len("AI_TC_DETAIL_") : -4]
        rec = {
            "published_age_h": fields.get("published_age_h", ""),
            "trend": fields.get("trend", ""),
            "horizon": fields.get("horizon", ""),
            "rr_value": fields.get("rr", ""),
            "rr_assessment": fields.get("assessment", ""),
            "pivot": fields.get("pivot", ""),
            "entry_range": fields.get("entry", ""),
            "targets": fields.get("targets", ""),
            "support": fields.get("support", ""),
            "resistance": fields.get("resistance", ""),
            "title": fields.get("title", ""),
            "short_term_trend": fields.get("st_trend", ""),
            "short_term_age_h": fields.get("st_age_h", ""),
            "insights_trend": fields.get("insights_trend", ""),
            "symbol": fields.get("symbol", sym),
            "tc_pair": fields.get("tc_pair", ""),
        }
        score = score_tc_record(rec, MAX_PUBLISHED_HOURS)
        fields.update(score_fields(score))
        if fields.get("published") and not fields.get("published_local_gmt1"):
            fields["published_local_gmt1"] = local_time_label(fields.get("published"))
        bias = fields["bias"]
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(detail_line(fields))
        os.replace(tmp, path)
        simple = os.path.join(COMMON, f"AI_TC_{sym}.txt")
        tmp = simple + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(bias + "\n")
        os.replace(tmp, simple)
        print(f"{sym}: bias={bias} action={fields.get('score_action')} conf={fields.get('score_confidence')} reason={fields.get('score_reason')}")
        changed += 1
    print(f"rescored={changed}")


if __name__ == "__main__":
    main()
