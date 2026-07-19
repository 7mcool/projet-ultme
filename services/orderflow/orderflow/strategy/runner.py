"""Boucle du cerveau stratégie (service omni-strategy).

Deux cadences :
- refresh (≈ clôture H4/D1) : relit les bougies MT5 exportées, recartographie biais+zones, réécrit les feeds.
- fast (≈ 5 s) : pour le crypto, relit l'état order-flow (crypto_of_state) et ré-arme/désarme les zones.

Ne touche jamais le broker : il PUBLIE des feeds ; c'est l'EA qui exécute sur la démo. Persiste POI/setups
pour la mesure shadow (omni_poi/omni_setups). Notifie Telegram (secondaire) sur nouveau setup armé.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import logging
import time
from dataclasses import asdict

import os

from ..config import settings
from ..storage import Storage
from . import bars as bars_mod
from . import dxy_synth as dxy_synth_mod
from . import feeds as feeds_mod
from . import lifecycle as lifecycle_mod
from . import notify as notify_mod
from . import ai as ai_mod
from . import news as news_mod
from . import pivots as pivots_mod
from . import synergy as synergy_mod
from .instruments import INSTRUMENTS, get, is_open, of_key_for
from .types import Setup
from .zone_registry import _tp_scenarios, map_symbol

log = logging.getLogger("orderflow.strategy")

_pivots_cache: dict[str, dict] = {}   # derniers pivots par symbole (pour enrichir le message trade exécuté)
_price_cache: dict[str, float] = {}   # dernier prix par symbole (pour évaluer TP/SL/expiration à la clôture)
_news_held: set[str] = set()          # symboles dont un trade est actuellement RETENU par le kill-switch news
_setup_cache: dict[str, dict] = {}    # symbole → {zone_id: Setup} : STABILISE le POI (ordres non re-posés à chaque clignotement)
_placed_notified: set[str] = set()    # zone_ids déjà notifiés « ORDRE PLACÉ » (PERSISTÉ → pas de doublon au redémarrage)
_lot_warned: set[str] = set()         # zone_ids déjà notifiés « ordre non dimensionné » (LOT_OR_MARGIN, 1×/setup)


def _load_placed(path: str) -> set[str]:
    try:
        with open(path, "r", encoding="utf-8") as f:
            d = json.load(f)
            return set(d) if isinstance(d, list) else set()
    except (OSError, ValueError):
        return set()


def _save_placed(path: str, placed: set[str]) -> None:
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(sorted(placed), f)
        os.replace(tmp, path)
    except OSError:
        pass


def _load_cache(path: str) -> dict:
    """Recharge _setup_cache (symbole → {zone_id: Setup}) : l'anti-churn DOIT survivre au redémarrage, sinon un
    flicker de confirmation au 1er tour post-restart fait annuler des ordres LIVE (finding revue #1)."""
    from dataclasses import fields
    valid = {f.name for f in fields(Setup)}
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return {}
    out: dict[str, dict] = {}
    for sym, zd in (raw or {}).items():
        out[sym] = {}
        for zid, sd in (zd or {}).items():
            try:
                out[sym][zid] = Setup(**{k: v for k, v in sd.items() if k in valid})
            except (TypeError, ValueError):
                continue
    return out


def _save_cache(path: str, cache: dict) -> None:
    try:
        raw = {sym: {zid: asdict(s) for zid, s in zd.items()} for sym, zd in cache.items()}
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(raw, f, ensure_ascii=False)
        os.replace(tmp, path)
    except (OSError, TypeError):
        pass


def _load_int(path: str, default: int) -> int:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return int(json.load(f))
    except (OSError, ValueError, TypeError):
        return default


def _save_int(path: str, n: int) -> None:
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(int(n), f)
        os.replace(tmp, path)
    except OSError:
        pass

DAILY_LOSS_STOP = 2.0      # −2 %/jour (Alti)
DAILY_TARGET_HALT = 1.0    # +1 %/jour → halt (Alti). Miroir de l'EA StopWinDailyPct : complète la double-garde
                           # côté Python (la donnée zday_profit est déjà écrite par l'EA dans ACCT.txt).
LOSS_STREAK_MAX = 3        # 3 pertes consécutives (Alti)

_ai_tasks: set = set()     # réf. FORTES des tâches IA fire-and-forget (sinon GC possible avant fin — cf. asyncio)


def _read_kv(bridge_dir: str, name: str) -> dict:
    """Lit un feed pipe-délimité key=val (ACCT.txt). {} si absent."""
    try:
        with open(os.path.join(bridge_dir, name), "r", encoding="utf-8", errors="ignore") as f:
            txt = f.read()
    except OSError:
        return {}
    out = {}
    for part in txt.replace("\n", "|").split("|"):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def _read_zone_events(bridge_dir: str, from_line: int) -> tuple[int, list[dict]]:
    """Lit le journal dédié ZONE_EVENTS.csv (écrit par l'EA, bypass du CSV désactivé). Retourne
    (nouveau_curseur_lignes, events_nouveaux). Format : dt;symbol;reason;dir;entry;sl;tp;lot;setup_id."""
    try:
        with open(os.path.join(bridge_dir, "ZONE_EVENTS.csv"), "r", encoding="utf-8", errors="ignore") as f:
            txt = f.read()
    except OSError:
        return from_line, []
    lines = txt.splitlines()
    # NE PAS consommer une dernière ligne INCOMPLÈTE (l'EA a écrit les octets mais pas encore le '\n') : sinon
    # le curseur avance et la ligne, une fois complète, ne sera JAMAIS relue → event perdu. On la laisse pour le tour suivant.
    end = len(lines) - (1 if (txt and not txt.endswith(("\n", "\r"))) else 0)
    events = []
    for ln in lines[from_line:end]:
        p = ln.split(";")
        if len(p) >= 9:
            events.append({"dt": p[0], "symbol": p[1], "reason": p[2], "dir": p[3],
                           "entry": p[4], "sl": p[5], "tp": p[6], "lot": p[7], "setup_id": p[8]})
    return end, events


def _count_lines(bridge_dir: str, name: str) -> int:
    try:
        with open(os.path.join(bridge_dir, name), "r", encoding="utf-8", errors="ignore") as f:
            return len(f.read().splitlines())
    except OSError:
        return 0


def _block_reason(bridge_dir: str) -> str:
    """Double-garde côté Python (le feed porte block=<raison>, l'EA annule/skip les pending)."""
    # NEWS KILL-SWITCH (mesuré +13-15R) : AI_NEWS<=seuil = news HIGH ±90min → rester DEHORS (pas sizer).
    if settings.strategy_news_kill_below > 0:
        news = _read_kv(bridge_dir, "AI_NEWS.txt")
        # AI_NEWS est une valeur simple ("0.6"), _read_kv la met sous clé "" si pas de '=' ; on relit brut
        try:
            with open(os.path.join(bridge_dir, "AI_NEWS.txt"), "r", encoding="utf-8", errors="ignore") as f:
                nv = float(f.read().strip().split("|")[0] or 1.0)
            if nv <= settings.strategy_news_kill_below:
                return "BLOCK_NEWS"
        except (OSError, ValueError):
            pass
    acct = _read_kv(bridge_dir, "ACCT.txt")
    try:
        # OMNI_v2 : garde-fous sur les métriques ZONE-ONLY (zday_loss/zstreak, positifs) écrites par l'EA —
        # indépendants du legacy. Repli sur les métriques compte si l'EA n'a pas encore écrit les champs zone.
        zday = acct.get("zday_loss")
        zgain = acct.get("zday_profit")
        zstreak = acct.get("zstreak")
        if zday is not None and float(zday or 0) >= DAILY_LOSS_STOP:
            return "BLOCK_DAILY_LOSS"
        if zgain is not None and float(zgain or 0) >= DAILY_TARGET_HALT:
            return "BLOCK_DAILY_TARGET"          # +1 %/jour atteint → halt (miroir EA StopWinDailyPct)
        if zstreak is not None and int(float(zstreak or 0)) >= LOSS_STREAK_MAX:
            return "BLOCK_LOSS_STREAK"
    except ValueError:
        pass
    return ""


def _symbols() -> list[str]:
    if settings.strategy_symbols.strip():
        return [s.strip() for s in settings.strategy_symbols.replace(";", ",").split(",") if s.strip()]
    return list(INSTRUMENTS.keys())


async def _of_state_for(storage: Storage, symbol: str) -> dict | None:
    key = of_key_for(symbol)
    if not key:
        return None
    return await storage.load_of_state(f"{key}USDT")


async def _ai_followup(s) -> None:
    """Commentaire IA en fond → message Telegram SÉPARÉ (n'impacte pas la latence des signaux).
    ⭐⭐⭐⭐⭐ → DeepSeek PRO (reasoner) ; sinon FLASH (chat)."""
    try:
        deep = int((s.meta or {}).get("stars", 0)) >= settings.strategy_ai_pro_stars
        comment = await ai_mod.comment(s, deep=deep)
        if comment:
            tag = "🤖🧠 Analyse IA PRO" if deep else "🤖 Analyse IA"
            await notify_mod.send(f"{tag} · <b>{s.symbol}</b>\n{comment}")
    except Exception as e:  # noqa: BLE001
        log.warning("ai followup %s: %s", s.symbol, type(e).__name__)


async def process_symbol(storage: Storage, symbol: str, state: dict, now_ts: float) -> None:
    ins = get(symbol)
    if ins is None:
        return
    d1 = bars_mod.read_bars(settings.crypto_bridge_dir, symbol, "D1")
    h4 = bars_mod.read_bars(settings.crypto_bridge_dir, symbol, "H4")
    ltf = bars_mod.read_bars(settings.crypto_bridge_dir, symbol, "M15")
    if len(h4) < 10 or len(d1) < 6:
        return
    of_state = await _of_state_for(storage, symbol)

    synergy = synergy_mod.read_synergy(settings.crypto_bridge_dir, symbol)   # TC/TV/macro/news en synergie
    _pivots_cache[symbol] = pivots_mod.from_prev_day(d1)                      # pour enrichir le message trade
    bias, zones, setups = map_symbol(ins, d1, h4, ltf_bars=ltf, of_state=of_state,
                                     pilot_fvg_needs_sweep=settings.strategy_fvg_needs_sweep, synergy=synergy,
                                     abnormal_atr_k=settings.strategy_abnormal_atr_k,
                                     veto_abnormal=settings.strategy_veto_abnormal,
                                     multi_ob=settings.strategy_multi_ob,
                                     choch_perime=settings.strategy_choch_perime,
                                     pd_dealing_range=settings.strategy_pd_dealing_range,
                                     equal_tol_atr=settings.strategy_equal_tol_atr)
    expiry_ts = int(time.time() * 1000) + settings.strategy_zone_expiry_hours * 3600 * 1000

    # NEWS avancée PAR DEVISE (calendrier NEWS_CAL.csv) : annotation + kill-switch fenêtré défensif pour CE symbole.
    now_utc = dt.datetime.now(dt.timezone.utc)
    cal = news_mod.load_calendar(settings.crypto_bridge_dir)
    news_ctx = news_mod.symbol_news(cal, symbol, now_utc,
                                    window_min=settings.strategy_news_window_min,
                                    warn_min=settings.strategy_news_warn_min)
    for s in setups:
        s.meta["news"] = news_ctx                              # affiché dans le message + persisté (shadow)

    block_reason = _block_reason(settings.crypto_bridge_dir)   # double-garde : news kill-switch + perte jour + streak
    # marché fermé (forex/indices le week-end) : NE PAS tenter d'ordre (l'exécuteur maître spammerait des BuyLimit ratés).
    if not block_reason and not is_open(symbol, now_utc.weekday(), now_utc.hour):
        block_reason = "BLOCK_MARKET_CLOSED"
    if not block_reason and news_ctx.get("block"):            # kill-switch news PAR DEVISE prioritaire si event HIGH proche
        block_reason = f"BLOCK_NEWS_{news_ctx.get('ccy') or 'HIGH'}"
    # STABILITÉ DES ORDRES (anti-churn) : on met en cache chaque setup armé, et on écrit le POI depuis l'UNION
    # = setups du tour + setups cachés encore ACTIFS dans le cycle de vie (dans `state`) mais absents ce tour
    # (confirmation order-flow qui clignote). Ainsi l'ordre reste posé tant que le signal vit → plus de re-pose.
    cache = _setup_cache.setdefault(symbol, {})
    for s in setups:
        cache[s.zone_id] = s
    momentary_ids = {s.zone_id for s in setups}
    poi_setups = list(setups) + [cache[zid] for zid in list(cache)
                                 if zid in state and zid not in momentary_ids]
    feeds_mod.write_feeds(settings.crypto_bridge_dir, symbol, bias, poi_setups, expiry_ts, block_reason=block_reason)

    # TRANSPARENCE : si un setup armé est RETENU par le kill-switch news, on AVERTIT dans Telegram (1× par fenêtre)
    # au lieu de laisser l'utilisateur face à un silence. Reprise notifiée quand la fenêtre passe.
    # On teste poi_setups (UNION) et non les setups momentanés : un ordre STABLE (gardé via le cache) qui se fait
    # bloquer par une news doit AUSSI déclencher l'avertissement — sinon le kill-switch cacherait l'info.
    news_blocking = block_reason.startswith("BLOCK_NEWS")
    if news_blocking and poi_setups and symbol not in _news_held:
        _news_held.add(symbol)
        await notify_mod.send(notify_mod.format_news_hold(symbol, poi_setups[0].direction, news_ctx.get("label", "")))
    elif not news_blocking and symbol in _news_held:
        _news_held.discard(symbol)
        await notify_mod.send(notify_mod.format_news_resume(symbol))

    for z in zones:
        await storage.upsert_poi({
            "zone_id": f"{z.symbol}:{z.tf}:{z.kind}:{z.side}:{round(z.proximal, ins.digits)}:{round(z.distal, ins.digits)}",
            "symbol": z.symbol, "instrument_class": ins.klass, "tf": z.tf, "kind": z.kind, "side": z.side,
            "proximal": z.proximal, "distal": z.distal, "impulse_hi": z.impulse_hi, "impulse_lo": z.impulse_lo,
            "has_fvg": z.has_fvg, "broke_opposite": z.broke_opposite, "swept": z.swept, "pd_side": z.pd_side,
            "fib_pos": z.fib_pos, "bias_d1": bias.d1, "bias_h4": bias.h4, "mitigations": z.mitigations,
            "armed": z.armed, "confirm_mode": z.confirm_mode, "confirm_score": z.confirm_score,
            "vp_poc": z.vp_poc, "vp_val": z.vp_val, "vp_vah": z.vp_vah, "absorption": z.absorption,
            "status": z.status, "created_ts": z.created_ts, "expiry_ts": expiry_ts,
        })

    # IMPORTANT : le prix pour la clôture/TP1 doit être à la MÊME ÉCHELLE que entry/sl/tp (barres MT5 démo).
    # Le prix order-flow (of_state, Binance) est une AUTRE échelle → l'utiliser fermait le signal instantanément.
    cur_px = h4[-1].close if h4 else None
    if cur_px is not None:
        _price_cache[symbol] = cur_px          # prix MT5 (échelle du setup) pour l'évaluation de clôture
    for s in setups:
        await storage.insert_setup({
            "setup_id": s.zone_id, "signal_dt": None, "symbol": s.symbol, "instrument_class": s.instrument_class,
            "zone_id": s.zone_id, "tf": s.tf, "kind": s.kind, "side": s.side, "dir": s.direction,
            "bias_d1": s.bias_d1, "bias_h4": s.bias_h4, "pd_side": s.pd_side, "fib_pos": s.fib_pos,
            "swept": s.swept, "entry": s.entry, "sl": s.sl, "tp": s.tp, "rr": s.rr, "atr": s.atr,
            "risk_pct": s.risk_pct, "confirm_mode": s.confirm_mode, "confirm_score": s.confirm_score,
            "guard_reason": s.guard_reason, "fingerprint": s.fingerprint, "tag": s.tag,
            "shadow": json.dumps(s.meta, ensure_ascii=False),
        })
        # CYCLE DE VIE : un setup = UNE opportunité. NOUVEAU → on l'envoie 1× ; sinon silencieux, sauf MISE À JOUR.
        if lifecycle_mod.is_new(state, s):
            await notify_mod.send(notify_mod.format_signal(s))       # 📡 SIGNAL (immédiat, jamais ralenti)
            if int((s.meta or {}).get("stars", 0)) >= settings.strategy_ai_min_stars:
                _t = asyncio.create_task(_ai_followup(s))            # commentaire IA en fond (message séparé)
                _ai_tasks.add(_t); _t.add_done_callback(_ai_tasks.discard)  # réf. forte → pas de GC prématuré
            lifecycle_mod.note_new(state, s, now_ts, cur_px)
            log.info("signal NOUVEAU %s %s entry=%s stars=%s", s.symbol, s.direction, s.entry,
                     (s.meta or {}).get("stars"))
        else:
            lifecycle_mod.touch(state, s, now_ts)                    # toujours actif → on rafraîchit, silencieux
            if lifecycle_mod.check_tp1(state, s, cur_px):            # MISE À JOUR : TP1 franchi
                await notify_mod.send(notify_mod.format_update(
                    s.symbol, "🎯 Objectif 1 (TP1) atteint — pense à sécuriser une partie / remonter le stop."))
                log.info("signal MAJ TP1 %s", s.symbol)


async def main() -> None:
    if not settings.strategy_enabled:
        log.info("strategy_enabled=false — cerveau au repos.")
        return
    storage = Storage()
    await storage.connect()
    symbols = _symbols()
    # Cycle de vie PERSISTANT (survit aux redémarrages) : un setup n'est annoncé qu'UNE fois.
    bd = settings.crypto_bridge_dir
    state_path = os.path.join(bd, "signal_state.json")
    placed_path = os.path.join(bd, "placed_notified.json")
    lot_path = os.path.join(bd, "lot_warned.json")
    cache_path = os.path.join(bd, "setup_cache.json")
    cursor_path = os.path.join(bd, "ev_cursor.json")
    state = lifecycle_mod.load(state_path)
    _placed_notified.update(_load_placed(placed_path))   # PERSISTÉ → pas de « ORDRE PLACÉ » en double au redémarrage
    _lot_warned.update(_load_placed(lot_path))           # idem « ordre non dimensionné » (finding #8)
    _setup_cache.update(_load_cache(cache_path))         # anti-churn survit au redémarrage (finding #1)
    lifecycle_mod.refresh_seen(state, time.time())   # au démarrage : pas de clôture en masse
    close_grace_s = settings.strategy_signal_close_grace_min * 60
    # curseur ZONE_EVENTS PERSISTÉ (finding #4) : on rattrape les ENTER/EXIT écrits pendant un arrêt (notifs/ledger
    # idempotents → pas de doublon). 1er lancement (fichier absent) : baseline à l'EOF (events futurs seulement).
    ev_cursor = _load_int(cursor_path, _count_lines(bd, "ZONE_EVENTS.csv"))
    log.info("Cerveau stratégie zone-based démarré : %s (ZONE_EVENTS baseline=%d, suivis=%d)",
             ", ".join(symbols), ev_cursor, len(state))
    last_refresh = 0.0
    while True:
        now = time.time()
        do_refresh = (now - last_refresh) >= settings.strategy_refresh_seconds
        for sym in symbols:
            ins = get(sym)
            # crypto : ré-arme à chaque tour (order flow) ; forex/métaux : seulement au refresh
            if ins and (ins.klass == "crypto" or do_refresh):
                try:
                    await process_symbol(storage, sym, state, now)
                except Exception as e:  # noqa: BLE001 — une erreur symbole ne tue pas la boucle
                    log.warning("process %s: %s", sym, type(e).__name__)
        # Journal zone dédié → confirme la pose (ZONE_PENDING) + notifie les TRADES EXÉCUTÉS (ENTER)
        try:
            ev_cursor, events = _read_zone_events(settings.crypto_bridge_dir, ev_cursor)
            for e in events:
                r = e["reason"]
                try:
                    if r.startswith("ENTER"):
                        # FILL réel : ouvre le trade dans le ledger, et notif « ✅ TRADE EXÉCUTÉ » SEULEMENT si c'est
                        # une ouverture NOUVELLE (insert réel) → un replay après redémarrage ne re-notifie pas.
                        direction = 1 if e["dir"] == "1" else -1
                        inserted = True
                        try:
                            inserted = await storage.insert_trade_open(int(e["setup_id"]), e["symbol"],
                                                                       "long" if direction == 1 else "short",
                                                                       float(e["entry"]), float(e["sl"]), float(e["tp"]))
                        except (ValueError, TypeError) as ie:
                            log.warning("insert_trade_open %s échoue (%s)", e["symbol"], type(ie).__name__)
                        if inserted:
                            row = {"symbol": e["symbol"], "dir": "BUY" if direction == 1 else "SELL",
                                   "entry": e["entry"], "sl": e["sl"], "tp": e["tp"], "lot": e["lot"], "risk_pct": 1.0}
                            pv = _pivots_cache.get(e["symbol"])
                            try:
                                scen = _tp_scenarios(float(e["entry"]), float(e["tp"]), float(e["sl"]), direction, pv)
                            except (ValueError, TypeError):
                                scen = None
                            await notify_mod.send(notify_mod.format_trade(row, pivots=pv, scenarios=scen))
                            log.info("TRADE EXÉCUTÉ %s %s entry=%s", e["symbol"], e["dir"], e["entry"])
                    elif r.startswith("EXIT"):
                        # CLOSE réel : clôt le ledger (result_r) — AUTO-GUÉRISON si pas d'ENTER (perdu pendant un arrêt).
                        # L'EA met le PRIX DE SORTIE dans le champ entry et le PROFIT dans le champ lot.
                        # Notif « 🏁 TRADE CLÔTURÉ » SEULEMENT sur une clôture NOUVELLE (res non None) → replay silencieux.
                        res = None
                        try:
                            res = await storage.update_trade_close(
                                int(e["setup_id"]), float(e["entry"]), float(e["lot"]),
                                symbol=e["symbol"], dir_=("long" if e["dir"] == "1" else "short"))
                        except (ValueError, TypeError):
                            res = None
                        if res:
                            await notify_mod.send(notify_mod.format_trade_closed(
                                res["symbol"], res["dir"], res.get("result_r"), e["lot"]))
                            log.info("TRADE CLÔTURÉ %s %s R=%s", e["symbol"], r, res.get("result_r"))
                    elif r.startswith("ZONE_PENDING_FAIL"):
                        log.info("pose ordre ÉCHOUÉE %s %s entry=%s", e["symbol"], r, e["entry"])
                    elif r == "LOT_OR_MARGIN":
                        # TRANSPARENCE : setup valide mais lot < lot min (risque trop petit pour la distance de SL) →
                        # on ne trade pas, et on le DIT (1× par setup) au lieu d'un silence. dépot du zone_id dans setup_id.
                        zid = e["setup_id"]
                        if zid not in _lot_warned:
                            _lot_warned.add(zid)
                            await notify_mod.send(notify_mod.format_order_unsized(e["symbol"]))
                        log.info("ordre NON DIMENSIONNÉ %s (lot<min) entry=%s", e["symbol"], e["entry"])
                    elif r.startswith("ZONE_PENDING_"):
                        # ORDRE PLACÉ (succès) : notif « 📌 ORDRE PLACÉ » 1× par setup (type limit/stop dans la raison).
                        otype = r[len("ZONE_PENDING_"):]
                        zid = e["setup_id"]
                        st = state.get(zid)
                        already = bool((st and st.get("placed_notified")) or (zid in _placed_notified))
                        if not already:
                            _placed_notified.add(zid)
                            if st is not None:
                                st["placed_notified"] = True
                            row = {"symbol": e["symbol"], "entry": e["entry"], "sl": e["sl"], "tp": e["tp"], "lot": e["lot"]}
                            await notify_mod.send(notify_mod.format_order_placed(row, otype))
                        log.info("pose ordre %s %s entry=%s", e["symbol"], r, e["entry"])
                except Exception as ex:  # noqa: BLE001 — un event corrompu ne tue pas la boucle
                    log.warning("event %s %s: %s", e.get("symbol"), r, type(ex).__name__)
        except Exception as e:  # noqa: BLE001
            log.warning("poll zone events: %s", type(e).__name__)
        # CLÔTURE adaptée à la durée réelle : TP atteint (terminé) / stop cassé ou disparu (invalidé) /
        # validité écoulée (expiré). On notifie 1× avec la BONNE raison puis on oublie le setup.
        for c in lifecycle_mod.evaluate_closures(state, now, _price_cache.get, close_grace_s):
            _setup_cache.get(c["symbol"], {}).pop(c["zone_id"], None)   # anti-churn : le POI ne le reverra plus → l'EA annule
            _placed_notified.discard(c["zone_id"])                      # un même zone_id réapparu pourra re-notifier « ORDRE PLACÉ »
            _lot_warned.discard(c["zone_id"])                          # idem pour l'alerte « ordre non dimensionné »
            try:
                await notify_mod.send(notify_mod.format_close(c["symbol"], c))
                log.info("signal CLÔTURÉ %s raison=%s", c["symbol"], c.get("reason"))
            except Exception as e:  # noqa: BLE001
                log.warning("notify close %s: %s", c.get("symbol"), type(e).__name__)
        lifecycle_mod.save(state_path, state)          # persiste l'état (survit aux redémarrages)
        _save_placed(placed_path, _placed_notified)    # persiste les zone_ids déjà notifiés « ORDRE PLACÉ »
        _save_placed(lot_path, _lot_warned)            # #8 : dédup « ordre non dimensionné » persistée
        _save_cache(cache_path, _setup_cache)          # #1 : anti-churn survit au redémarrage
        _save_int(cursor_path, ev_cursor)              # #4 : curseur ZONE_EVENTS persisté
        if do_refresh:
            last_refresh = now
            try:
                dxy_synth_mod.build(settings.crypto_bridge_dir)   # DXY LIVE : reconstruit BARS_DXY_H4.csv depuis les majors
            except Exception as e:  # noqa: BLE001 — DXY optionnel, ne doit jamais tuer la boucle
                log.warning("dxy_synth: %s", type(e).__name__)
        await asyncio.sleep(settings.strategy_loop_seconds)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    asyncio.run(main())
