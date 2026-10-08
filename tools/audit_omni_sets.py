#!/usr/bin/env python3
"""Verify that OMNI .set keys still match EA_OMNI inputs and expose hard guards."""
from __future__ import annotations

import argparse
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INPUT_RE = re.compile(
    r"^\s*input\s+(?!group\b)[A-Za-z_]\w*(?:\s*<[^>]+>)?\s+"
    r"([A-Za-z_]\w*)\s*=\s*([^;]+);"
)
CRITICAL = {
    "AllowDemoOnly",
    "DiagnosticOnly",
    "RiskPercentMax",
    "UseZoneFeed",
    "ZoneRiskPercentMax",
    "ZoneMaxDailyLossPct",
    "ZoneMaxCommittedRiskPctV2",
    "ZoneMaxDrawdownPct",
    "ZoneMaxAggregateRiskPct",
    "ZoneIncludeAllAccountExposure",
    "ZoneMaxPositionsPerSymbol",
    "ZoneMaxEntriesPerHour",
    "ZoneFeedMaxAgeMinutes",
    "ZoneLimitOrdersOnly",
    "ExecuteEverything",
    "AlphaGoCanExecute",
}


def ea_inputs(path: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
        match = INPUT_RE.match(line)
        if match:
            result[match.group(1)] = match.group(2).strip()
    return result


def set_values(path: Path) -> tuple[dict[str, str], list[str]]:
    result: dict[str, str] = {}
    duplicates: list[str] = []
    for raw in path.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", ";")) or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key in result:
            duplicates.append(key)
        result[key] = value.split("||", 1)[0].strip()
    return result, duplicates


def truth(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


def audit(path: Path, inputs: dict[str, str]) -> tuple[list[str], list[str]]:
    values, duplicates = set_values(path)
    errors = [f"clé inconnue: {key}" for key in sorted(set(values) - set(inputs))]
    errors += [f"clé dupliquée: {key}" for key in sorted(set(duplicates))]
    warnings = [f"garde implicite (défaut EA): {key}" for key in sorted(CRITICAL - set(values))]

    name = path.as_posix().upper()
    if "SAFE_DEMO" in name:
        if not truth(values.get("AllowDemoOnly", "")):
            errors.append("SAFE_DEMO doit garder AllowDemoOnly=true")
        if not truth(values.get("DiagnosticOnly", "")):
            errors.append("SAFE_DEMO doit garder DiagnosticOnly=true")
    if "RESEARCH_AGGRESSIVE" in name and not truth(values.get("AllowDemoOnly", "")):
        errors.append("RESEARCH_AGGRESSIVE doit rester limité à la démo")
    if truth(values.get("UseZoneFeed", inputs.get("UseZoneFeed", "false"))):
        if not truth(values.get(
                "ZoneIncludeAllAccountExposure",
                inputs.get("ZoneIncludeAllAccountExposure", "false"))):
            errors.append("moteur zone sans prise en compte de toute l'exposition du compte")

    diagnostic = truth(values.get("DiagnosticOnly", inputs.get("DiagnosticOnly", "false")))
    demo_only = truth(values.get("AllowDemoOnly", inputs.get("AllowDemoOnly", "false")))
    mode = "SHADOW" if diagnostic else ("DEMO_CAPABLE" if demo_only else "REAL_CAPABLE")
    warnings.insert(0, f"mode déclaré: {mode}")
    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ea", type=Path, default=ROOT / "src" / "EA_OMNI.mq5")
    parser.add_argument("--sets", type=Path, default=ROOT / "sets")
    parser.add_argument("--strict", action="store_true",
                        help="fail also when a critical guard relies on an EA default")
    args = parser.parse_args()

    inputs = ea_inputs(args.ea)
    files = sorted(args.sets.rglob("EA_OMNI*.set"))
    failures = 0
    for path in files:
        errors, warnings = audit(path, inputs)
        rel = path.relative_to(ROOT)
        print(f"{rel}:")
        for item in warnings:
            print(f"  INFO {item}")
        for item in errors:
            print(f"  ERROR {item}")
        if errors or (args.strict and any("garde implicite" in w for w in warnings)):
            failures += 1
    print(f"SUMMARY files={len(files)} inputs={len(inputs)} failing={failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
