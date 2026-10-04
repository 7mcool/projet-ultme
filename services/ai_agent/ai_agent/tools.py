"""Outils de l'agent : définitions (format « function calling » d'Ollama) + exécution.

Lecture : marché, analyse façon cours, compte, calendrier, journal. Action : ordres, playbook, leçons —
chaque action est journalisée. Les arguments venant d'un petit modèle local sont revalidés ici.
"""
from __future__ import annotations

import inspect
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .config import Settings
from .guards import count_new_order, entry_block
from .memory import Memory, utc_iso

_ORDERFLOW = Path(__file__).resolve().parents[2] / "orderflow"
if str(_ORDERFLOW) not in sys.path:
    sys.path.insert(0, str(_ORDERFLOW))
from orderflow.strategy.news import load_calendar  # noqa: E402
from orderflow.strategy.premium_discount import fib_position, pd_side  # noqa: E402
from orderflow.strategy.structure import detect_bos, detect_choch, find_swings, market_bias  # noqa: E402
from orderflow.strategy.types import Bar as OmniBar  # noqa: E402
from orderflow.strategy.zones import find_fvg, find_order_blocks  # noqa: E402

TIMEFRAMES = ["M5", "M15", "M30", "H1", "H4", "D1", "W1"]
MAX_BARS = 300                     # garde le contexte d'un petit modèle local lisible


def _tool(name: str, description: str, props: dict, required: list[str]) -> dict:
    return {"name": name, "description": description,
            "parameters": {"type": "object", "properties": props, "required": required}}


TOOLS: list[dict] = [
    _tool("market_overview",
          "Vue d'ensemble : bid/ask, spread, variations 1h/24h/5j, ATR H1 et D1, plus haut/bas 24h. "
          "Sans argument = tout l'univers suivi.",
          {"symbols": {"type": "array", "items": {"type": "string"},
                       "description": "Noms broker (ex. EURUSDm). Omettre = univers par défaut."}}, []),
    _tool("get_bars",
          f"Bougies OHLC du broker (UTC), CSV time,open,high,low,close,volume,spread. Max {MAX_BARS} bougies ; "
          "la dernière est en cours.",
          {"symbol": {"type": "string"}, "timeframe": {"type": "string", "enum": TIMEFRAMES},
           "count": {"type": "integer", "description": f"10 à {MAX_BARS}"}}, ["symbol", "timeframe"]),
    _tool("analyze_structure",
          "Outils des cours appliqués aux bougies closes : biais HH/HL, derniers pivots, BOS/CHoCH, FVG non "
          "mitigés, order blocks, position premium/discount dans le dernier range. Indicatif : à toi de juger.",
          {"symbol": {"type": "string"}, "timeframe": {"type": "string", "enum": TIMEFRAMES}},
          ["symbol", "timeframe"]),
    _tool("get_quotes",
          "Prix et spécifications : bid, ask, spread, digits, volumes min/max, distance minimale des stops.",
          {"symbols": {"type": "array", "items": {"type": "string"}}}, ["symbols"]),
    _tool("get_account",
          "Compte : equity, marge, TES positions et ordres en attente (tickets), P&L du jour, et si une nouvelle "
          "entrée est bloquée par un garde-fou (avec la raison).", {}, []),
    _tool("economic_calendar", "Annonces économiques à venir (heure UTC, impact, devise).",
          {"hours_ahead": {"type": "integer", "description": "1 à 168, défaut 24"}}, []),
    _tool("get_journal",
          "Tes trades passés : thèse d'origine et résultat réel (R, P&L, sortie), plus tes statistiques.",
          {"limit": {"type": "integer", "description": "défaut 20"}}, []),
    _tool("place_order",
          "Passe un VRAI ordre sur le compte démo. Taille calculée depuis risk_pct et la distance au stop. "
          "market = immédiat ; limit/stop = en attente à entry_price, annulé après expiry_hours.",
          {"symbol": {"type": "string"},
           "side": {"type": "string", "enum": ["buy", "sell"]},
           "order_type": {"type": "string", "enum": ["market", "limit", "stop"]},
           "entry_price": {"type": "number", "description": "Obligatoire pour limit/stop, omettre pour market."},
           "stop_loss": {"type": "number"},
           "take_profit": {"type": "number"},
           "risk_pct": {"type": "number", "description": "% de l'equity perdu si le stop est touché (ex. 0.5)."},
           "expiry_hours": {"type": "number", "description": "Durée de vie d'un ordre en attente (défaut 24)."},
           "thesis": {"type": "string", "description": "Pourquoi ce trade, chiffres à l'appui."},
           "invalidation": {"type": "string", "description": "Ce qui prouverait que tu as tort."}},
          ["symbol", "side", "order_type", "stop_loss", "risk_pct", "thesis", "invalidation"]),
    _tool("modify_position", "Déplace le stop et/ou l'objectif d'une de TES positions.",
          {"ticket": {"type": "integer"}, "stop_loss": {"type": "number"}, "take_profit": {"type": "number"},
           "reason": {"type": "string"}}, ["ticket", "reason"]),
    _tool("close_position", "Ferme immédiatement une de TES positions au marché.",
          {"ticket": {"type": "integer"}, "reason": {"type": "string"}}, ["ticket", "reason"]),
    _tool("cancel_order", "Annule un de TES ordres en attente.",
          {"ticket": {"type": "integer"}, "reason": {"type": "string"}}, ["ticket", "reason"]),
    _tool("update_playbook",
          "Réécrit ENTIÈREMENT ta stratégie (playbook) ; l'ancienne est archivée. À faire quand tes résultats "
          "mesurés le justifient, pas sur un seul trade.",
          {"content": {"type": "string"}, "reason": {"type": "string"}}, ["content", "reason"]),
    _tool("add_lesson", "Ajoute une leçon courte et vérifiable à ta mémoire (relue à chaque cycle).",
          {"lesson": {"type": "string"}}, ["lesson"]),
]
TOOL_NAMES = frozenset(t["name"] for t in TOOLS)


def _bars_csv(rows: list[dict]) -> str:
    out = ["time,open,high,low,close,volume,spread"]
    for r in rows:
        t = datetime.fromtimestamp(r["time"], tz=timezone.utc).strftime("%Y-%m-%d %H:%M")
        out.append(f"{t},{r['open']},{r['high']},{r['low']},{r['close']},{r['volume']},{r['spread']}")
    return "\n".join(out)


def structure_report(rows: list[dict], symbol: str, tf: str) -> dict:
    """Analyse « cours » sur les bougies CLOSES (la dernière, en cours, est exclue). Pur, testable."""
    closed = rows[:-1] if len(rows) > 1 else rows
    bars = [OmniBar(int(r["time"]) * 1000, r["open"], r["high"], r["low"], r["close"], r.get("volume", 0))
            for r in closed]
    if len(bars) < 20:
        return {"error": "pas assez de bougies"}

    def t(ms: int) -> str:
        return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d %H:%M")

    swings = find_swings(bars, lb=2)
    bias = market_bias(swings)
    d = {"long": 1, "short": -1}.get(bias, 0)
    price = rows[-1]["close"]
    highs = [s for s in swings if s.kind == "high"]
    lows = [s for s in swings if s.kind == "low"]
    out = {"symbol": symbol, "timeframe": tf, "price": price, "bias": bias,
           "last_swings": [{"kind": s.kind, "price": s.price, "time": t(s.ts)} for s in swings[-8:]]}
    if d:
        bos = detect_bos(bars, swings, d)
        choch = detect_choch(bars, swings, d)
        out["last_bos"] = {"time": t(bars[bos].ts), "close": bars[bos].close} if bos is not None else None
        out["choch_against_bias"] = {"time": t(bars[choch].ts), "close": bars[choch].close} if choch is not None else None
        out["order_blocks"] = [{"side": z.side, "proximal": z.proximal, "distal": z.distal, "time": t(z.created_ts),
                                "mitigations": z.mitigations, "has_fvg": z.has_fvg}
                               for z in find_order_blocks(bars, swings, d, symbol, tf, max_ob=3)]
    out["fresh_fvg"] = [{"side": z.side, "proximal": z.proximal, "distal": z.distal, "time": t(z.created_ts)}
                        for z in find_fvg(bars, 0, symbol, tf) if z.mitigations == 0][-6:]
    if highs and lows:
        hi, lo = highs[-1].price, lows[-1].price
        if hi > lo:
            pos = fib_position(price, lo, hi)
            out["dealing_range"] = {"high": hi, "low": lo, "position": round(pos, 3), "zone": pd_side(pos)}
    return out


class Toolbox:
    def __init__(self, s: Settings, bridge, mem: Memory, notify=None):
        self.s, self.bridge, self.mem = s, bridge, mem
        self.notify = notify or (lambda text: None)
        self.actions: list[dict] = []          # ce que l'agent a fait pendant ce cycle

    # ---------------------------------------------------------------- lecture
    def market_overview(self, symbols=None):
        return self._call("overview", symbols=symbols or list(self.s.universe))

    def get_bars(self, symbol, timeframe, count=100):
        count = max(10, min(int(count), MAX_BARS))
        r = self.bridge.call("bars", symbol=symbol, timeframe=timeframe, count=count)
        return _bars_csv(r["bars"]) if r.get("ok") else r

    def analyze_structure(self, symbol, timeframe):
        r = self.bridge.call("bars", symbol=symbol, timeframe=timeframe, count=300)
        return structure_report(r["bars"], symbol, timeframe) if r.get("ok") else r

    def get_quotes(self, symbols):
        return self._call("quotes", symbols=symbols)

    def get_account(self):
        r = self.bridge.call("account")
        if not r.get("ok"):
            return r
        eq = float(r["account"]["equity"])
        st = self.mem.state()
        start = float(st.get("day_start_equity", eq))
        r["day_pnl_pct"] = round((eq / start - 1) * 100, 3) if start else 0.0
        r["new_entry_blocked"] = entry_block(self.s, self.mem, eq, len(r["positions"]) + len(r["orders"]),
                                             _hour_key()) or None
        r["guards_active"] = self.s.guards
        return r

    def economic_calendar(self, hours_ahead=24):
        hours_ahead = max(1, min(int(hours_ahead), 168))
        now = datetime.now(tz=timezone.utc)
        events = load_calendar(self.s.common_files)
        rows = [{"time": e[0].strftime("%Y-%m-%d %H:%M"), "impact": e[1], "currency": e[2]}
                for e in events if now <= e[0] <= now + timedelta(hours=hours_ahead)]
        return {"events": rows, "source": "NEWS_CAL.csv" if events else "calendrier indisponible"}

    def get_journal(self, limit=20):
        limit = max(1, min(int(limit), 500))
        trades = sorted(self.mem.trades().values(), key=lambda x: x.get("placed_at", ""))
        closed = [x for x in trades if x.get("status") == "closed" and "r_multiple" in x]
        rs = [x["r_multiple"] for x in closed]
        stats = {"closed": len(closed), "wins": sum(1 for r in rs if r > 0),
                 "mean_r": round(sum(rs) / len(rs), 3) if rs else None,
                 "total_pnl_usd": round(sum(x.get("pnl_usd", 0) for x in closed), 2)}
        keep = ("ticket", "symbol", "side", "order_type", "entry_price", "stop_loss", "take_profit", "risk_pct",
                "placed_at", "status", "fill_price", "closed_at", "exit_price", "exit_reason", "pnl_usd",
                "r_multiple", "thesis", "invalidation")
        return {"stats": stats, "trades": [{k: x.get(k) for k in keep if k in x} for x in trades[-limit:]]}

    # ---------------------------------------------------------------- action
    def place_order(self, symbol, side, order_type, stop_loss, risk_pct, thesis, invalidation,
                    entry_price=None, take_profit=None, expiry_hours=24):
        if not str(thesis).strip() or not str(invalidation).strip():
            return {"ok": False, "error": "thesis et invalidation obligatoires"}
        try:
            stop_loss, risk_pct = float(stop_loss), float(risk_pct)
            entry_price = float(entry_price) if entry_price not in (None, "", 0) else None
            take_profit = float(take_profit) if take_profit not in (None, "", 0) else None
            expiry_hours = float(expiry_hours) if expiry_hours not in (None, "") else 24.0
        except (TypeError, ValueError):
            return {"ok": False, "error": "prix/risque doivent être des nombres"}
        acct = self.bridge.call("account")
        if not acct.get("ok"):
            return acct
        eq = float(acct["account"]["equity"])
        hk = _hour_key()
        block = entry_block(self.s, self.mem, eq, len(acct["positions"]) + len(acct["orders"]), hk)
        if block:
            return {"ok": False, "error": f"entrée refusée par un garde-fou : {block}"}
        if order_type != "market" and entry_price is None:
            return {"ok": False, "error": "entry_price obligatoire pour un ordre limit/stop"}
        r = self.bridge.call("order", symbol=symbol, side=side, order_type=order_type, entry_price=entry_price,
                             stop_loss=stop_loss, take_profit=take_profit, risk_pct=risk_pct,
                             comment=f"AIAG {side} {order_type}")
        self.mem.log("order", request={"symbol": symbol, "side": side, "order_type": order_type,
                                       "entry_price": entry_price, "stop_loss": stop_loss,
                                       "take_profit": take_profit, "risk_pct": risk_pct}, result=r)
        if r.get("ok") and r.get("order"):
            expiry = (time.time() + float(expiry_hours) * 3600) if order_type != "market" and expiry_hours else None
            self.mem.record_order(int(r["order"]), symbol=symbol, side=side, order_type=order_type,
                                  entry_price=r.get("entry"), stop_loss=stop_loss, take_profit=take_profit,
                                  risk_pct=risk_pct, risk_usd=r.get("risk_usd"), volume=r.get("volume_sent"),
                                  thesis=thesis, invalidation=invalidation, expiry_ts=expiry)
            count_new_order(self.mem, hk)
            self.actions.append({"action": "order", "symbol": symbol, "side": side, "type": order_type,
                                 "ticket": r["order"]})
            self.notify(f"🤖 Ordre {side.upper()} {order_type} {symbol} — SL {stop_loss} TP {take_profit} — "
                        f"risque {risk_pct}% ({r.get('risk_usd')} $)\nThèse : {thesis[:400]}")
        return r

    def modify_position(self, ticket, reason, stop_loss=None, take_profit=None):
        if stop_loss is None and take_profit is None:
            return {"ok": False, "error": "donne stop_loss et/ou take_profit"}
        r = self.bridge.call("modify", ticket=int(ticket), stop_loss=stop_loss, take_profit=take_profit)
        self.mem.log("modify", ticket=ticket, stop_loss=stop_loss, take_profit=take_profit, reason=reason, result=r)
        if r.get("ok"):
            self.actions.append({"action": "modify", "ticket": ticket})
        return r

    def close_position(self, ticket, reason):
        r = self.bridge.call("close", ticket=int(ticket))
        self.mem.log("close", ticket=ticket, reason=reason, result=r)
        if r.get("ok"):
            self.actions.append({"action": "close", "ticket": ticket})
            self.notify(f"🤖 Position {ticket} fermée par l'agent — {reason[:300]}")
        return r

    def cancel_order(self, ticket, reason):
        r = self.bridge.call("cancel", ticket=int(ticket))
        self.mem.log("cancel", ticket=ticket, reason=reason, result=r)
        if r.get("ok"):
            t = self.mem.trades()
            if str(ticket) in t:
                t[str(ticket)].update(status="cancelled", cancel_reason=reason)
                self.mem.save_trades(t)
            self.actions.append({"action": "cancel", "ticket": ticket})
        return r

    def update_playbook(self, content, reason):
        self.mem.set_playbook(content, reason)
        self.actions.append({"action": "playbook"})
        self.notify(f"🤖 L'agent a réécrit sa stratégie — {reason[:300]}")
        return {"ok": True, "chars": len(content)}

    def add_lesson(self, lesson):
        self.mem.add_lesson(lesson)
        return {"ok": True}

    # ---------------------------------------------------------------- dispatch
    def _call(self, cmd, **args):
        return self.bridge.call(cmd, **args)

    def run(self, name: str, args: dict) -> tuple[str, bool]:
        """Exécute un outil ; renvoie (texte pour le modèle, est_une_erreur). Seuls les outils déclarés
        sont appelables ; les arguments inconnus inventés par le modèle sont ignorés."""
        if name not in TOOL_NAMES:
            return f"outil inconnu : {name}. Outils disponibles : {', '.join(sorted(TOOL_NAMES))}", True
        fn = getattr(self, name)
        params = inspect.signature(fn).parameters
        args = {k: v for k, v in (args or {}).items() if k in params}
        try:
            out = fn(**args)
        except TypeError as e:
            return f"arguments invalides pour {name} : {e}", True
        except Exception as e:  # le pont ou MT5 peuvent échouer : l'agent doit le savoir, pas planter
            return f"{type(e).__name__}: {e}", True
        is_err = isinstance(out, dict) and out.get("ok") is False
        text = out if isinstance(out, str) else json.dumps(out, ensure_ascii=False, default=str)
        return text, is_err


def _hour_key() -> str:
    return utc_iso()[:13]
