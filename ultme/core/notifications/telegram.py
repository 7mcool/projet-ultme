"""
Telegram notifications ULTME.
Configurer dans .env :
  TELEGRAM_BOT_TOKEN=...
  TELEGRAM_CHAT_ID=...
"""
import os
import httpx
from loguru import logger

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID", "")

_URL = "https://api.telegram.org/bot{token}/sendMessage"


def send(message: str) -> bool:
    """Envoie un message Telegram. Silencieux si token absent."""
    if not BOT_TOKEN or not CHAT_ID:
        return False
    try:
        r = httpx.post(
            _URL.format(token=BOT_TOKEN),
            json={"chat_id": CHAT_ID, "text": message, "parse_mode": "HTML"},
            timeout=5,
        )
        return r.status_code == 200
    except Exception as e:
        logger.debug(f"[TG] Erreur : {e}")
        return False


def trade_opened(symbol: str, direction: str, lots: float, entry: float, sl: float, tp: float, rr: float = 0):
    msg = (
        f"🟢 <b>ULTME TRADE</b>\n"
        f"{direction} {symbol} — {lots} lots\n"
        f"Entrée : {entry}\n"
        f"SL : {sl}  |  TP : {tp}\n"
        f"R:R : 1:{rr:.1f}"
    )
    send(msg)


def trade_partial_close(symbol: str, direction: str, lots_closed: float, r_level: float, lots_remain: float):
    msg = (
        f"📦 <b>PARTIAL CLOSE</b> {symbol}\n"
        f"{lots_closed} lots fermés à +{r_level:.1f}R\n"
        f"Reste : {lots_remain} lots | SL → breakeven"
    )
    send(msg)


def trade_pyramid(symbol: str, direction: str, lots: float, r_trigger: float):
    msg = (
        f"🔺 <b>PYRAMIDE</b> {symbol}\n"
        f"+{lots} lots {direction} ajoutés à +{r_trigger:.1f}R\n"
        f"SL = breakeven précédent"
    )
    send(msg)


def news_alert(symbol: str, event: str, minutes: int):
    msg = (
        f"⚠️ <b>NEWS IMMINENTE</b>\n"
        f"{symbol} — {event}\n"
        f"Dans {minutes} min — position prudente"
    )
    send(msg)


def session_start(balance: float):
    send(f"🚀 <b>ULTME SESSION</b> démarrée\nCapital : ${balance:.2f}")


def session_error(error: str):
    send(f"🔴 <b>ULTME ERREUR</b>\n{error[:200]}")
