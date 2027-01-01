"""
Calendrier économique — ForexFactory XML feed.
Retourne les annonces haute/medium impact du jour avec heure UTC.
"""

try:
    import defusedxml.ElementTree as ET
    from defusedxml.common import DefusedXmlException
except ImportError:
    import xml.etree.ElementTree as ET  # fallback si defusedxml absent
    DefusedXmlException = Exception
from datetime import datetime, timezone, date
from typing import Optional
import httpx
from loguru import logger


FF_URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.xml"

HIGH_IMPACT_CURRENCIES = {"USD", "EUR", "JPY", "XAU", "GBP"}
INSTRUMENT_CURRENCY = {
    "EURUSD": {"EUR", "USD"},
    "USDJPY": {"USD", "JPY"},
    "XAUUSD": {"XAU", "USD"},
}


def fetch_events(instrument: Optional[str] = None, min_impact: str = "Medium") -> list[dict]:
    """
    Retourne les événements économiques du jour.

    Args:
        instrument : filtre sur les devises de l'instrument (ex "EURUSD")
        min_impact : "High" ou "Medium" (inclut les deux si "Medium")

    Returns:
        Liste de dicts : {title, currency, impact, datetime_utc, forecast, previous}
    """
    try:
        r = httpx.get(FF_URL, timeout=10, follow_redirects=False)
        r.raise_for_status()
    except Exception as e:
        logger.warning(f"Calendrier indisponible : {e}")
        return []

    try:
        root = ET.fromstring(r.content)
    except (ET.ParseError, DefusedXmlException) as e:
        logger.warning(f"Calendrier XML invalide : {e}")
        return []

    today = date.today()
    impact_filter = {"High"} if min_impact == "High" else {"High", "Medium"}

    currencies_wanted = None
    if instrument:
        currencies_wanted = INSTRUMENT_CURRENCY.get(instrument.upper())

    events = []
    for item in root.iter("event"):
        impact = item.findtext("impact", "").strip()
        if impact not in impact_filter:
            continue

        currency = item.findtext("currency", "").strip().upper()
        if currencies_wanted and currency not in currencies_wanted:
            continue

        # Parse date/time
        date_str = item.findtext("date", "").strip()
        time_str = item.findtext("time", "").strip()
        dt = _parse_dt(date_str, time_str)
        if dt is None or dt.date() != today:
            continue

        events.append({
            "title":        item.findtext("title", "").strip(),
            "currency":     currency,
            "impact":       impact,
            "datetime_utc": dt,
            "forecast":     item.findtext("forecast", "").strip(),
            "previous":     item.findtext("previous", "").strip(),
        })

    events.sort(key=lambda e: e["datetime_utc"])
    return events


def next_event_minutes(instrument: str, min_impact: str = "High") -> Optional[int]:
    """
    Minutes avant le prochain événement haute impact sur cet instrument.
    Retourne None si aucun événement aujourd'hui.
    """
    events = fetch_events(instrument=instrument, min_impact=min_impact)
    if not events:
        return None
    now = datetime.now(timezone.utc)
    for ev in events:
        delta = (ev["datetime_utc"] - now).total_seconds() / 60
        if delta > -5:  # inclut les events qui viennent de passer (5 min grace)
            return int(delta)
    return None


def _parse_dt(date_str: str, time_str: str) -> Optional[datetime]:
    """Parse ForexFactory date + time → datetime UTC."""
    # FF format: date="01-01-2027", time="8:30am"
    for fmt in ("%m-%d-%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            d = datetime.strptime(date_str, fmt).date()
            break
        except ValueError:
            continue
    else:
        return None

    if not time_str or time_str.lower() in ("all day", "tentative", ""):
        return datetime(d.year, d.month, d.day, 0, 0, tzinfo=timezone.utc)

    for fmt in ("%I:%M%p", "%I:%M %p", "%H:%M"):
        try:
            t = datetime.strptime(time_str.lower().replace(" ", ""), fmt).time()
            break
        except ValueError:
            continue
    else:
        return None

    # ForexFactory affiche en heure US Eastern (UTC-5 hiver, UTC-4 été)
    # On approxime à UTC-5 (valeur conservative)
    from datetime import timedelta
    dt_local = datetime(d.year, d.month, d.day, t.hour, t.minute, tzinfo=timezone.utc)
    dt_utc = dt_local + timedelta(hours=5)  # EST → UTC
    return dt_utc


def print_today(instrument: Optional[str] = None):
    """Affiche les événements du jour (debug/status)."""
    events = fetch_events(instrument=instrument, min_impact="Medium")
    if not events:
        print("  Aucun événement haute/medium impact aujourd'hui.")
        return
    for ev in events:
        dt_local = ev["datetime_utc"].strftime("%H:%M UTC")
        print(f"  [{ev['impact']:6}] {dt_local}  {ev['currency']:4}  {ev['title']}")
        if ev["forecast"]:
            print(f"           Forecast: {ev['forecast']}  Prev: {ev['previous']}")
