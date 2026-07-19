"""Docker healthcheck: verify that a bridge heartbeat exists and is fresh."""
from __future__ import annotations

import os
import sys
import time

from .config import settings


def check(name: str, max_age_s: float) -> tuple[bool, str]:
    if not settings.crypto_bridge_dir:
        return False, "CRYPTO_BRIDGE_DIR is empty"
    path = os.path.join(settings.crypto_bridge_dir, name)
    try:
        age = max(0.0, time.time() - os.path.getmtime(path))
    except OSError as exc:
        return False, f"{name}: {type(exc).__name__}"
    if age > max_age_s:
        return False, f"{name}: stale age={age:.1f}s max={max_age_s:.1f}s"
    return True, f"{name}: ok age={age:.1f}s"


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: python -m orderflow.healthcheck FILE MAX_AGE_SECONDS")
        return 2
    try:
        max_age = float(sys.argv[2])
    except ValueError:
        print("MAX_AGE_SECONDS must be numeric")
        return 2
    ok, message = check(sys.argv[1], max_age)
    print(message)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
