"""Configuration centralisee, lue depuis les variables d'environnement (.env)."""
from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


def _parse_ids(raw: str) -> set[int]:
    out: set[int] = set()
    for part in (raw or "").replace(";", ",").split(","):
        part = part.strip()
        if part.lstrip("-").isdigit():
            out.add(int(part))
    return out


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False
    )

    telegram_bot_token: str = ""
    telegram_admin_ids: str = ""
    telegram_readonly_ids: str = ""
    # IDs autorisés à TRADER depuis Telegram (actions manuelles : ouvrir/fermer/modifier).
    # Les admins sont implicitement traders. L'oncle doit être listé ici pour trader.
    telegram_trader_ids: str = ""
    # Secret du pont de commande bot→EA (hex aléatoire, MÊME valeur que TG_CMD_SECRET.txt
    # côté MT5). Vide = pont désactivé.
    tg_cmd_secret: str = ""

    deepseek_api_key: str = ""
    deepseek_model: str = "deepseek-chat"
    deepseek_base_url: str = "https://api.deepseek.com"

    database_url: str = "sqlite+aiosqlite:///data/bot.db"
    trading_database_url: str = ""

    environment: str = "demo"
    max_context_messages: int = 12
    rate_limit_per_minute: int = 20
    request_timeout_s: int = 60
    voice_tts_enabled: bool = True
    # Voix FÉMININE française de dernière génération (qualité supérieure demandée 2026-07-19) :
    # VivienneMultilingualNeural > DeniseNeural en naturel. Surchargable via VOICE_TTS_VOICE.
    voice_tts_voice: str = "fr-FR-VivienneMultilingualNeural"
    voice_tts_rate: str = "+0%"
    # Volume MT5 monté en LECTURE SEULE ici (calendrier éco, ACCT, TG_POS, TG_CMD_ON…) ;
    # la SEULE zone inscriptible est mt5_cmd_dir (sous-dossier tg_bridge monté rw à part) —
    # le bot ne peut ni s'auto-activer ni toucher aux feeds du moteur automatique.
    mt5_files_dir: str = "/mt5data/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
    mt5_cmd_dir: str = "/mt5cmd"
    # Brief vocal rédigé par l'IA (texte raconté, jamais de chiffres — garde stricte +
    # repli template si l'IA est indisponible ou laisse passer un chiffre).
    voice_ai_narrative: bool = True
    # Briefs AUTOMATIQUES (heure locale Bénin UTC+1) envoyés à tous les IDs autorisés.
    voice_brief_enabled: bool = True
    voice_brief_hours: str = "07:00,13:00,20:00"
    voice_brief_utc_offset: int = 1
    # Rappel écrit « tes trades + ton compte » (positions, ordres, compte) — créneau à part
    # du brief vocal, réglable à chaud dans ⚙️ Réglages système.
    trades_report_enabled: bool = True
    trades_report_hours: str = "07:00"

    # --- 🎙️ VOCAUX REÇUS (transcription LOCALE, cf. bot/transcribe.py) ---
    # Machine mesurée : 2 cœurs, ~3 Go de RAM libre, 18 Go de disque, PAS de binaire ffmpeg
    # (inutile : faster-whisper décode via PyAV, dont la roue embarque son propre FFmpeg).
    voice_input_enabled: bool = True
    voice_input_max_seconds: int = 120          # au-delà : refus expliqué, jamais un silence
    voice_input_max_mb: float = 20.0            # plafond de téléchargement Telegram de toute façon
    # Modèle : base = 148 Mo sur disque, le bon compromis pour 2 cœurs (tiny=78 Mo, small=486 Mo).
    stt_model: str = "base"
    stt_device: str = "cpu"
    stt_compute_type: str = "int8"              # quantifié : moitié moins de RAM
    stt_cpu_threads: int = 1                    # 2 cœurs partagés avec le reste du bot
    stt_language: str = "fr"
    # Cache du modèle DANS le volume persistant (./data:/app/data) : téléchargé UNE fois.
    stt_cache_dir: str = "data/models"
    stt_idle_release_s: int = 600               # modèle relâché après 10 min sans vocal

    @property
    def admin_ids(self) -> set[int]:
        return _parse_ids(self.telegram_admin_ids)

    @property
    def readonly_ids(self) -> set[int]:
        # Les admins sont implicitement autorises en lecture.
        return _parse_ids(self.telegram_readonly_ids) | self.admin_ids

    @property
    def trader_ids(self) -> set[int]:
        # Les admins tradent toujours ; les autres doivent être listés explicitement.
        return _parse_ids(self.telegram_trader_ids) | self.admin_ids

    @property
    def allowed_ids(self) -> set[int]:
        # trader_ids inclus (fix revue) : un ID listé seulement comme trader ne doit pas
        # être rejeté par le middleware avant même d'atteindre les handlers.
        return self.admin_ids | self.readonly_ids | self.trader_ids

    def role_of(self, user_id: int) -> str:
        if user_id in self.admin_ids:
            return "admin"
        if user_id in _parse_ids(self.telegram_readonly_ids):
            return "readonly"
        return "none"


settings = Settings()
