"""Pont MT5 — tourne DANS le conteneur MT5/Wine (Python Windows 3.9 + module MetaTrader5).

Appel : `wine python.exe mt5_bridge.py <requête JSON encodée base64>` → dernière ligne de stdout =
`@@AIAG@@{json}`. Autonome (aucun import du paquet), compatible Python 3.9.

C'est ICI que sont appliquées les règles que l'agent ne peut pas contourner, quoi qu'il décide :
- ordres seulement si le compte connecté est le compte attendu ET un compte DÉMO (sauf allow_real
  posé délibérément par l'utilisateur côté hôte) ;
- l'agent ne touche qu'à SES positions/ordres (magic dédié) ;
- stop obligatoire, risque par trade plafonné (taille calculée ici à partir du risque et du stop).
"""
from __future__ import annotations

import base64
import json
import math
import sys
import time

try:
    import MetaTrader5 as mt5
except ImportError:          # tests hors-ligne : la logique pure reste importable
    mt5 = None

MARKER = "@@AIAG@@"
TERMINAL_PATH = r"C:\Program Files\MetaTrader 5\terminal64.exe"
TF = {"M1": 1, "M5": 5, "M15": 15, "M30": 30, "H1": 60, "H4": 240, "D1": 1440, "W1": 10080}
DEMO_MODE = 0                 # ACCOUNT_TRADE_MODE_DEMO


# ---------------------------------------------------------------- logique pure (testée hors-ligne)

def _step_decimals(step):
    txt = ("%.10f" % step).rstrip("0")
    return len(txt.split(".")[1]) if "." in txt else 0


def size_volume(risk_usd, cap_usd, loss_per_lot, vol_min, vol_max, vol_step):
    """Volume = risque / perte par lot, arrondi AU-DESSOUS au pas. Si cela tombe sous le lot minimum, le
    lot minimum n'est accepté que s'il reste sous le PLAFOND dur (cap_usd) ; sinon None (refus)."""
    vals = (risk_usd, cap_usd, loss_per_lot, vol_min, vol_max, vol_step)
    if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in vals):
        return None
    if risk_usd <= 0 or loss_per_lot <= 0 or vol_step <= 0:
        return None
    raw = min(risk_usd, cap_usd) / loss_per_lot
    n = math.floor(raw / vol_step + 1e-9)
    vol = round(n * vol_step, _step_decimals(vol_step))
    vol = min(vol, vol_max)
    if vol < vol_min:
        if vol_min * loss_per_lot > cap_usd + 1e-9:
            return None
        vol = vol_min
    return round(vol, _step_decimals(vol_step))


def min_distance_refusal(entry, sl, spread, stops_dist):
    """Un stop plus proche que 2× le spread (ou que la distance minimale du broker) serait touché par le
    simple écart achat/vente : la taille exploserait et la perte réelle dépasserait le risque prévu."""
    need = max(stops_dist, 2.0 * spread)
    if abs(entry - sl) < need:
        return "stop trop proche : %.6g < %.6g (2× spread ou distance minimale broker)" % (abs(entry - sl), need)
    return ""


def modify_refusal(side, new_sl, bid, ask, stops_dist, new_loss_usd, cap_usd, cur_loss_usd=None):
    """Règles d'un déplacement de stop : jamais retiré, toujours du bon côté du marché, et un stop ÉLARGI
    ne peut pas porter la perte possible au-delà du plafond (resserrer reste toujours permis)."""
    if new_sl is None or not math.isfinite(new_sl) or new_sl <= 0:
        return "impossible de retirer le stop (stop_loss doit être un prix > 0)"
    if side == "buy" and new_sl >= bid - stops_dist:
        return "le stop d'un achat doit rester sous le bid actuel"
    if side == "sell" and new_sl <= ask + stops_dist:
        return "le stop d'une vente doit rester au-dessus de l'ask actuel"
    widened = cur_loss_usd is None or new_loss_usd > cur_loss_usd + 1e-9
    if widened and new_loss_usd > cap_usd + 1e-9:
        return "nouveau stop refusé : la perte possible (%.2f $) dépasserait le plafond (%.2f $)" % (new_loss_usd, cap_usd)
    return ""


def is_duplicate(existing, symbol, side, sl, entry, point):
    """Même instrument, même sens, même stop (et même prix d'entrée pour un ordre en attente), à un
    demi-point près — comparaison APRÈS arrondi aux digits du broker."""
    tol = point / 2.0 if point > 0 else 1e-9
    for x in existing:
        if x.get("symbol") != symbol or x.get("side") != side:
            continue
        if abs(float(x.get("sl") or 0.0) - sl) > tol:
            continue
        if entry is not None and "price_open_pending" in x and abs(float(x["price_open_pending"]) - entry) > tol:
            continue
        return int(x["ticket"])
    return None


def check_levels(side, order_type, price_ref, entry, sl, tp):
    """Cohérence des niveaux. side 'buy'|'sell' ; order_type 'market'|'limit'|'stop'. Renvoie '' si OK."""
    if sl is None or not math.isfinite(sl) or sl <= 0:
        return "stop_loss obligatoire"
    if not math.isfinite(entry) or entry <= 0 or (tp and not math.isfinite(tp)) or (tp is not None and tp < 0):
        return "prix invalides"
    if order_type == "limit":
        if side == "buy" and entry >= price_ref:
            return "buy limit doit être SOUS le prix actuel (sinon utilise 'stop' ou 'market')"
        if side == "sell" and entry <= price_ref:
            return "sell limit doit être AU-DESSUS du prix actuel"
    if order_type == "stop":
        if side == "buy" and entry <= price_ref:
            return "buy stop doit être AU-DESSUS du prix actuel"
        if side == "sell" and entry >= price_ref:
            return "sell stop doit être SOUS le prix actuel"
    if side == "buy":
        if sl >= entry:
            return "stop_loss d'un achat doit être sous l'entrée"
        if tp and tp <= entry:
            return "take_profit d'un achat doit être au-dessus de l'entrée"
    else:
        if sl <= entry:
            return "stop_loss d'une vente doit être au-dessus de l'entrée"
        if tp and tp >= entry:
            return "take_profit d'une vente doit être sous l'entrée"
    return ""


def trading_refusal(acc, expected_login, allow_real):
    if acc is None:
        return "compte MT5 inaccessible"
    if int(acc["login"]) != int(expected_login):
        return "compte connecté %s ≠ compte attendu %s : refus" % (acc["login"], expected_login)
    if int(acc["trade_mode"]) != DEMO_MODE and not allow_real:
        return "compte RÉEL détecté et allow_real=false : refus (décision explicite de l'utilisateur requise)"
    return ""


def atr(rows, n=14):
    if len(rows) < 2:
        return 0.0
    trs = []
    for i in range(1, len(rows)):
        h, l, pc = rows[i]["high"], rows[i]["low"], rows[i - 1]["close"]
        trs.append(max(h, pc) - min(l, pc))
    trs = trs[-n:]
    return sum(trs) / len(trs)


# ---------------------------------------------------------------- accès MT5

def _init(req):
    if not mt5.initialize(path=req.get("terminal_path") or TERMINAL_PATH):
        raise RuntimeError("MT5 initialize: %s" % (mt5.last_error(),))


def _nt(x):
    return {k: (v.item() if hasattr(v, "item") else v) for k, v in x._asdict().items()}


def _account():
    a = mt5.account_info()
    if a is None:
        return None
    d = _nt(a)
    keep = ("login", "trade_mode", "server", "currency", "leverage", "balance", "equity", "margin",
            "margin_free", "margin_level", "profit", "name", "company")
    return {k: d.get(k) for k in keep}


def _symbol(sym):
    info = mt5.symbol_info(sym)
    if info is None:
        raise ValueError("symbole inconnu chez le broker : %s" % sym)
    if not info.visible:
        mt5.symbol_select(sym, True)
    return info


def _rates(sym, tf, count):
    if tf not in TF:
        raise ValueError("timeframe inconnu %s (choix : %s)" % (tf, ",".join(TF)))
    _symbol(sym)
    tfc = getattr(mt5, "TIMEFRAME_" + tf)
    r = mt5.copy_rates_from_pos(sym, tfc, 0, int(count))
    if r is None:
        raise RuntimeError("pas de bougies %s %s : %s" % (sym, tf, mt5.last_error()))
    return [{"time": int(x["time"]), "open": float(x["open"]), "high": float(x["high"]), "low": float(x["low"]),
             "close": float(x["close"]), "volume": int(x["tick_volume"]), "spread": int(x["spread"])} for x in r]


def _pos(p):
    d = _nt(p)
    return {"ticket": d["ticket"], "symbol": d["symbol"], "side": "buy" if d["type"] == 0 else "sell",
            "volume": d["volume"], "open_price": d["price_open"], "sl": d["sl"], "tp": d["tp"],
            "price": d["price_current"], "profit": d["profit"], "swap": d["swap"], "open_time": d["time"],
            "magic": d["magic"], "comment": d["comment"]}


_ORDER_TYPES = {2: ("buy", "limit"), 3: ("sell", "limit"), 4: ("buy", "stop"), 5: ("sell", "stop")}


def _ord(o):
    d = _nt(o)
    side, kind = _ORDER_TYPES.get(d["type"], ("?", "?"))
    return {"ticket": d["ticket"], "symbol": d["symbol"], "side": side, "type": kind,
            "volume": d["volume_current"], "price": d["price_open"], "sl": d["sl"], "tp": d["tp"],
            "setup_time": d["time_setup"], "magic": d["magic"], "comment": d["comment"]}


def _send(request, symbol_info=None):
    """order_send avec repli sur les modes de remplissage refusés (retcode 10030)."""
    fills = [request.get("type_filling")] if "type_filling" in request else []
    if symbol_info is not None:
        fm = int(symbol_info.filling_mode)
        for flag, mode in ((1, mt5.ORDER_FILLING_FOK), (2, mt5.ORDER_FILLING_IOC)):
            if fm & flag and mode not in fills:
                fills.append(mode)
        if mt5.ORDER_FILLING_RETURN not in fills:
            fills.append(mt5.ORDER_FILLING_RETURN)
    last = None
    for f in fills or [None]:
        if f is not None:
            request["type_filling"] = f
        res = mt5.order_send(request)
        if res is None:
            return {"ok": False, "error": "order_send a renvoyé None : %s" % (mt5.last_error(),)}
        last = _nt(res)
        if last["retcode"] != 10030:
            break
    ok = last["retcode"] in (10008, 10009, 10010)          # 10010 = exécuté partiellement : position réelle
    return {"ok": ok, "partial": last["retcode"] == 10010, "retcode": last["retcode"], "comment": last.get("comment"), "order": last.get("order"),
            "deal": last.get("deal"), "volume": last.get("volume"), "price": last.get("price")}


def cmd_account(req):
    magic = int(req["magic"])
    pos = [_pos(p) for p in (mt5.positions_get() or [])]
    ords = [_ord(o) for o in (mt5.orders_get() or [])]
    return {"account": _account(),
            "positions": [p for p in pos if p["magic"] == magic],
            "orders": [o for o in ords if o["magic"] == magic],
            "foreign_positions": len([p for p in pos if p["magic"] != magic]),
            "server_time": int(time.time())}


def cmd_bars(req):
    return {"symbol": req["symbol"], "timeframe": req["timeframe"],
            "bars": _rates(req["symbol"], req["timeframe"], min(int(req.get("count", 200)), 5000))}


def cmd_quotes(req):
    out = {}
    for sym in req["symbols"]:
        try:
            info = _symbol(sym)
            t = mt5.symbol_info_tick(sym)
            out[sym] = {"bid": t.bid, "ask": t.ask, "spread_points": info.spread, "digits": info.digits,
                        "point": info.point, "tick_size": info.trade_tick_size, "tick_value": info.trade_tick_value,
                        "contract_size": info.trade_contract_size, "volume_min": info.volume_min,
                        "volume_max": info.volume_max, "volume_step": info.volume_step,
                        "stops_level_points": info.trade_stops_level, "trade_mode": info.trade_mode,
                        "tick_time": int(t.time)}
        except Exception as e:  # un symbole absent ne casse pas les autres
            out[sym] = {"error": str(e)}
    return {"quotes": out}


def cmd_overview(req):
    out = {}
    for sym in req["symbols"]:
        try:
            h1 = _rates(sym, "H1", 130)
            d1 = _rates(sym, "D1", 30)
            info = _symbol(sym)
            t = mt5.symbol_info_tick(sym)
            last = h1[-1]["close"]

            def chg(rows, n):
                return round((last / rows[-1 - n]["close"] - 1) * 100, 3) if len(rows) > n else None
            out[sym] = {"bid": t.bid, "ask": t.ask, "spread_points": info.spread, "digits": info.digits,
                        "chg_1h_pct": chg(h1, 1), "chg_24h_pct": chg(h1, 24), "chg_5d_pct": chg(d1, 5),
                        "atr_h1": round(atr(h1), info.digits), "atr_d1": round(atr(d1), info.digits),
                        "high_24h": max(r["high"] for r in h1[-24:]), "low_24h": min(r["low"] for r in h1[-24:])}
        except Exception as e:
            out[sym] = {"error": str(e)}
    return {"overview": out}


def cmd_history(req):
    """Deals des positions de l'agent : celles du magic sur la fenêtre, PLUS tous les deals des positions
    qu'il croit ouvertes (quel que soit le magic : une fermeture manuelle depuis le mobile a le magic 0)."""
    magic = int(req["magic"])
    since = int(req.get("since", time.time() - 7 * 86400))
    deals = list(mt5.history_deals_get(since, int(time.time()) + 86400) or [])
    pids = {int(_nt(d)["position_id"]) for d in deals if int(d.magic) == magic}
    pids |= {int(x) for x in req.get("position_ids", [])}
    for pid in req.get("position_ids", []):
        deals += list(mt5.history_deals_get(position=int(pid)) or [])
    rows, seen = [], set()
    for d in deals:
        x = _nt(d)
        if int(x["position_id"]) not in pids or x["ticket"] in seen:
            continue
        seen.add(x["ticket"])
        rows.append({"ticket": x["ticket"], "order": x["order"], "position_id": x["position_id"], "time": x["time"],
                     "symbol": x["symbol"], "type": x["type"], "entry": x["entry"], "volume": x["volume"],
                     "price": x["price"], "profit": x["profit"], "commission": x["commission"], "swap": x["swap"],
                     "fee": x.get("fee", 0.0), "reason": x["reason"], "comment": x["comment"]})
    return {"deals": rows}


def _guard_trading(req):
    refusal = trading_refusal(_account(), req["expected_login"], bool(req.get("allow_real")))
    if refusal:
        raise PermissionError(refusal)


def cmd_order(req):
    _guard_trading(req)
    sym, side, kind = req["symbol"], req["side"], req["order_type"]
    if side not in ("buy", "sell") or kind not in ("market", "limit", "stop"):
        raise ValueError("side ∈ {buy,sell}, order_type ∈ {market,limit,stop}")
    risk_pct = float(req["risk_pct"])
    max_risk = float(req["max_risk_pct"])
    if not 0 < risk_pct <= max_risk:
        raise ValueError("risk_pct doit être dans ]0 ; %s] %%" % max_risk)
    info = _symbol(sym)
    tick = mt5.symbol_info_tick(sym)
    digits = info.digits
    ref = tick.ask if side == "buy" else tick.bid
    # prix arrondis AVANT tout contrôle et calcul de taille : on mesure ce qui sera réellement envoyé
    entry = round(ref if kind == "market" else float(req["entry_price"]), digits)
    sl = round(float(req["stop_loss"]), digits)
    tp = round(float(req.get("take_profit") or 0.0), digits)
    err = check_levels(side, kind, ref, entry, sl, tp)
    if err:
        raise ValueError(err)
    stops_dist = info.trade_stops_level * info.point
    err = min_distance_refusal(entry, sl, tick.ask - tick.bid, stops_dist)
    if err:
        raise ValueError(err)
    if tp and abs(tp - entry) < stops_dist:
        raise ValueError("take_profit trop proche (distance minimale broker = %s)" % stops_dist)
    magic = int(req["magic"])
    mine = [_pos(p) for p in (mt5.positions_get(symbol=sym) or []) if int(p.magic) == magic]
    mine += [dict(_ord(o), price_open_pending=float(o.price_open)) for o in (mt5.orders_get(symbol=sym) or [])
             if int(o.magic) == magic]
    dup = is_duplicate(mine, sym, side, sl, None if kind == "market" else entry, info.point)
    if dup is not None:
        raise ValueError("doublon : l'ordre/la position %s identique existe déjà" % dup)
    otype = mt5.ORDER_TYPE_BUY if side == "buy" else mt5.ORDER_TYPE_SELL
    loss = mt5.order_calc_profit(otype, sym, 1.0, entry, sl)
    if loss is None:
        raise RuntimeError("order_calc_profit impossible : %s" % (mt5.last_error(),))
    equity = _account()["equity"]
    risk_usd = equity * risk_pct / 100.0
    cap_usd = equity * max_risk / 100.0
    vol = size_volume(risk_usd, cap_usd, abs(loss), info.volume_min, info.volume_max, info.volume_step)
    if vol is None:
        raise ValueError("stop trop large pour ce risque : même le lot minimum dépasserait le plafond de %s %%" % max_risk)
    margin = mt5.order_calc_margin(otype, sym, vol, entry)
    acc = _account()
    if margin is not None and acc and margin > 0.5 * float(acc["margin_free"]):
        raise ValueError("marge requise (%.2f) > 50 %% de la marge libre : refus" % margin)
    request = {"symbol": sym, "volume": vol, "sl": sl, "tp": tp if tp else 0.0,
               "magic": int(req["magic"]), "comment": str(req.get("comment", "AIAG"))[:31],
               "type_time": mt5.ORDER_TIME_GTC, "deviation": 20}
    if kind == "market":
        request.update(action=mt5.TRADE_ACTION_DEAL, type=otype, price=ref)
    else:
        types = {("buy", "limit"): mt5.ORDER_TYPE_BUY_LIMIT, ("sell", "limit"): mt5.ORDER_TYPE_SELL_LIMIT,
                 ("buy", "stop"): mt5.ORDER_TYPE_BUY_STOP, ("sell", "stop"): mt5.ORDER_TYPE_SELL_STOP}
        request.update(action=mt5.TRADE_ACTION_PENDING, type=types[(side, kind)], price=entry,
                       type_filling=mt5.ORDER_FILLING_RETURN)
        hours = float(req.get("expiry_hours") or 24.0)
        if int(info.expiration_mode) & 4:              # SYMBOL_EXPIRATION_SPECIFIED : expiration côté broker
            request.update(type_time=mt5.ORDER_TIME_SPECIFIED, expiration=int(tick.time + hours * 3600))
    res = _send(request, info if kind == "market" else None)
    filled = res.get("volume") if res.get("partial") and res.get("volume") else vol
    res.update(volume_sent=vol, volume_filled=filled, risk_usd=round(abs(loss) * filled, 2), entry=entry,
               equity=equity, broker_expiry=request.get("expiration"))
    return res


def _own_position(ticket, magic):
    ps = mt5.positions_get(ticket=int(ticket)) or []
    if not ps:
        raise ValueError("position %s introuvable" % ticket)
    p = ps[0]
    if int(p.magic) != int(magic):
        raise PermissionError("position %s n'appartient pas à l'agent" % ticket)
    return p


def cmd_modify(req):
    _guard_trading(req)
    p = _own_position(req["ticket"], req["magic"])
    info = _symbol(p.symbol)
    digits = info.digits
    sl = req.get("stop_loss")
    tp = req.get("take_profit")
    new_sl = round(float(sl), digits) if sl is not None else float(p.sl)
    if sl is not None:                                   # modification du TP seul : aucune règle de stop à vérifier
        tick = mt5.symbol_info_tick(p.symbol)
        side = "buy" if int(p.type) == 0 else "sell"
        otype = mt5.ORDER_TYPE_BUY if side == "buy" else mt5.ORDER_TYPE_SELL

        def loss_at(level):
            if not level or not math.isfinite(level):
                return None
            v = mt5.order_calc_profit(otype, p.symbol, float(p.volume), float(p.price_open), level)
            if v is None:
                raise RuntimeError("order_calc_profit impossible : %s" % (mt5.last_error(),))
            return -v if v < 0 else 0.0
        new_loss = loss_at(new_sl) or 0.0
        cur_loss = loss_at(float(p.sl)) if float(p.sl) > 0 else None
        cap = float(_account()["equity"]) * float(req["max_risk_pct"]) / 100.0
        err = modify_refusal(side, new_sl, tick.bid, tick.ask, info.trade_stops_level * info.point, new_loss, cap,
                             cur_loss)
        if err:
            raise ValueError(err)
    new_tp = float(p.tp)
    if tp is not None:
        new_tp = round(float(tp), digits)
        if not math.isfinite(new_tp) or new_tp < 0:
            raise ValueError("take_profit invalide")
    return _send({"action": mt5.TRADE_ACTION_SLTP, "position": int(p.ticket), "symbol": p.symbol,
                  "sl": new_sl, "tp": new_tp})


def cmd_close(req):
    """Ferme la position en entier ; une exécution partielle est complétée (3 essais), sinon ok=False avec
    le volume restant — jamais « fermée » alors que du volume reste exposé."""
    _guard_trading(req)
    p = _own_position(req["ticket"], req["magic"])
    info = _symbol(p.symbol)
    res = {"ok": False, "error": "fermeture non tentée"}
    for _ in range(3):
        tick = mt5.symbol_info_tick(p.symbol)
        buy = int(p.type) == 0
        res = _send({"action": mt5.TRADE_ACTION_DEAL, "position": int(p.ticket), "symbol": p.symbol,
                     "volume": float(p.volume), "type": mt5.ORDER_TYPE_SELL if buy else mt5.ORDER_TYPE_BUY,
                     "price": tick.bid if buy else tick.ask, "deviation": 20, "magic": int(req["magic"]),
                     "comment": "AIAG close", "type_time": mt5.ORDER_TIME_GTC}, info)
        if not res.get("ok"):
            return res
        left = mt5.positions_get(ticket=int(p.ticket)) or []
        if not left:
            res["partial"] = False
            return res
        p = left[0]
    res.update(ok=False, remaining_volume=float(p.volume), error="fermeture partielle : volume restant ouvert")
    return res


def cmd_cancel(req):
    _guard_trading(req)
    os_ = mt5.orders_get(ticket=int(req["ticket"])) or []
    if not os_:
        raise ValueError("ordre %s introuvable" % req["ticket"])
    if int(os_[0].magic) != int(req["magic"]):
        raise PermissionError("ordre %s n'appartient pas à l'agent" % req["ticket"])
    return _send({"action": mt5.TRADE_ACTION_REMOVE, "order": int(req["ticket"])})


COMMANDS = {"account": cmd_account, "bars": cmd_bars, "quotes": cmd_quotes, "overview": cmd_overview,
            "history": cmd_history, "order": cmd_order, "modify": cmd_modify, "close": cmd_close,
            "cancel": cmd_cancel}


def main(argv):
    try:
        req = json.loads(base64.b64decode(argv[1]).decode("utf-8"))
        fn = COMMANDS[req["cmd"]]
        _init(req)
        try:
            out = {"ok": True}
            out.update(fn(req))
        finally:
            mt5.shutdown()
    except Exception as e:
        out = {"ok": False, "error": "%s: %s" % (type(e).__name__, e)}
    sys.stdout.write(MARKER + json.dumps(out, default=str) + "\n")
    sys.stdout.flush()


if __name__ == "__main__":
    main(sys.argv)
