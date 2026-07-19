#!/usr/bin/env python3
"""tc_probe_btc.py — Sonde ONE-SHOT (2026-07-14, demande utilisateur "corrige TC et
fais qu'il prenne en charge tout") : ouvre la page Vues techniques (headful, meme
profil que tc_fetch_pw), tape "Bitcoin" dans la recherche du widget Recognia et
JOURNALISE TOUTES les URLs api.tradingcentral.com appelees par la page -> on lit
le format d'id exact du flux crypto au lieu de le deviner (5 formats deja 404).
Sortie : logs/tc_probe_urls.log (toutes les URLs) + resume console.
Aucun effet de bord : ne pousse rien au VPS, ne touche pas au marker.
"""
import os, sys, json, datetime as dt, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tc_scoring import playwright_proxy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS = os.path.join(ROOT, "logs")
PROFILE = os.environ.get("TC_PROFILE", r"C:\Users\hp\tc_profile")
HEADLESS = os.environ.get("TC_HEADLESS", "1") != "0"
OUT = os.path.join(LOGS, "tc_probe_urls.log")

def main():
    from playwright.sync_api import sync_playwright
    os.makedirs(LOGS, exist_ok=True)
    urls = []
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(PROFILE, headless=HEADLESS,
                proxy=playwright_proxy(),
                args=["--disable-blink-features=AutomationControlled","--disable-dev-shm-usage"])
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        def on_req(req):
            if "tradingcentral.com" in req.url or "recognia.com" in req.url:
                urls.append(req.url)
        pg.on("request", on_req)
        try:
            pg.goto("https://my.ex-markets.pro/pa/trading/accounts", wait_until="domcontentloaded", timeout=60000)
            pg.wait_for_timeout(5000)
        except Exception: pass
        try:
            pg.goto("https://my.ex-markets.pro/pa/analytics/analystViews", wait_until="domcontentloaded", timeout=60000)
        except Exception as e:
            print("goto analystViews:", e)
        pg.wait_for_timeout(10000)
        print("frames:", [f.url[:90] for f in pg.frames])
        # cherche un champ de recherche dans chaque frame (widget Recognia = iframe)
        typed = False
        for fr in pg.frames:
            if typed: break
            for sel in ("input[type=search]", "input[type=text]",
                        "input[placeholder*='earch' i]", "input[placeholder*='echerch' i]",
                        "input[placeholder*='ymbole' i]", "input[placeholder*='nstrument' i]"):
                try:
                    loc = fr.locator(sel)
                    n = loc.count()
                except Exception:
                    continue
                for i in range(min(n, 4)):
                    try:
                        el = loc.nth(i)
                        if not el.is_visible():
                            continue
                        el.click(timeout=3000)
                        el.fill("")
                        el.type("Bitcoin", delay=90)
                        pg.wait_for_timeout(3500)
                        # clique la premiere suggestion contenant Bitcoin
                        for ssel in ("text=Bitcoin / USD", "text=Bitcoin", "[role=option]", "li"):
                            try:
                                sug = fr.locator(ssel).first
                                if sug.is_visible():
                                    sug.click(timeout=3000)
                                    typed = True
                                    break
                            except Exception:
                                continue
                        if typed:
                            print(f"recherche OK via frame={fr.url[:60]} sel={sel}")
                            break
                    except Exception:
                        continue
                if typed: break
        if not typed:
            print("AVERTISSEMENT : champ de recherche non trouve — les URLs capturees restent utiles.")
        pg.wait_for_timeout(9000)   # laisse la page charger la vue Bitcoin (stream)
        # sauve le HTML du widget Recognia (vue Bitcoin rendue serveur) pour ecrire le parseur
        for fr in pg.frames:
            if "recognia.com" in fr.url:
                try:
                    html = fr.content()
                    with open(os.path.join(LOGS, "tc_btc_view.html"), "w", encoding="utf-8") as f:
                        f.write(html)
                    print(f"[probe] HTML widget sauve ({len(html)} c) -> logs/tc_btc_view.html | frame={fr.url[:80]}")
                except Exception as e:
                    print("[probe] dump HTML err:", e)
        ctx.close()
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(urls))
    print(f"[probe] {len(urls)} URLs capturees -> {OUT}")
    hits = [u for u in urls if any(k in u for k in ("stream", "instrument", "search", "coverage", "22905", "BTC", "itcoin"))]
    for u in hits[-25:]:
        print("  ", u[:200])

if __name__ == "__main__":
    main()
