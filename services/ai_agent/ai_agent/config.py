"""Configuration par variables d'environnement (fichier /opt/ai-agent/agent.env sur le VPS, hors Git)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

# Les 16 instruments du cerveau OMNI (noms broker Exness, suffixe « m »). L'agent peut en demander d'autres.
DEFAULT_UNIVERSE = (
    "EURUSDm", "GBPUSDm", "USDJPYm", "AUDUSDm", "NZDUSDm", "USDCADm", "USDCHFm", "USDSGDm",
    "XAUUSDm", "XAGUSDm", "BTCUSDm", "ETHUSDm", "USTECm", "US500m", "JP225m", "AUS200m",
)
COMMON_FILES = ("/var/lib/docker/volumes/metatrader-5-umed_mt5-config/_data/.wine/drive_c/users/abc/AppData/"
                "Roaming/MetaQuotes/Terminal/Common/Files")



def _env(name: str, default: str) -> str:
    v = os.environ.get(name, "").strip()
    return v if v else default


def _flag(name: str, default: bool) -> bool:
    """Valeur vide = défaut (jamais « coupé » par une ligne effacée par erreur)."""
    v = os.environ.get(name, "").strip().lower()
    return default if v == "" else v not in ("0", "false", "off", "no")


@dataclass(frozen=True)
class Settings:
    # Compte : l'agent refuse tout ordre si le terminal n'est pas connecté à CE compte.
    expected_login: int = field(default_factory=lambda: int(_env("AI_AGENT_LOGIN", "436506275")))
    # Réel interdit tant que l'utilisateur ne le décide pas explicitement (charte, Zone 2).
    allow_real: bool = field(default_factory=lambda: _flag("AI_AGENT_ALLOW_REAL", False))
    magic: int = field(default_factory=lambda: int(_env("AI_AGENT_MAGIC", "770077")))
    max_risk_pct: float = field(default_factory=lambda: float(_env("AI_AGENT_MAX_RISK_PCT", "1.0")))
    universe: tuple[str, ...] = field(default_factory=lambda: tuple(
        s for s in _env("AI_AGENT_UNIVERSE", ",".join(DEFAULT_UNIVERSE)).split(",") if s))

    # Cerveau : modèle open source servi par Ollama sur le VPS (écoute seulement en local).
    ollama_url: str = field(default_factory=lambda: _env("OLLAMA_URL", "http://127.0.0.1:11434"))
    model: str = field(default_factory=lambda: _env("AI_AGENT_MODEL", "qwen3:8b"))
    think: bool = field(default_factory=lambda: _flag("AI_AGENT_THINK", True))
    num_ctx: int = field(default_factory=lambda: int(_env("AI_AGENT_NUM_CTX", "16384")))
    temperature: float = field(default_factory=lambda: float(_env("AI_AGENT_TEMPERATURE", "0.4")))
    max_turns: int = field(default_factory=lambda: int(_env("AI_AGENT_MAX_TURNS", "25")))
    request_timeout_s: int = field(default_factory=lambda: int(_env("AI_AGENT_REQUEST_TIMEOUT_S", "900")))
    cycle_timeout_min: int = field(default_factory=lambda: int(_env("AI_AGENT_CYCLE_TIMEOUT_MIN", "45")))

    # Garde-fous compte de la charte (coupables par l'utilisateur seulement).
    guards: bool = field(default_factory=lambda: _flag("AI_AGENT_GUARDS", True))
    daily_stop_pct: float = 2.0
    daily_target_pct: float = 1.0
    loss_streak_max: int = 3
    max_open: int = field(default_factory=lambda: int(_env("AI_AGENT_MAX_OPEN", "2")))

    # Accès MT5 (conventions des scripts /opt/mt5-monitor).
    mt5_container: str = field(default_factory=lambda: _env("MT5_CONTAINER", "metatrader-5-umed-mt5-1"))
    pywin_target: str = field(default_factory=lambda: _env(
        "AI_AGENT_PYWIN_TARGET", "/config/.wine/drive_c/Program Files (x86)/Python39-32/python.exe"))
    pywin_link: str = field(default_factory=lambda: _env("AI_AGENT_PYWIN_LINK", "/tmp/pywin.exe"))
    common_files: str = field(default_factory=lambda: _env("AI_AGENT_COMMON_FILES", COMMON_FILES))

    data_dir: Path = field(default_factory=lambda: Path(_env("AI_AGENT_DATA_DIR", "/opt/ai-agent/data")))
    # Même bot que /opt/mt5-monitor (monitor.env) ; plusieurs chats séparés par , ou ;
    telegram_token: str = field(default_factory=lambda: _env(
        "AI_AGENT_TELEGRAM_TOKEN", _env("TELEGRAM_BOT_TOKEN", _env("TELEGRAM_TOKEN", ""))))
    telegram_chat_id: str = field(default_factory=lambda: _env(
        "AI_AGENT_TELEGRAM_CHAT_ID", _env("TELEGRAM_CHAT_ID", _env("TELEGRAM_CHAT", ""))))

    @property
    def stop_file(self) -> Path:
        return self.data_dir.parent / "STOP"
