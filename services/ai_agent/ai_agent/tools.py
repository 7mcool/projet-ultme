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
from orderflow.strategy.zones import find_fvg, find_order_blocks, refresh_zone_status  # noqa: E402

TIMEFRAMES = ["M5", "M15", "M30", "H1", "H4", "D1", "W1"]
MAX_BARS = 300
MAX_BARS_CHARS = 9000              # un petit modèle local a un contexte court : on garde les bougies RÉCENTES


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


def _bars_csv(rows: list[dict], max_chars: int = MAX_BARS_CHARS) -> str:
    """CSV des bougies ; si trop long, on retire les PLUS ANCIENNES (jamais les récentes)."""
    header = "time,open,high,low,close,volume,spread"
    lines = []
    for r in rows:
        t = datetime.fromtimestamp(r["time"], tz=timezone.utc).strftime("%Y-%m-%d %H:%M")
        lines.append(f"{t},{r['open']},{r['high']},{r['low']},{r['close']},{r['volume']},{r['spread']}")
    kept, size = [], len(header)
    for ln in reversed(lines):
        if size + len(ln) + 1 > max_chars:
            break
        kept.append(ln)
        size += len(ln) + 1
    kept.reverse()
    note = [f"# {len(lines) - len(kept)} bougies plus anciennes omises faute de place"] if len(kept) < len(lines) else []
    return "\n".join(note + [header] + kept)


def _symbols(symbols) -> list[str] | None:
    """Un petit modèle passe parfois « EURUSDm,XAUUSDm » en texte au lieu d'une liste."""
    if isinstance(symbols, str):
        return [x.strip() for x in symbols.split(",") if x.strip()] or None
    if isinstance(symbols, list):
        return [str(x).strip() for x in symbols if str(x).strip()] or None
    return None


def _num(v):
    """Nombre venant du modèle ; 0, '' et None = absent."""
    if v in (None, "", 0, "0"):
        return None
    return float(v)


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
        obs = []
        for z in find_order_blocks(bars, swings, d, symbol, tf, max_ob=3):
            after = [b for b in bars if b.ts > (z.formed_ts or z.created_ts)]
            refresh_zone_status(z, after)
            broken = any((b.close < z.distal) if z.side == "demand" else (b.close > z.distal) for b in after)
            obs.append({"side": z.side, "proximal": z.proximal, "distal": z.distal, "time": t(z.created_ts),
                        "mitigations": z.mitigations, "status": "invalidated" if broken else z.status,
                        "has_fvg": z.has_fvg})
        out["order_blocks"] = obs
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
        self.order_uncertain = False           # un ordre à l'issue inconnue bloque les suivants ce cycle

    # ---------------------------------------------------------------- lecture
    def market_overview(self, symbols=None):
        return self._call("overview", symbols=_symbols(symbols) or list(self.s.universe))

    def get_bars(self, symbol, timeframe, count=100):
        count = max(10, min(int(count or 100), MAX_BARS))
        r = self.bridge.call("bars", symbol=symbol, timeframe=timeframe, count=count)
        return _bars_csv(r["bars"]) if r.get("ok") else r

    def analyze_structure(self, symbol, timeframe):
        r = self.bridge.call("bars", symbol=symbol, timeframe=timeframe, count=300)
        return structure_report(r["bars"], symbol, timeframe) if r.get("ok") else r

    def get_quotes(self, symbols):
        syms = _symbols(symbols)
        if not syms:
            return {"ok": False, "error": "donne une liste de symboles, ex. [\"EURUSDm\"]"}
        return self._call("quotes", symbols=syms)

    def get_account(self):
        r = self.bridge.call("account")
        if not r.get("ok"):
            return r
        eq = float(r["account"]["equity"])
        st = self.mem.state()
        start = float(st.get("day_start_equity", eq))
        r["day_pnl_pct"] = round((eq / start - 1) * 100, 3) if start else 0.0
        r["new_entry_blocked"] = entry_block(self.s, self.mem, r, _hour_key()) or None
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
        rows = []
        for x in trades[-limit:]:
            row = {k: x.get(k) for k in keep if k in x}
            for k in ("thesis", "invalidation"):
                if isinstance(row.get(k), str) and len(row[k]) > 300:
                    row[k] = row[k][:300] + "…"
            rows.append(row)
        return {"stats": stats, "trades": rows}

    # ---------------------------------------------------------------- action
    def place_order(self, symbol, side, order_type, stop_loss, risk_pct, thesis, invalidation,
                    entry_price=None, take_profit=None, expiry_hours=24):
        symbol, side, order_type = str(symbol).strip(), str(side).strip().lower(), str(order_type).strip().lower()
        thesis, invalidation = str(thesis or "").strip(), str(invalidation or "").strip()
        if not thesis or not invalidation:
            return {"ok": False, "error": "thesis et invalidation obligatoires"}
        if self.order_uncertain:
            return {"ok": False, "error": "un ordre précédent a une issue inconnue : plus d'ordre ce cycle "
                                          "(vérifie get_account au prochain cycle)"}
        try:
            stop_loss, risk_pct = float(stop_loss), float(risk_pct)
            entry_price, take_profit = _num(entry_price), _num(take_profit)
            expiry_hours = min(max(float(expiry_hours or 24), 1.0), 168.0)
        except (TypeError, ValueError):
            return {"ok": False, "error": "prix/risque doivent être des nombres"}
        if order_type != "market" and entry_price is None:
            return {"ok": False, "error": "entry_price obligatoire pour un ordre limit/stop"}
        sync_results(self.bridge, self.mem)                     # série de pertes à jour avant le garde-fou
        acct = self.bridge.call("account")
        if not acct.get("ok"):
            return acct
        hk = _hour_key()
        block = entry_block(self.s, self.mem, acct, hk)
        if block:
            return {"ok": False, "error": f"entrée refusée par un garde-fou : {block}"}
        for o in acct["orders"]:                                # doublon exact d'un ordre en attente
            if o["symbol"] == symbol and o["side"] == side and abs(float(o["sl"]) - stop_loss) < 1e-9 \
                    and (entry_price is None or abs(float(o["price"]) - entry_price) < 1e-9):
                return {"ok": False, "error": f"doublon : l'ordre {o['ticket']} identique existe déjà"}
        for p in acct["positions"]:
            if p["symbol"] == symbol and p["side"] == side and abs(float(p["sl"]) - stop_loss) < 1e-9:
                return {"ok": False, "error": f"doublon : la position {p['ticket']} identique existe déjà"}
        request = {"symbol": symbol, "side": side, "order_type": order_type, "entry_price": entry_price,
                   "stop_loss": stop_loss, "take_profit": take_profit, "risk_pct": risk_pct,
                   "expiry_hours": expiry_hours}
        try:
            r = self.bridge.call("order", comment=f"AIAG {side} {order_type}", **request)
        except Exception as e:                                  # issue INCONNUE : l'ordre a pu partir
            r = self._reconcile_unknown(acct, request, thesis, invalidation, hk, e)
            self.mem.log("order", request=request, result=r)
            return r
        self.mem.log("order", request=request, result=r)
        if r.get("ok") and r.get("order"):
            try:
                self._book(int(r["order"]), request, r, thesis, invalidation, hk)
            except Exception as e:                              # la comptabilité ne doit jamais masquer un ordre passé
                self.mem.log("bookkeeping_error", ticket=r.get("order"), error=str(e))
        return r

    def _book(self, ticket, request, r, thesis, invalidation, hk):
        expiry = time.time() + request["expiry_hours"] * 3600 if request["order_type"] != "market" else None
        self.mem.record_order(ticket, symbol=request["symbol"], side=request["side"],
                              order_type=request["order_type"], entry_price=r.get("entry"),
                              stop_loss=request["stop_loss"], take_profit=request["take_profit"],
                              risk_pct=request["risk_pct"], risk_usd=r.get("risk_usd"),
                              volume=r.get("volume_filled") or r.get("volume_sent"),
                              thesis=thesis, invalidation=invalidation, expiry_ts=expiry)
        count_new_order(self.mem, hk)
        self.actions.append({"action": "order", "symbol": request["symbol"], "side": request["side"],
                             "type": request["order_type"], "ticket": ticket})
        self.notify(f"🤖 Ordre {request['side'].upper()} {request['order_type']} {request['symbol']} — "
                    f"SL {request['stop_loss']} TP {request['take_profit']} — risque {request['risk_pct']}% "
                    f"({r.get('risk_usd')} $)\nThèse : {thesis[:400]}")

    def _reconcile_unknown(self, before, request, thesis, invalidation, hk, err):
        """Le pont n'a pas répondu : on regarde si un nouvel ordre/position de l'agent est apparu."""
        self.order_uncertain = True
        known = {int(x["ticket"]) for x in before["orders"] + before["positions"]}
        try:
            after = self.bridge.call("account")
        except Exception:
            after = {}
        for x in after.get("orders", []) + after.get("positions", []):
            if int(x["ticket"]) not in known and x["symbol"] == request["symbol"] and x["side"] == request["side"]:
                r = {"ok": True, "order": int(x["ticket"]), "entry": x.get("price") or x.get("open_price"),
                     "warning": f"réponse du pont perdue ({err}) mais l'ordre est bien passé"}
                self._book(int(x["ticket"]), request, r, thesis, invalidation, hk)
                return r
        return {"ok": False, "error": f"résultat INCONNU ({err}) : aucun nouvel ordre visible pour l'instant ; "
                                      "ne renvoie pas d'ordre ce cycle"}

    def modify_position(self, ticket, reason, stop_loss=None, take_profit=None):
        reason = str(reason or "")
        try:
            stop_loss, take_profit = _num(stop_loss), _num(take_profit)   # 0 = « inchangé », jamais « retiré »
        except (TypeError, ValueError):
            return {"ok": False, "error": "stop_loss/take_profit doivent être des nombres"}
        if stop_loss is None and take_profit is None:
            return {"ok": False, "error": "donne stop_loss et/ou take_profit"}
        r = self.bridge.call("modify", ticket=int(ticket), stop_loss=stop_loss, take_profit=take_profit)
        self.mem.log("modify", ticket=ticket, stop_loss=stop_loss, take_profit=take_profit, reason=reason, result=r)
        if r.get("ok"):
            self.actions.append({"action": "modify", "ticket": ticket})
        return r

    def close_position(self, ticket, reason):
        reason = str(reason or "")
        r = self.bridge.call("close", ticket=int(ticket))
        self.mem.log("close", ticket=ticket, reason=reason, result=r)
        if r.get("ok"):
            self.actions.append({"action": "close", "ticket": ticket})
            self.notify(f"🤖 Position {ticket} fermée par l'agent — {reason[:300]}")
        return r

    def cancel_order(self, ticket, reason):
        reason = str(reason or "")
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
        content, reason = str(content or "").strip(), str(reason or "")
        if len(content) < 50:
            return {"ok": False, "error": "playbook trop court : réécris-le en entier"}
        self.mem.set_playbook(content, reason)
        self.actions.append({"action": "playbook"})
        self.notify(f"🤖 L'agent a réécrit sa stratégie — {reason[:300]}")
        return {"ok": True, "chars": len(content)}

    def add_lesson(self, lesson):
        self.mem.add_lesson(str(lesson or "")[:800])
        return {"ok": True}

    # ---------------------------------------------------------------- dispatch
    def _call(self, cmd, **args):
        return self.bridge.call(cmd, **args)

    def run(self, name: str, args: dict) -> tuple[str, bool]:
        """Exécute un outil ; renvoie (texte pour le modèle, est_une_erreur). Seuls les outils déclarés
        sont appelables ; les arguments inconnus inventés par le modèle sont ignorés."""
        if not isinstance(name, str) or name not in TOOL_NAMES:
            return f"outil inconnu : {name}. Outils disponibles : {', '.join(sorted(TOOL_NAMES))}", True
        if not isinstance(args, dict):
            args = {}
        fn = getattr(self, name)
        params = inspect.signature(fn).parameters
        args = {k: v for k, v in args.items() if k in params}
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


def sync_results(bridge, mem: Memory) -> list[dict]:
    """Rapatrie les deals MT5 (y compris les fermetures manuelles des positions de l'agent)."""
    st = mem.state()
    since = int(st.get("history_since", time.time() - 7 * 86400))
    hist = bridge.call("history", since=since, position_ids=mem.open_position_ids())
    return mem.apply_deals(hist.get("deals", [])) if hist.get("ok") else []
