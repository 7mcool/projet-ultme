"""
Filtre horaire de session — London/NY overlap.

Fenêtre validée par les formations :
  London/NY overlap = 12h-16h GMT = 14h-18h Paris (hiver) / 13h-17h GMT+2 (été)

  L'utilisateur a prouvé : "mercredi entre 12h et 17h" heure Paris = peak volatilité news.
  On utilise UTC+1 fixe (proche réalité sans DST dynamique).
"""
from datetime import datetime, timezone, timedelta

# UTC+1 = Paris hiver (proche de la pratique réelle de l'utilisateur)
PARIS_OFFSET = timedelta(hours=1)


def now_paris() -> datetime:
    return datetime.now(timezone.utc).astimezone(timezone(PARIS_OFFSET))


def is_session_active(now: datetime = None) -> bool:
    """True pendant London/NY overlap : 12h00–17h59 Paris."""
    if now is None:
        now = now_paris()
    return 12 <= now.hour < 18


def is_trading_day(now: datetime = None) -> bool:
    """True lundi–vendredi."""
    if now is None:
        now = now_paris()
    return now.weekday() < 5


def is_peak_session(now: datetime = None) -> bool:
    """Peak session mercredi (NFP/FOMC) 12h–17h Paris."""
    if now is None:
        now = now_paris()
    return is_trading_day(now) and is_session_active(now)


def minutes_until_session(now: datetime = None) -> int:
    """Minutes avant la prochaine ouverture de session (12h Paris)."""
    if now is None:
        now = now_paris()
    target = now.replace(hour=12, minute=0, second=0, microsecond=0)
    if now >= target:
        # Déjà passé aujourd'hui → demain
        target = target + timedelta(days=1)
    delta = target - now
    return max(0, int(delta.total_seconds() / 60))


def session_status_str(now: datetime = None) -> str:
    """Retourne un string lisible pour l'affichage."""
    if now is None:
        now = now_paris()
    if not is_trading_day(now):
        return f"WEEKEND ({now.strftime('%A %H:%M')})"
    if is_session_active(now):
        return f"SESSION ACTIVE ({now.strftime('%H:%M')} Paris)"
    mins = minutes_until_session(now)
    return f"HORS SESSION — dans {mins} min ({now.strftime('%H:%M')} Paris)"
