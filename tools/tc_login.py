#!/usr/bin/env python3
# tc_login.py - LOGIN EXNESS VISIBLE (une fois) dans le conteneur tc-scraper, vu via noVNC.
# ------------------------------------------------------------------------------
# Lancé avec DISPLAY=:99 (Xvfb partagé par x11vnc/noVNC). Ouvre Chromium NON-headless sur
# un PROFIL PERSISTANT (/data/tc_profile) et va sur la page de connexion Exness. TU te connectes
# à la main (identifiants + 2FA) via le navigateur noVNC. Le profil persistant garde la session ;
# ensuite tc_signals.py la réutilise en headless. AUCUN mot de passe stocké par le script.
# Reste ouvert TC_LOGIN_WAIT secondes (par défaut 1200 = 20 min) pour te laisser le temps.
import os, time
from tc_scoring import playwright_proxy
PROFILE_DIR = os.path.normpath(os.environ.get("TC_PROFILE") or os.path.join(os.path.expanduser("~"), "tc_profile"))  # chemin stable, MEME que tc_fetch_pw.py
START_URL   = os.environ.get("EXNESS_LOGIN_URL", "https://my.ex-markets.pro/pa/analytics/analystViews")  # signaux sur le white-label ex-markets.pro
ANALYST     = "https://my.exness.com/pa/analytics/analystViews"
WAIT        = int(os.environ.get("TC_LOGIN_WAIT", "1200"))

def main():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        ctx=p.chromium.launch_persistent_context(PROFILE_DIR, headless=False,
              proxy=playwright_proxy(),
              viewport={"width":1380,"height":840},
              user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36",
              ignore_default_args=["--enable-automation"],
              args=["--no-sandbox","--disable-dev-shm-usage","--disable-blink-features=AutomationControlled"])
        # FURTIF : masque navigator.webdriver (Exness détecte l'automation et bloque le login sinon)
        ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined});")
        page=ctx.pages[0] if ctx.pages else ctx.new_page()
        try: page.goto(START_URL, timeout=60000)
        except Exception: pass
        print(f"[tc_login] PROFIL: {PROFILE_DIR}  (existait deja: {os.path.isdir(PROFILE_DIR)})")
        print(f"[tc_login] Connecte-toi (identifiants + 2FA) puis ouvre {ANALYST}.")
        print("[tc_login] QUAND TU AS FINI : FERME simplement la fenetre du navigateur (PAS de Ctrl+C) -> session sauvegardee proprement.")
        try:
            input("[tc_login] >>> Connecte-toi, ouvre Vues techniques, PUIS appuie sur Entrée ICI pour sauvegarder la session... ")
        except EOFError:
            try: time.sleep(WAIT)
            except KeyboardInterrupt: pass
        try: ctx.close()
        except Exception: pass
        print("[tc_login] Profil sauvegarde:", PROFILE_DIR)

if __name__=="__main__": main()
