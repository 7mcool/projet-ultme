import os
import time

from orderflow import healthcheck
from orderflow.config import settings


def test_healthcheck_fresh_and_stale(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    p = tmp_path / "HEALTH.txt"
    p.write_text("ok\n", encoding="utf-8")
    assert healthcheck.check("HEALTH.txt", 10)[0] is True
    old = time.time() - 60
    os.utime(p, (old, old))
    ok, message = healthcheck.check("HEALTH.txt", 10)
    assert ok is False and "stale" in message
