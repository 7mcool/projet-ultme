"""Moteur d'alertes Order Flow : regles simples + cooldown anti-repetition. Observations, jamais des ordres."""
from __future__ import annotations

from .config import settings


class AlertEngine:
    def __init__(self) -> None:
        self._last: dict[tuple[str, str], int] = {}

    def _ready(self, symbol: str, atype: str, now_ms: int) -> bool:
        key = (symbol, atype)
        if now_ms - self._last.get(key, 0) < settings.crypto_alert_cooldown_s * 1000:
            return False
        self._last[key] = now_ms
        return True

    def evaluate(self, snap: dict, now_ms: int) -> list[dict]:
        out: list[dict] = []
        sym = snap["symbol"]

        def emit(atype, message, value, threshold, confidence, price):
            if self._ready(sym, atype, now_ms):
                out.append({
                    "exchange": snap["exchange"], "symbol": sym, "ts": now_ms, "type": atype,
                    "price": price, "value": value, "threshold": threshold,
                    "message": message, "confidence": confidence,
                })

        # ESSENTIEL uniquement : pression forte (score). Le reste est OFF par defaut (config).
        sc = snap["score"]
        thr = settings.crypto_alert_score_min
        if sc >= thr:
            emit("score_strong_buy", f"Forte pression ACHETEUSE (score {sc}/100)", sc, thr, 0.6, snap["price"])
        elif sc <= -thr:
            emit("score_strong_sell", f"Forte pression VENDEUSE (score {sc}/100)", sc, -thr, 0.6, snap["price"])

        if settings.crypto_alert_ob_enabled:
            obi = snap["ob_imbalance"]
            if abs(obi) >= 0.7:
                txt = "Carnet tres acheteur" if obi > 0 else "Carnet tres vendeur"
                emit("ob_pressure", f"{txt} ({obi:+.2f})", obi, 0.7, 0.5, snap["price"])

        if settings.crypto_alert_bigtrade_min > 0:
            bts = snap.get("big_trades") or []
            if bts and bts[-1]["quote"] >= settings.crypto_alert_bigtrade_min:
                bt = bts[-1]
                side = "achat" if bt["side"] == "buy" else "vente"
                emit("big_trade", f"Grosse transaction ({side}) : {bt['quote']} $", bt["quote"], settings.crypto_alert_bigtrade_min, 0.5, bt["price"])

        return out


def format_alert(a: dict) -> str:
    return (
        f"🔔 <b>Order Flow — {a['symbol']}</b> ({a['exchange']})\n"
        f"{a['message']}\n"
        f"Prix : {a.get('price')} · valeur : {a.get('value')} (seuil {a.get('threshold')})\n"
        f"Confiance : {int((a.get('confidence') or 0) * 100)} %\n"
        f"<i>Observation, pas un ordre.</i>"
    )
