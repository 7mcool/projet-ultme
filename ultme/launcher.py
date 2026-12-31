"""
ULTME Launcher — Point d'entrée principal.

Usage :
  python -m ultme.launcher            # Lance en mode live (demo)
  python -m ultme.launcher --dry-run  # Analyse sans placer d'ordres
  python -m ultme.launcher --status   # Affiche les positions ouvertes

Le launcher :
  1. Vérifie la connexion API Exness
  2. Récupère le solde
  3. Scanne tous les instruments (macro trend W1/D1)
  4. Vérifie les garde-fous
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


def main(dry_run: bool = False, status_only: bool = False):
    from ultme.core.executor.exness_client import ExnessClient, APIError
    from ultme.core.executor.guards import check_all, record_trade_start
    from ultme.strategies.macro_swing.analyzer import scan_all, calc_lot_size

    print("\n" + "=" * 60)
    print("  ULTME - Sovereign Macro Intelligence")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} {'[DRY RUN]' if dry_run else '[LIVE DEMO]'}")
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
    logger.info("Analyse macro (W1/D1) en cours...")
    setups = scan_all(balance)

    if not setups:
        logger.info("[--] Aucun setup valide detecte -- marche sans tendance claire")
        return

    logger.info(f"[OK] {len(setups)} setup(s) detecte(s):")
    for s in setups:
        lots = calc_lot_size(balance, s.risk_pct, s.entry, s.sl, s.symbol)
        risk_usd = balance * s.risk_pct
        tp_usd   = risk_usd * s.rr

        direction_mark = "[BUY]" if s.direction == "BUY" else "[SELL]"
        print(f"  {direction_mark} {s.symbol}")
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

    # 5. Placement des ordres
    placed = 0
    for setup in setups:
        # Garde-fous
        ok, reason = check_all(
            balance=balance,
            open_positions=len(positions) + placed,
            risk_pct=setup.risk_pct * 100,
            env=os.getenv("EXNESS_ENV", "demo"),
        )
        if not ok:
            logger.warning(f"[BLOCK] Setup {setup.symbol} bloque : {reason}")
            continue

        lots = calc_lot_size(balance, setup.risk_pct, setup.entry, setup.sl, setup.symbol)

        # Securite : verifier que le risque reel (au min lot) ne depasse pas 25% du solde
        sl_dist = abs(setup.entry - setup.sl)
        pip_values = {"EURUSD": 10.0, "USDJPY": 9.0, "XAUUSD": 100.0}
        pv = pip_values.get(setup.symbol, 10.0)
        if "JPY" in setup.symbol:
            pips = sl_dist * 100
        elif "XAU" in setup.symbol:
            pips = sl_dist * 10
        else:
            pips = sl_dist * 10000
        actual_risk_usd = lots * pips * pv
        actual_risk_pct = actual_risk_usd / balance
        if actual_risk_pct > 0.25:
            logger.warning(
                f"[SKIP] {setup.symbol} : risque reel {actual_risk_pct*100:.0f}% "
                f"({actual_risk_usd:.2f}$) depasse 25% du solde -- compte trop petit pour ce symbole"
            )
            continue

        try:
            result = client.place_market_order(
                symbol=setup.symbol,
                side=setup.direction.lower(),
                volume=lots,
                sl=setup.sl,
                tp=setup.tp,
                comment=f"ULTME_MACRO_{setup.conviction}",
            )
            logger.success(
                f"[TRADE] ORDRE PLACE : {setup.direction} {setup.symbol} "
                f"{lots} lots @ {setup.entry} | SL={setup.sl} TP={setup.tp}"
            )
            logger.debug(f"API response : {result}")
            placed += 1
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
    main(dry_run=dry_run, status_only=status_only)
