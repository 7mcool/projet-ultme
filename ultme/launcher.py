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
    print("  ULTME — Sovereign Macro Intelligence")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} {'[DRY RUN]' if dry_run else '[LIVE DEMO]'}")
    print("=" * 60 + "\n")

    # 1. Connexion API
    try:
        client = ExnessClient()
        logger.info("Connexion Exness API...")
        acc = client.get_account()
        logger.info(f"[OK] Compte connecte : {acc}")
    except Exception as e:
        logger.error(f"[ERR] Connexion API echouee : {e}")
        logger.error("-> Lance d'abord : python -m ultme.core.executor.api_test")
        return

    # 2. Solde
    try:
        balance = client.get_balance()
        logger.info(f"[$] Solde : ${balance:.2f}")
    except Exception as e:
        logger.warning(f"Balance non recuperee via API ({e}) -- utilisation balance estimee $20")
        balance = 20.0

    if balance < 1.0:
        logger.error("Solde insuffisant pour trader ($1 minimum)")
        return

    record_trade_start(balance)

    # 3. Status des positions ouvertes
    try:
        positions = client.get_positions()
        if positions:
            logger.info(f"[POS] {len(positions)} position(s) ouverte(s) :")
            for p in positions:
                logger.info(f"   {p}")
        else:
            logger.info("[POS] Aucune position ouverte")
    except Exception as e:
        logger.warning(f"Impossible de recuperer les positions : {e}")
        positions = []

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
        logger.info("DRY RUN — aucun ordre placé.")
        return

    # 5. Placement des ordres (max 2 setups par session)
    placed = 0
    for setup in setups[:2]:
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
