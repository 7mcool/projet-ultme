#!/usr/bin/env python3
"""Archive current AI_TC_DETAIL_* bridge files from MT5 Common Files into PostgreSQL."""
import csv
import datetime as dt
import hashlib
import os
import subprocess
import sys
import tempfile


PG_CONTAINER = os.environ.get("PG_CONTAINER", "trading-pg-db-1")
MT5_CONTAINER = os.environ.get("TC_TARGET_CONTAINER", os.environ.get("MT5_CONTAINER", "metatrader-5-umed-mt5-1"))
COMMON = os.environ.get(
    # 22/07 : ce script lit via `docker exec` (chemin vu du CONTENEUR) → MT5_COMMON_DIR_CONTAINER,
    # distinct de MT5_COMMON_DIR_HOST utilisé par les scripts qui lisent le volume depuis l'hôte.
    "MT5_COMMON_DIR_CONTAINER",
    "/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files",
)


def run(cmd, input_bytes=None, check=True):
    return subprocess.run(cmd, input=input_bytes, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=check)


def dexec(container, script):
    return run(["docker", "exec", container, "sh", "-lc", script], check=False).stdout.decode("utf-8", "replace")


def parse_detail(line):
    out = {}
    for part in (line or "").strip().split("|"):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def one_line(v):
    return str(v or "").replace("\r", " ").replace("\n", " ").replace("\x00", " ").strip()


def freshness_from_published(published, now_ts):
    """Freshness recalculee au moment de l'ARCHIVAGE depuis le champ `published` (ISO 8601).

    La colonne `freshness` existante est figee au moment du fetch TC ; celle-ci (`freshness_now`)
    revalue l'age a l'archivage : fresh si age <= 36h, old sinon, unknown si absent/imparsable.
    """
    s = str(published or "").strip()
    if not s:
        return "unknown"
    try:
        parsed = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return "unknown"
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    age_h = (now_ts - parsed.timestamp()) / 3600.0
    return "fresh" if age_h <= 36.0 else "old"


def main():
    now = int(dt.datetime.now(dt.timezone.utc).timestamp())
    files_raw = dexec(
        MT5_CONTAINER,
        "find %s -maxdepth 1 -type f -name 'AI_TC_DETAIL_*.txt' -exec basename {} \\; 2>/dev/null | sort"
        % shquote(COMMON),
    )
    files = [x.strip() for x in files_raw.splitlines() if x.strip()]
    rows = []
    for name in files:
        sym = name[len("AI_TC_DETAIL_") : -4]
        detail = one_line(dexec(MT5_CONTAINER, "cat %s 2>/dev/null" % shquote(f"{COMMON}/{name}")))
        bias = one_line(dexec(MT5_CONTAINER, "cat %s 2>/dev/null" % shquote(f"{COMMON}/AI_TC_{sym}.txt")))
        mtime_raw = dexec(MT5_CONTAINER, f"stat -c %Y {shquote(f'{COMMON}/{name}')} 2>/dev/null || echo 0").strip()
        try:
            mtime = int(mtime_raw.splitlines()[-1])
        except Exception:
            mtime = 0
        fields = parse_detail(detail)
        detail_sha = hashlib.sha256(detail.encode("utf-8", "replace")).hexdigest()
        rows.append(
            {
                "archived_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                "symbol_key": sym,
                "bias": bias,
                "file_mtime": dt.datetime.fromtimestamp(mtime, dt.timezone.utc).isoformat() if mtime else "",
                "file_age_s": max(0, now - mtime) if mtime else "",
                "detail_sha": detail_sha,
                "detail": detail,
                "asof": fields.get("asof", ""),
                "published": fields.get("published", ""),
                "published_local_gmt1": fields.get("published_local_gmt1", ""),
                "published_age_h": fields.get("published_age_h", ""),
                "freshness": fields.get("freshness", ""),
                "freshness_now": freshness_from_published(fields.get("published", ""), now),
                "tc_pair": fields.get("tc_pair", ""),
                "symbol": fields.get("symbol", ""),
                "trend": fields.get("trend", ""),
                "horizon": fields.get("horizon", ""),
                "rr": fields.get("rr", ""),
                "assessment": fields.get("assessment", ""),
                "pivot": fields.get("pivot", ""),
                "entry": fields.get("entry", ""),
                "targets": fields.get("targets", ""),
                "support": fields.get("support", ""),
                "resistance": fields.get("resistance", ""),
                "score_action": fields.get("score_action", ""),
                "score_confidence": fields.get("score_confidence", ""),
                "score_reason": fields.get("score_reason", ""),
                "ai_score": fields.get("ai_score", ""),
                "ai_reason": fields.get("ai_reason", ""),
                "source": fields.get("source", ""),
            }
        )

    columns = [
        "archived_at",
        "symbol_key",
        "bias",
        "file_mtime",
        "file_age_s",
        "detail_sha",
        "detail",
        "asof",
        "published",
        "published_local_gmt1",
        "published_age_h",
        "freshness",
        "freshness_now",
        "tc_pair",
        "symbol",
        "trend",
        "horizon",
        "rr",
        "assessment",
        "pivot",
        "entry",
        "targets",
        "support",
        "resistance",
        "score_action",
        "score_confidence",
        "score_reason",
        "ai_score",
        "ai_reason",
        "source",
    ]
    with tempfile.NamedTemporaryFile("w", newline="", delete=False, encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: one_line(v) for k, v in row.items()})
        tmp = fh.name

    sql = """
CREATE TABLE IF NOT EXISTS tc_signal_snapshots (
  id bigserial PRIMARY KEY,
  archived_at timestamptz NOT NULL,
  symbol_key text NOT NULL,
  bias numeric,
  file_mtime timestamptz,
  file_age_s integer,
  detail_sha text NOT NULL,
  detail text,
  asof text,
  published text,
  published_local_gmt1 text,
  published_age_h numeric,
  freshness text,
  tc_pair text,
  symbol text,
  trend text,
  horizon text,
  rr text,
  assessment text,
  pivot text,
  entry text,
  targets text,
  support text,
  resistance text,
  score_action text,
  score_confidence integer,
  score_reason text,
  ai_score text,
  ai_reason text,
  source text
);
CREATE INDEX IF NOT EXISTS idx_tc_signal_snapshots_archived ON tc_signal_snapshots(archived_at);
CREATE INDEX IF NOT EXISTS idx_tc_signal_snapshots_symbol ON tc_signal_snapshots(symbol_key);
ALTER TABLE tc_signal_snapshots ADD COLUMN IF NOT EXISTS freshness_now text;
CREATE TEMP TABLE tc_signal_snapshots_import (LIKE tc_signal_snapshots INCLUDING DEFAULTS);
COPY tc_signal_snapshots_import(archived_at,symbol_key,bias,file_mtime,file_age_s,detail_sha,detail,asof,published,published_local_gmt1,published_age_h,freshness,freshness_now,tc_pair,symbol,trend,horizon,rr,assessment,pivot,entry,targets,support,resistance,score_action,score_confidence,score_reason,ai_score,ai_reason,source)
FROM '/tmp/tc_snapshots.csv' WITH CSV HEADER;
INSERT INTO tc_signal_snapshots(archived_at,symbol_key,bias,file_mtime,file_age_s,detail_sha,detail,asof,published,published_local_gmt1,published_age_h,freshness,freshness_now,tc_pair,symbol,trend,horizon,rr,assessment,pivot,entry,targets,support,resistance,score_action,score_confidence,score_reason,ai_score,ai_reason,source)
SELECT archived_at,symbol_key,bias,file_mtime,file_age_s,detail_sha,detail,asof,published,published_local_gmt1,published_age_h,freshness,freshness_now,tc_pair,symbol,trend,horizon,rr,assessment,pivot,entry,targets,support,resistance,score_action,score_confidence,score_reason,ai_score,ai_reason,source
FROM tc_signal_snapshots_import;
SELECT count(*) FROM tc_signal_snapshots_import;
"""
    run(["docker", "cp", tmp, f"{PG_CONTAINER}:/tmp/tc_snapshots.csv"])
    subprocess.run(["docker", "exec", PG_CONTAINER, "chmod", "0644", "/tmp/tc_snapshots.csv"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    proc = subprocess.run(
        ["docker", "exec", "-i", PG_CONTAINER, "psql", "-U", "trading", "-d", "trading", "-v", "ON_ERROR_STOP=1"],
        input=sql.encode("utf-8"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    subprocess.run(["docker", "exec", PG_CONTAINER, "rm", "-f", "/tmp/tc_snapshots.csv"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.unlink(tmp)
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr.decode("utf-8", "replace"))
        return proc.returncode
    sys.stdout.write(proc.stdout.decode("utf-8", "replace"))
    print(f"[tc_archive_common] archived={len(rows)}")
    return 0


def shquote(s):
    return "'" + str(s).replace("'", "'\"'\"'") + "'"


if __name__ == "__main__":
    raise SystemExit(main())
