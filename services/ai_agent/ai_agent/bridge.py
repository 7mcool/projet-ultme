"""Côté hôte : exécute mt5_bridge.py DANS le conteneur MT5/Wine via `docker exec` (même méthode que
les scripts /opt/mt5-monitor). Les règles de sécurité voyagent avec chaque requête de trading."""
from __future__ import annotations

import base64
import json
import subprocess
from pathlib import Path

from .config import Settings
from .mt5_bridge import MARKER

BRIDGE_SRC = Path(__file__).with_name("mt5_bridge.py")
BRIDGE_DST = "/tmp/aiag_bridge.py"
TRADING_CMDS = {"order", "modify", "close", "cancel"}


class BridgeError(RuntimeError):
    pass


class DockerBridge:
    def __init__(self, s: Settings):
        self.s = s
        self._installed = False

    def _install(self) -> None:
        c = self.s.mt5_container
        try:
            subprocess.run(["docker", "cp", str(BRIDGE_SRC), f"{c}:{BRIDGE_DST}"], check=True, capture_output=True,
                           timeout=60)
            subprocess.run(["docker", "exec", c, "ln", "-sf", self.s.pywin_target, self.s.pywin_link],
                           check=True, capture_output=True, timeout=60)
        except (subprocess.SubprocessError, OSError) as e:
            raise BridgeError(f"installation du pont MT5 impossible : {e}") from e
        self._installed = True

    def call(self, cmd: str, **args) -> dict:
        if not self._installed:
            self._install()
        req = {"cmd": cmd, "magic": self.s.magic, **args}
        if cmd in TRADING_CMDS:
            req.update(expected_login=self.s.expected_login, allow_real=self.s.allow_real,
                       max_risk_pct=self.s.max_risk_pct)
        payload = base64.b64encode(json.dumps(req).encode()).decode()
        try:
            proc = subprocess.run(
                ["docker", "exec", "-u", "abc", self.s.mt5_container, "wine", self.s.pywin_link, BRIDGE_DST, payload],
                capture_output=True, text=True, timeout=120,
            )
        except (subprocess.SubprocessError, OSError) as e:
            # le processus peut continuer dans le conteneur : pour un ordre, l'issue est INCONNUE
            raise BridgeError(f"pont MT5 sans réponse ({type(e).__name__}) — état inconnu") from e
        lines = [ln for ln in proc.stdout.splitlines() if ln.startswith(MARKER)]
        if not lines:
            raise BridgeError(f"pont MT5 muet (code {proc.returncode}) : {proc.stderr.strip()[-300:]}")
        return json.loads(lines[-1][len(MARKER):])
