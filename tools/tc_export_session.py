#!/usr/bin/env python3
"""Exporte la session TC/Exness du profil Playwright LOCAL (cookies + localStorage)
vers un storage_state JSON, pour l'importer dans le profil du conteneur tc-scraper.

Le fichier de sortie contient des cookies de session : NE PAS commiter (couvert par
logs/ dans .gitignore), transfert direct vers le VPS uniquement.

Usage : python tools/tc_export_session.py  ->  logs/tc_storage_state.json
"""
import json
import os
import sys

PROFILE = os.environ.get("TC_PROFILE", r"C:\Users\hp\tc_profile")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs", "tc_storage_state.json")


def main():
    from playwright.sync_api import sync_playwright
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            PROFILE, headless=True,
            args=["--disable-blink-features=AutomationControlled", "--disable-dev-shm-usage"])
        state = ctx.storage_state()
        ctx.close()
    n_cookies = len(state.get("cookies", []))
    doms = sorted({c.get("domain", "") for c in state.get("cookies", [])})
    interesting = [d for d in doms if any(k in d for k in ("exness", "ex-markets", "recognia", "tradingcentral", "cloudflare"))]
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(state, f)
    print(f"storage_state exporte -> {OUT}")
    print(f"cookies: {n_cookies} | domaines pertinents: {', '.join(interesting) if interesting else 'AUCUN (session locale vide ?)'}")
    if not interesting:
        sys.exit(1)


if __name__ == "__main__":
    main()
