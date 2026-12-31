"""
ULTME Launcher — Point d'entrée principal.

Usage :
  python -m ultme.launcher             # Ordres marché en mode live (demo)
  python -m ultme.launcher --limit     # Ordres limites (entrée sur retracement)
  python -m ultme.launcher --dry-run   # Analyse sans placer d'ordres
  python -m ultme.launcher --status    # Affiche les positions ouvertes

Le launcher :
  1. Vérifie la connexion API Exness
  2. Récupère le solde
  3. Scanne tous les instruments (macro trend W1/D1)
  4. Vérifie les garde-fous (risque par trade + risque portefeuille)
  5. Place les ordres si conditions remplies
  6. Logue tout dans SQLite + affiche dans le terminal
"""

import sys
import os
import json
from datetime import datetime
from loguru import logger
from dotenv import load_dotenv

load_dotenv()

# Configure les logs
os.makedirs("logs", exist_ok=True)
logger.remove()
logger.add(sys.stderr, level="INFO", format="<green>{time:HH:mm:ss}</green> | <level>{message}</level>")
logger.add("logs/ultme_{time:YYYY-MM-DD}.log", level="DEBUG", rotation="1 day")


def main(dry_run: bool = False, status_only: bool = False, use_limit: bool = False):
    from ultme.core.executor.exness_client import ExnessClient, APIError
    from ultme.core.executor.guards import check_all, record_trade_start
    from ultme.strategies.macro_swing.analyzer import scan_all, calc_lot_size

    print("\n" + "=" * 60)
    print("  ULTME - Sovereign Macro Intelligence")
    mode_label = "[DRY RUN]" if dry_run else ("[LIVE DEMO LIMIT]" if use_limit else "[LIVE DEMO MARKET]")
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
        logger.info(f"[OK] Compte : balance=${balance:.2f}  leverage={state.get('leverage','?')}x")
    except Exception as e:
        logger.error(f"[ERR] Connexion API echouee : {e}")
        logger.error("-> Verifie les creds dans .env et relance")
        return

    if balance < 1.0:
        logger.error("Solde insuffisant pour trader ($1 minimum)")
        return

    record_trade_start(balance)

    # 3. Status positions (depuis le snapshot deja charge, sans nouvel appel API)
    positions = positions_raw
    if positions:
        logger.info(f"[POS] {len(positions)} position(s) ouverte(s) :")
        for p in positions:
            logger.info(f"   {p}")
    else:
        logger.info("[POS] Aucune position ouverte")

    if status_only:
        return

    # 4. Analyse macro — scan tous les instruments
    logger.info(f"Analyse macro (W1/D1) en cours... [{'LIMIT' if use_limit else 'MARKET'}]")
    setups = scan_all(balance, use_limit=use_limit)

    if not setups:
        logger.info("[--] Aucun setup valide detecte -- marche sans tendance claire")
        return

    logger.info(f"[OK] {len(setups)} setup(s) detecte(s):")
    for s in setups:
        lots = calc_lot_size(balance, s.risk_pct, s.entry, s.sl, s.symbol)
        risk_usd = balance * s.risk_pct
        tp_usd   = risk_usd * s.rr

        direction_mark = "[BUY]" if s.direction == "BUY" else "[SELL]"
        print(f"  {direction_mark} {s.symbol} [{s.order_type}]")
        print(f"     Direction  : {s.direction} ({s.conviction})")
        print(f"     Entree     : {s.entry}")
        print(f"     SL         : {s.sl}  (risque ~${risk_usd:.2f})")
        print(f"     TP         : {s.tp}  (gain cible ~${tp_usd:.2f})")
        print(f"     R:R        : 1:{s.rr}")
        print(f"     Lots       : {lots}")
        print(f"     Raison     : {s.reason}\n")

    if dry_run:
        logger.info("DRY RUN -- aucun ordre place.")
        return

    # Utilitaire : calcul risque reel en $ pour une position
    def _actual_risk_usd(symbol, entry, sl, lots):
        sl_dist = abs(entry - sl)
        pv = {"EURUSD": 10.0, "USDJPY": 9.0, "XAUUSD": 100.0}.get(symbol, 10.0)
        if "JPY" in symbol:
            pips = sl_dist * 100
        elif "XAU" in symbol:
            pips = sl_dist * 10
        else:
            pips = sl_dist * 10000
        return lots * pips * pv

    # 5. Placement des ordres
    placed = 0
    portfolio_risk_usd = 0.0  # cumul des risques des trades deja places cette session
    for setup in setups:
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
        except Exception as e:
            logger.error(f"[ERR] Echec ordre {setup.symbol} : {e}")

    if placed == 0:
        logger.info("Aucun ordre place cette session.")
    else:
        logger.success(f"[DONE] {placed} ordre(s) place(s) sur compte demo.")

    client.close()


if __name__ == "__main__":
    dry_run     = "--dry-run" in sys.argv
    status_only = "--status"  in sys.argv
    use_limit   = "--limit"   in sys.argv
    main(dry_run=dry_run, status_only=status_only, use_limit=use_limit)
