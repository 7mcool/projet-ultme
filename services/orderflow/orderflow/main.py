"""Point d'entree Order Flow : connecte l'exchange, alimente les moteurs, publie snapshots + alertes."""
from __future__ import annotations

import asyncio
import logging
import os
import time

from . import telegram
from .alerts import AlertEngine, format_alert
from .config import settings
from .engine import SymbolEngine
from .providers.binance import BinanceProvider
from .storage import Storage

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
log = logging.getLogger("orderflow")


def _bridge_base(symbol: str) -> str:
    for q in ("USDT", "USDC", "USD"):
        if symbol.endswith(q):
            return symbol[: -len(q)]
    return symbol


def write_bridge(symbol: str, snap: dict) -> None:
    """Ecrit OF_<BASE>.txt (score) dans le Common/Files de MT5, de facon atomique. OMNI le lit pour BTC/ETH."""
    d = settings.crypto_bridge_dir
    if not d:
        return
    base = _bridge_base(symbol) or symbol
    sc = snap["score"]
    # ts = fraîcheur des DONNÉES (dernier trade/carnet reçu), pas l'heure d'écriture — même
    # contrat que crypto_of_state.ts : un flux coupé doit se VOIR (ts=0 tant qu'aucune donnée).
    line = (f"score={sc} dir={1 if sc > 0 else (-1 if sc < 0 else 0)} label={snap['label']} "
            f"price={snap['price']} ts={int(snap.get('data_ts') or 0)}")
    tmp = os.path.join(d, f".OF_{base}.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(line)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, os.path.join(d, f"OF_{base}.txt"))


async def main() -> None:
    symbols = [s.upper() for s in settings.symbol_list]
    if not symbols:
        raise SystemExit("CRYPTO_SYMBOLS est vide.")

    provider = BinanceProvider(settings.crypto_market)
    engines = {s: SymbolEngine("binance", s) for s in symbols}
    storage = Storage()
    await storage.connect()
    alerts = AlertEngine()
    last_saved = {s: 0 for s in engines}

    def on_trade(t):
        e = engines.get(t.symbol.upper())
        if e:
            e.on_trade(t)

    def on_book(ob):
        e = engines.get(ob.symbol.upper())
        if e:
            e.on_book(ob)

    async def periodic():
        tick = 0
        while True:
            await asyncio.sleep(5)
            now = int(time.time() * 1000)
            tick += 1
            try:
                for s, e in engines.items():
                    new = [c for c in e.candles if c["ts"] > last_saved[s]]
                    if new:
                        await storage.save_candles([{"exchange": "binance", "symbol": s, **c} for c in new])
                        last_saved[s] = new[-1]["ts"]
                    snap = e.snapshot()
                    write_bridge(s, snap)   # pont vers OMNI (OF_<BASE>.txt)
                    await storage.upsert_of_state({   # état lu par le cerveau stratégie (confirmation POI)
                        "exchange": "binance", "symbol": s, "score": snap["score"],
                        "delta": snap["delta"], "cvd": snap["cvd"], "price": snap["price"],
                        "absorption_buy": snap.get("absorption_buy", 0), "absorption_sell": snap.get("absorption_sell", 0),
                        "poc": snap.get("poc"), "val": snap.get("val"), "vah": snap.get("vah"),
                        # ts = fraîcheur des DONNÉES Binance (dernier trade/carnet), PAS l'heure de
                        # cette boucle (corrigé 21/07) : estampillé now, un WebSocket coupé depuis
                        # des heures paraissait « frais » à 5 s près et le garde-fou
                        # strategy_of_max_age_seconds ne pouvait structurellement jamais déclencher.
                        "ts": snap.get("data_ts"),
                    })
                    if tick % 6 == 0:      # battement ~30s : preuve visible du calcul
                        log.info("%s prix=%s score=%d (%s) delta=%.0f cvd=%.0f obi=%.2f tps=%.1f",
                                 s, snap["price"], snap["score"], snap["label"], snap["delta"], snap["cvd"],
                                 snap["ob_imbalance"], snap["trades_per_second"])
                    for a in alerts.evaluate(snap, now):
                        await storage.save_alert(a)
                        await telegram.send(format_alert(a))
                if tick % 720 == 0:      # ~ toutes les heures
                    await storage.purge()
            except Exception as ex:  # noqa: BLE001 — une panne transitoire (Postgres, pont absent)
                # ne doit pas tuer periodic() : son crash faisait lever asyncio.gather et arrêtait
                # TOUT le service, y compris l'ingestion WebSocket conçue pour survivre à tout.
                log.warning("periodic: %s: %s (cycle saute, on continue)", type(ex).__name__, ex)

    log.info("Order Flow demarre : %s %s (%s)", provider.name, settings.crypto_market, ", ".join(engines))
    tasks = [provider.run(symbols, on_trade, on_book), periodic()]
    if settings.crypto_futures_observe:   # OBSERVATION futures (shadow) : tâche séparée, n'altère pas le spot
        from .futures_observe import FuturesObserver
        log.info("Futures OBSERVATION activée (SHADOW, ne pilote rien) : %s", ", ".join(symbols))
        tasks.append(FuturesObserver(symbols, storage).run())
    try:
        await asyncio.gather(*tasks)
    except asyncio.CancelledError:
        log.info("Arret Order Flow.")


if __name__ == "__main__":
    asyncio.run(main())
