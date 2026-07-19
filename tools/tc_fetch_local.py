#!/usr/bin/env python3
# tc_fetch_local.py - FETCHER TRADING CENTRAL cote RESIDENTIEL (a lancer sur TON PC, IP residentielle).
# ------------------------------------------------------------------------------
# Pourquoi local : depuis une IP datacenter (VPS), Cloudflare bloque make_url (challenge manage).
# Depuis TON PC (vrai client connecte), ca passe. Ce script :
#   1) lit tes cookies Exness (fichier Netscape exness_cookies.txt, exporte via Cookie-Editor)
#   2) POST make_url -> serve.shtml -> recupere le JWT Trading Central
#   3) GET fibi/v2/trading-strategies/stream pour chaque paire -> signal (trend/pivot/cibles/R-R)
#   4) calcule un biais signe [-1,+1] -> ecrit AI_TC_<SYM>.txt
#   5) POUSSE vers le VPS (umed COMMON) via SSH (alias vps-mt5)
# stdlib uniquement (aucun pip). Lance quand ton PC est allume ; l'EA degrade en NEUTRE quand absent.
#   python tools/tc_fetch_local.py
import os, sys, json, re, base64, http.cookiejar, urllib.request, subprocess, datetime as dt
from tc_scoring import score_tc_record

HERE = os.path.dirname(os.path.abspath(__file__))
COOKIES = os.environ.get("TC_COOKIES", os.path.join(HERE, "exness_cookies.txt"))   # Netscape (Cookie-Editor export)
OUTDIR  = os.environ.get("TC_OUTDIR", os.path.join(HERE, "..", "logs", "tc"))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36"
DEFAULT_PAIRS = {"XAU/USD":"XAUUSD", "EUR/USD":"EURUSD", "USD/JPY":"USDJPY", "GBP/USD":"GBPUSD",
                 "USD/CHF":"USDCHF", "AUD/USD":"AUDUSD", "USD/CAD":"USDCAD", "NZD/USD":"NZDUSD"}  # toutes les majeures + Or (TC les couvre)
try:
    PAIRS = json.loads(os.environ.get("TC_PAIRS","").strip() or json.dumps(DEFAULT_PAIRS))
    if not isinstance(PAIRS,dict) or not PAIRS:
        PAIRS = DEFAULT_PAIRS
except Exception:
    PAIRS = DEFAULT_PAIRS
# Cible VPS (push). Conteneur live + dossier COMMON.
VPS_SSH = os.environ.get("TC_VPS_SSH", "vps-mt5")
UMED    = os.environ.get("TC_UMED", "metatrader-5-umed-mt5-1")
COMMON  = "/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"

def log(*a): print("[tc_fetch]", *a, flush=True)

def symbol_key(sym):
    s=str(sym or "")
    m=re.match(r"^[A-Z0-9]+", s)
    if m and len(m.group(0))>=3:
        return m.group(0)
    return s[:6].upper()

def pair_spec(tc_pair, raw):
    if isinstance(raw,dict):
        broker=str(raw.get("symbol") or raw.get("broker") or raw.get("key") or tc_pair.replace("/",""))
        asset=str(raw.get("asset_class") or raw.get("asset") or raw.get("market") or "FOREX").upper()
        tc_id=str(raw.get("id") or f"{tc_pair.replace('/','%2F')}%3A{asset}")
        return broker, tc_id
    broker=str(raw)
    return broker, f"{tc_pair.replace('/','%2F')}%3AFOREX"

def opener():
    cj = http.cookiejar.MozillaCookieJar(COOKIES); cj.load(ignore_discard=True, ignore_expires=True)
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    op.addheaders = [("User-Agent", UA)]
    return op, cj

def get_jwt(op):
    body = json.dumps({"lang":"ff","page":"av_ideas",
        "client_css":"https://my.exness.com/pa/analytics-widgets/tc_analytics_widgets.css"}).encode()
    req = urllib.request.Request("https://my.exness.com/tcab/api/v1/make_url", data=body, method="POST",
        headers={"Content-Type":"application/json","Origin":"https://my.exness.com",
                 "Referer":"https://my.exness.com/pa/analytics/analystViews","x-g-recaptcha-platform":"true"})
    serve = json.loads(op.open(req, timeout=25).read())["url"]
    body2 = op.open(urllib.request.Request(serve, headers={"Referer":"https://my.exness.com/"}), timeout=25).read().decode("utf-8","replace")
    m = re.findall(r'eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+', body2)
    for j in m:
        try:
            p=j.split(".")[1]; p+="="*(-len(p)%4)
            if json.loads(base64.urlsafe_b64decode(p)).get("clientId","").startswith("rc-"): return j
        except Exception: pass
    return m[0] if m else None

def fetch_fibi(op, jwt, tc_id):
    url = f"https://api.tradingcentral.com/fibi/v2/trading-strategies/stream?id={tc_id}&lang=fr-fr"
    # plusieurs variantes d'auth essayees (le 1er run confirme laquelle marche) :
    for hdrs in (
        {"Origin":"https://site.recognia.com","Referer":"https://site.recognia.com/","Accept":"text/event-stream","Authorization":"Bearer "+jwt},
        {"Origin":"https://site.recognia.com","Referer":"https://site.recognia.com/","Accept":"text/event-stream","x-tc-token":jwt},
    ):
        try:
            r = op.open(urllib.request.Request(url, headers=hdrs), timeout=25)
            return r.read().decode("utf-8","replace")
        except urllib.error.HTTPError as e:
            log(f"{tc_id}: fibi {e.code} ({list(hdrs)[-1]})"); last=e
        except Exception as e:
            log(f"{tc_id}: {type(e).__name__}"); last=e
    # variante token en query
    try:
        r = op.open(urllib.request.Request(url+"&token="+jwt, headers={"Accept":"text/event-stream","Origin":"https://site.recognia.com"}), timeout=25)
        return r.read().decode("utf-8","replace")
    except Exception as e:
        log(f"{tc_id}: fibi token-query échec {type(e).__name__}"); return None

def parse_sse(t):
    ev={}; cur=None
    for line in (t or "").splitlines():
        if line.startswith("event:"): cur=line[6:].strip()
        elif line.startswith("data:") and cur:
            try: ev[cur]=json.loads(line[5:].strip())
            except Exception: pass
    return ev

def bias(ev):
    j=ev.get("journey",{}) or {}; intr=ev.get("intraday",{}) or {}
    st=ev.get("shortTerm",{}) or {}
    rr=(j.get("riskRewardRatio") or {})
    strat=(j.get("recommendedStrategy") or {})
    tr=(j.get("trend") or intr.get("trend") or st.get("trend") or "").lower()
    score=score_tc_record({
        "published_age_h": 0.0,
        "trend": tr,
        "horizon": j.get("horizon") or intr.get("horizon") or "",
        "rr_value": rr.get("value"),
        "rr_assessment": rr.get("assessment"),
        "pivot": intr.get("pivot"),
        "entry_range": strat.get("entryRange"),
        "targets": strat.get("targetPrices"),
        "support": [intr.get("support1"), intr.get("support2"), intr.get("support3")],
        "resistance": [intr.get("resistance1"), intr.get("resistance2"), intr.get("resistance3")],
        "title": (ev.get("title",{}) or {}).get("title"),
    })
    return round(float(score.get("bias",0.0)),3), tr, intr.get("pivot")

def push(sym, val):
    # ecrit AI_TC_<SYM>.txt dans le COMMON du conteneur live via SSH (pas de secret en CLI)
    cmd = ["ssh", VPS_SSH, f'docker exec -i {UMED} bash -lc "cat > \\"{COMMON}/AI_TC_{symbol_key(sym)}.txt\\""']
    try:
        subprocess.run(cmd, input=f"{val:.3f}".encode(), timeout=30, check=True)
        return True
    except Exception as e:
        log(f"push {sym} échec: {e}"); return False

def main():
    if not os.path.exists(COOKIES):
        log(f"ABSENT: {COOKIES} — exporte tes cookies Exness (Cookie-Editor -> Netscape) ici."); sys.exit(1)
    os.makedirs(OUTDIR, exist_ok=True)
    op,_ = opener()
    try: jwt = get_jwt(op)
    except Exception as e: log("make_url/serve échec (cookies périmés ? Cloudflare ?):", e); sys.exit(1)
    if not jwt: log("JWT TC introuvable dans serve.shtml"); sys.exit(1)
    log("JWT TC obtenu.")
    n=0
    for tc_pair, raw_spec in PAIRS.items():
        sym, tc_id = pair_spec(tc_pair, raw_spec)
        raw = fetch_fibi(op, jwt, tc_id)
        ev = parse_sse(raw)
        if not ev: log(f"{sym}: pas de données fibi"); continue
        b,tr,piv = bias(ev)
        open(os.path.join(OUTDIR, f"AI_TC_{symbol_key(sym)}.txt"),"w").write(f"{b:.3f}")
        ok = push(sym, b)
        log(f"{sym}: trend={tr} pivot={piv} -> bias={b:+.3f} {'(poussé VPS)' if ok else '(local seul)'}")
        n+=1
    log(f"FINI {dt.datetime.now():%H:%M} — {n} paires.")

if __name__=="__main__": main()
