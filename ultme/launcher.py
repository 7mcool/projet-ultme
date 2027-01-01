"""
ULTME Launcher — Point d'entrée principal.

Usage :
  python -m ultme.launcher             # Auto : MARKET si prix déjà au niveau, sinon LIMIT
  python -m ultme.launcher --market    # Forcer MARKET sur tous les setups
  python -m ultme.launcher --dry-run   # Analyse sans placer d'ordres
  python -m ultme.launcher --status    # Affiche positions + ordres en attente + SL/TP
  python -m ultme.launcher --session   # Session : place + monitor 5min + pyramide + partial close
  python -m ultme.launcher --agressif  # Mode news : pyramide jusqu'à +4R (mercredi London/NY)

Comportement par défaut (auto) :
  - Calcule l'entrée idéale = close_weekly ± 0.3×ATR
  - Si le prix daily actuel est DÉJÀ à ce niveau → MARKET (exécution immédiate)
  - Sinon → LIMIT (en attente indéfiniment jusqu'à remplissage naturel)
  - Skip si instrument déjà couvert (position ouverte ou ordre en attente)
  - 1 position par instrument max
"""

import sys
import os
import json
from datetime import datetime
from loguru import logger
from dotenv import load_dotenv

load_dotenv()

# Notifications et logging (silencieux si non configuré)
try:
    from ultme.core.notifications import telegram as tg
    from ultme.core.data_layer.trade_log import log_open as _log_open
except ImportError:
    tg = None
    _log_open = None

# Configure les logs
os.makedirs("logs", exist_ok=True)
logger.remove()
logger.add(sys.stderr, level="INFO", format="<green>{time:HH:mm:ss}</green> | <level>{message}</level>")
logger.add("logs/ultme_{time:YYYY-MM-DD}.log", level="DEBUG", rotation="1 day")


def main(dry_run: bool = False, status_only: bool = False, force_market: bool = False):
    from ultme.core.executor.exness_client import ExnessClient, APIError
    from ultme.core.executor.guards import check_all, record_trade_start
    from ultme.strategies.macro_swing.analyzer import scan_all, calc_lot_size

    print("\n" + "=" * 60)
    print("  ULTME - Sovereign Macro Intelligence")
    mode_label = "[DRY RUN]" if dry_run else ("[LIVE DEMO MARKET FORCE]" if force_market else "[LIVE DEMO AUTO]")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} {mode_label}")
    print("=" * 60 + "\n")

    # 1. Connexion API — un seul appel snapshot pour tout extraire
    try:
        client = ExnessClient()
        logger.info("Connexion Exness API...")
        snapshot = client.get_account()   # snapshot unique : balance + positions + orders
        state    = snapshot.get("account_state", {})
        balance  = float(state.get("balance") or state.get("equity") or 20.0)
        positions_raw = snapshot.get("positions") or []
        orders_raw    = snapshot.get("orders")    or []
        logger.info(f"[OK] Compte : balance=${balance:.2f}  leverage={state.get('leverage','?')}x")
    except Exception as e:
        logger.error(f"[ERR] Connexion API echouee : {e}")
        logger.error("-> Verifie les creds dans .env et relance")
        return

    if balance < 1.0:
        logger.error("Solde insuffisant pour trader ($1 minimum)")
        return

    record_trade_start(balance)

    # 3. Status positions + ordres en attente
    positions = positions_raw

    # Instruments déjà couverts (position ouverte OU ordre limite en attente)
    instruments_open    = {p["instrument"] for p in positions if p.get("state") == "open"}
    # Ordres d'entrée en attente (type != sltp = ordre limite/stop non encore exécuté)
    pending_entry_orders = [
        o for o in orders_raw
        if o.get("order_type") not in ("sltp",) and o.get("state") in ("placed", "pending")
    ]
    instruments_pending = {o["instrument"] for o in pending_entry_orders}
    instruments_covered = instruments_open | instruments_pending

    if positions:
        logger.info(f"[POS] {len(positions)} position(s) ouverte(s) : {list(instruments_open)}")
    else:
        logger.info("[POS] Aucune position ouverte")

    if pending_entry_orders:
        logger.info(f"[WAIT] {len(pending_entry_orders)} ordre(s) limite(s) en attente : {list(instruments_pending)}")

    if status_only:
        if positions:
            for p in positions:
                logger.info(f"   {p}")
        # Affiche aussi les ordres avec SL/TP
        for o in orders_raw:
            if o.get("order_type") == "sltp":
                logger.info(f"   SLTP {o['instrument']}: SL={o['stop_loss_price']} TP={o['take_profit_price']}")
        return

    # 4. Analyse macro — scan tous les instruments
    logger.info(f"Analyse macro (W1/D1) en cours... [{'MARKET FORCE' if force_market else 'AUTO'}]")
    setups = scan_all(balance, force_market=force_market)

    if not setups:
        logger.info("[--] Aucun setup valide detecte -- marche sans tendance claire")
        return

    # Utilitaire risque réel (défini ici pour être disponible dans l'affichage ET le placement)
    def _actual_risk_usd(symbol, entry, sl, lots):
        sl_dist = abs(entry - sl)
        pv = {"EURUSD": 10.0, "USDJPY": 9.0, "XAUUSD": 100.0}.get(symbol, 10.0)
        if "JPY" in symbol:
            pips = sl_dist * 100
        elif "XAU" in symbol:
            pips = sl_dist        # XAUUSD: 1 point = 1 pip (oz price)
        else:
            pips = sl_dist * 10000
        return lots * pips * pv

    logger.info(f"[OK] {len(setups)} setup(s) detecte(s):")
    for s in setups:
        lots     = calc_lot_size(balance, s.risk_pct, s.entry, s.sl, s.symbol)
        actual_r = _actual_risk_usd(s.symbol, s.entry, s.sl, lots)
        pv       = {"EURUSD": 10.0, "USDJPY": 9.0, "XAUUSD": 100.0}.get(s.symbol, 10.0)
        if "JPY" in s.symbol:
            tp_pips = abs(s.entry - s.tp) * 100
        elif "XAU" in s.symbol:
            tp_pips = abs(s.entry - s.tp)
        else:
            tp_pips = abs(s.entry - s.tp) * 10000
        actual_tp = lots * tp_pips * pv

        direction_mark = "[BUY]" if s.direction == "BUY" else "[SELL]"
        print(f"  {direction_mark} {s.symbol} [{s.order_type}]")
        print(f"     Direction  : {s.direction} ({s.conviction})")
        print(f"     Entree     : {s.entry}")
        print(f"     SL         : {s.sl}  (risque REEL ~${actual_r:.2f} = {actual_r/balance*100:.0f}% capital)")
        print(f"     TP         : {s.tp}  (gain cible ~${actual_tp:.2f})")
        print(f"     R:R        : 1:{s.rr}")
        print(f"     Lots       : {lots}")
        print(f"     Raison     : {s.reason}\n")

    if dry_run:
        logger.info("DRY RUN -- aucun ordre place.")
        return

    # 5. Placement des ordres
    placed = 0
    portfolio_risk_usd = 0.0  # cumul des risques des trades deja places cette session
    for setup in setups:
        # Skip si instrument déjà couvert (position ouverte ou ordre limite en attente)
        if setup.symbol in instruments_covered:
            logger.info(f"[SKIP] {setup.symbol} : deja couvert (position ou ordre en attente)")
            continue
        lots = calc_lot_size(balance, setup.risk_pct, setup.entry, setup.sl, setup.symbol)

        # Risque reel en $ pour ce trade (peut etre > theoretical si capital petit)
        trade_risk_usd = _actual_risk_usd(setup.symbol, setup.entry, setup.sl, lots)
        trade_risk_pct = trade_risk_usd / balance * 100

        # Risque portefeuille total si on ajoute ce trade
        total_portfolio_pct = (portfolio_risk_usd + trade_risk_usd) / balance * 100

        ok, reason = check_all(
            balance=balance,
            open_positions=len(positions) + placed,
            risk_pct=trade_risk_pct,
            env=os.getenv("EXNESS_ENV", "demo"),
            portfolio_risk_pct=total_portfolio_pct,
        )
        if not ok:
            logger.warning(f"[BLOCK] Setup {setup.symbol} bloque : {reason}")
            continue

        try:
            if setup.order_type == "LIMIT":
                result = client.place_limit_order(
                    symbol=setup.symbol,
                    side=setup.direction.lower(),
                    volume=lots,
                    price=setup.entry,
                    sl=setup.sl,
                    tp=setup.tp,
                    comment=f"ULTME_MACRO_{setup.conviction}",
                )
                logger.success(
                    f"[TRADE] ORDRE LIMITE : {setup.direction} {setup.symbol} "
                    f"{lots} lots @ {setup.entry} | SL={setup.sl} TP={setup.tp}"
                )
            else:
                result = client.place_market_order(
                    symbol=setup.symbol,
                    side=setup.direction.lower(),
                    volume=lots,
                    sl=setup.sl,
                    tp=setup.tp,
                    comment=f"ULTME_MACRO_{setup.conviction}",
                )
                logger.success(
                    f"[TRADE] ORDRE MARCHE : {setup.direction} {setup.symbol} "
                    f"{lots} lots @ {setup.entry} | SL={setup.sl} TP={setup.tp}"
                )
            logger.debug(f"API response : {result}")
            placed += 1
            portfolio_risk_usd += trade_risk_usd

            # Logging SQLite + Telegram
            try:
                rr = setup.rr if hasattr(setup, "rr") else 0
                if _log_open:
                    _log_open(
                        setup.symbol, setup.direction, setup.entry,
                        setup.sl, setup.tp, lots,
                        order_type=setup.order_type,
                        conviction=str(setup.conviction),
                    )
                if tg:
                    tg.trade_opened(
                        setup.symbol, setup.direction, lots,
                        setup.entry, setup.sl, setup.tp, rr,
                    )
            except Exception:
                pass

        except Exception as e:
            logger.error(f"[ERR] Echec ordre {setup.symbol} : {e}")

    if placed == 0:
        logger.info("Aucun ordre place cette session.")
    else:
        logger.success(f"[DONE] {placed} ordre(s) place(s) sur compte demo.")

    client.close()


def session_monitor(interval_sec: int = 300, aggressive: bool = False):
    """
    Mode --session : boucle toutes les 5 min.
    - Vérifie la gate horaire (London/NY overlap 12h-18h Paris)
    - Lance main() une fois pour placer les entrées initiales
    - Surveille les positions : partial close, SL move, pyramide
    - aggressive=True → pyramide jusqu'à +4R (mode news mercredi)
    """
    import time
    from ultme.core.executor.exness_client import ExnessClient, APIError
    from ultme.core.executor.position_manager import ManagedPosition, manage_position
    from ultme.core.data_layer.calendar import print_today, next_event_minutes
    from ultme.core.executor.session_gate import (
        is_session_active, is_trading_day, session_status_str, minutes_until_session
    )

    max_pyramid_levels = 4 if aggressive else 2
    mode_label = "AGRESSIF (news +4R)" if aggressive else "STANDARD (2R)"

    print("\n" + "="*60)
    print(f"  ULTME SESSION MODE — {mode_label}")
    print("="*60)

    # Affiche le calendrier du jour
    print("\n  Annonces économiques aujourd'hui :")
    print_today()
    print()

    # Gate horaire : avertir si hors session
    gate_status = session_status_str()
    print(f"  Fenêtre de session : {gate_status}")
    if not is_session_active():
        mins = minutes_until_session()
        print(f"  [GATE] Hors session — monitoring passif. Session dans {mins} min.")
        if tg:
            tg.send(f"⏳ ULTME démarré — session dans {mins} min\nMode : {mode_label}")
    else:
        print("  [GATE] Session ACTIVE — trading autorisé")
        if tg:
            tg.session_start(20.0)  # balance lue au premier tick

    # Lance l'analyse initiale et place les entrées (seulement si session active)
    if is_session_active() and is_trading_day():
        main(dry_run=False, status_only=False, force_market=False)
    else:
        logger.info("[GATE] Analyse initiale reportée — attente de la fenêtre de session")

    # Registre des positions gérées (position_id → ManagedPosition)
    tracked: dict[str, ManagedPosition] = {}
    last_session_state = is_session_active()

    def _notify(msg: str):
        if tg:
            tg.send(msg)

    while True:
        time.sleep(interval_sec)
        try:
            # Gate horaire : si on vient d'entrer en session, lancer l'analyse
            in_session = is_session_active() and is_trading_day()
            if in_session and not last_session_state:
                logger.info("[GATE] Session ouverte — lancement de l'analyse")
                _notify("🔔 ULTME — fenêtre de session ouverte\nAnalyse en cours...")
                main(dry_run=False, status_only=False, force_market=False)
            last_session_state = in_session

            client = ExnessClient()
            snap   = client.get_account()

            # Valide le solde avant tout — un snapshot invalide ne doit pas
            # initialiser les guards avec une valeur par défaut (20$) qui fausserait
            # le calcul de DD journalier.
            raw_balance = snap.get("account_state", {}).get("balance")
            try:
                balance = float(raw_balance)
                if balance <= 0:
                    raise ValueError("balance <= 0")
            except (TypeError, ValueError):
                logger.warning(f"[MONITOR] Solde invalide ({raw_balance!r}) — tick ignoré")
                client.close()
                continue

            positions = snap.get("positions") or []
            orders    = snap.get("orders") or []

            # Garantit que les guards journaliers (DD, pertes consécutives) sont initialisés
            # même si main() a été sauté (démarrage hors session). Seulement si solde validé.
            from ultme.core.executor.guards import record_trade_start
            record_trade_start(balance)

            # Calcule le risque portefeuille total AVANT la boucle.
            # Fail-closed : si une position ouverte manque de SL valide, on considère
            # le risque inconnu → portfolio_risk_usd = inf → toutes les pyramides bloquées ce tick.
            _PV   = {"EURUSD": 10.0, "USDJPY": 9.0, "XAUUSD": 100.0}
            _MULT = {"EURUSD": 10000, "USDJPY": 100, "XAUUSD": 1}
            portfolio_risk_usd = 0.0
            _portfolio_risk_computable = True
            for _p in positions:
                if _p.get("state") != "open":
                    continue
                _pid   = str(_p["position_id"])
                _entry = _p.get("open_price")
                _lots  = _p.get("volume")
                _sltp  = next((o for o in orders if o.get("position_id") == _pid and o.get("order_type") == "sltp"), None)
                _sl_px = _sltp.get("stop_loss_price") if _sltp else None
                if not _sl_px or not _entry or not _lots:
                    logger.warning(f"[MONITOR] Position {_pid} sans SL/entry/volume — pyramide bloquée ce tick")
                    _portfolio_risk_computable = False
                    break
                _sym = _p.get("instrument", "")
                portfolio_risk_usd += float(_lots) * (abs(float(_entry) - float(_sl_px)) * _MULT.get(_sym, 10000)) * _PV.get(_sym, 10.0)

            if not _portfolio_risk_computable:
                portfolio_risk_usd = float("inf")   # bloque check_all pour toutes les pyramides

            # Un seul ordre de pyramide par tick GLOBAL pour éviter que portfolio_risk_usd
            # devienne périmé si deux positions pyramident dans le même tick.
            pyramids_placed_this_tick = 0

            open_ids = set()
            for p in positions:
                if p.get("state") != "open":
                    continue
                pid    = str(p["position_id"])
                symbol = p.get("instrument", "")
                open_ids.add(pid)

                sltp     = next((o for o in orders if o.get("position_id") == pid and o.get("order_type") == "sltp"), None)
                sl_price = float(sltp["stop_loss_price"])  if sltp and sltp.get("stop_loss_price")  else 0.0
                tp_price = float(sltp["take_profit_price"]) if sltp and sltp.get("take_profit_price") else 0.0

                if pid not in tracked:
                    side  = p.get("side", "BUY").upper()
                    entry = float(p.get("open_price", 0))
                    lots  = float(p.get("volume", 0.01))
                    tracked[pid] = ManagedPosition(
                        position_id=pid, symbol=symbol,
                        direction=side, entry=entry,
                        sl_initial=sl_price, tp=tp_price,
                        lots_initial=lots,
                    )
                    logger.info(f"[MONITOR] Nouveau suivi : {symbol} {side} {lots} lots @ {entry}")

                current_price = float(p.get("current_price") or p.get("price") or p.get("open_price", 0))
                if current_price == 0:
                    continue

                # Pyramide bloquée hors session et après la première tentative du tick.
                # pyramids_placed_this_tick est incrémenté POST-appel : les levels sont
                # marqués dans pyramid_done AVANT place_market_order (dans manage_position),
                # donc len(pyramid_done) augmente dès la tentative — pas seulement en succès.
                can_pyramid = in_session and pyramids_placed_this_tick == 0
                pyramid_this_tick = max_pyramid_levels if can_pyramid else 0
                prev_pyramid_count = len(tracked[pid].pyramid_done)

                tracked[pid] = manage_position(
                    client, tracked[pid], current_price, balance,
                    open_pos_count=len(open_ids),
                    max_pyramid=pyramid_this_tick,
                    notify=_notify,
                    existing_portfolio_risk_usd=portfolio_risk_usd,
                )

                # Si pyramid_done a grandi → une tentative a eu lieu (succès ou état inconnu)
                if len(tracked[pid].pyramid_done) > prev_pyramid_count:
                    pyramids_placed_this_tick += 1
                    # Ajoute le risque estimé de la pyramide à portfolio_risk_usd
                    # pour que les positions suivantes dans cette boucle voient le vrai risque.
                    _sym = tracked[pid].symbol
                    _sl_dist_pyr = abs(current_price - tracked[pid].entry)
                    if _sl_dist_pyr > 0:
                        _risk_added = (0.01 * (_sl_dist_pyr * _MULT.get(_sym, 10000))
                                       * _PV.get(_sym, 10.0))
                        portfolio_risk_usd += _risk_added

            # Nettoie les positions fermées
            for pid in list(tracked.keys()):
                if pid not in open_ids:
                    logger.info(f"[MONITOR] Position {pid} fermée — retirée du suivi")
                    del tracked[pid]

            # Annonce imminente ?
            for sym in {t.symbol for t in tracked.values()}:
                mins = next_event_minutes(sym, min_impact="High")
                if mins is not None and 0 <= mins <= 30:
                    logger.warning(f"[CALENDAR] Annonce HAUTE impact {sym} dans {mins} min !")
                    if tg:
                        tg.news_alert(sym, "HIGH impact", mins)

            client.close()

        except KeyboardInterrupt:
            print("\n[SESSION] Arrêt manuel.")
            if tg:
                tg.send("🛑 ULTME arrêté manuellement")
            break
        except Exception as e:
            logger.error(f"[MONITOR] Erreur boucle : {e}")
            if tg:
                tg.session_error(f"Erreur monitoring ({type(e).__name__}) — voir logs locaux")


if __name__ == "__main__":
    dry_run      = "--dry-run"  in sys.argv
    status_only  = "--status"   in sys.argv
    force_market = "--market"   in sys.argv
    session_mode = "--session"  in sys.argv
    aggressive   = "--agressif" in sys.argv

    if session_mode or aggressive:
        session_monitor(aggressive=aggressive)
    else:
        main(dry_run=dry_run, status_only=status_only, force_market=force_market)
