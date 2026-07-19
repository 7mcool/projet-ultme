"""Digest quotidien OMNI v2 : bilan MESURÉ des trades zone réels clôturés (win%/R/PF/P&L) → Telegram.
Lancé par un cron 1×/jour (`python -m orderflow.strategy.digest [jours]`). Flux « mesure honnête ».
"""
from __future__ import annotations

import asyncio
import logging
import sys

from ..storage import Storage
from . import notify as notify_mod

log = logging.getLogger("orderflow.strategy.digest")


async def run(days: int = 1) -> None:
    storage = Storage()
    await storage.connect()
    if storage.pool is None:
        log.info("digest : Postgres désactivé — rien à envoyer.")
        return
    st = await storage.digest_stats(days)
    if st is None:
        return
    await notify_mod.send(notify_mod.format_digest(st, days))
    log.info("digest envoyé (%dj) : n=%s", days, st.get("n"))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    d = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    asyncio.run(run(d))
