#!/usr/bin/env python3
# tc_fetch_pw.py - RECOLTE TRADING CENTRAL via le PROFIL Playwright connecte (sur TON PC) + push VPS.
# ------------------------------------------------------------------------------
# Approche INTERCEPTION (robuste au white-label ex-markets.pro vs exness.com et a Cloudflare) :
#   1) ouvre la page "Vues techniques" sur TON domaine (la session du profil passe Cloudflare),
#   2) la page appelle fibi elle-meme -> on INTERCEPTE sa requete pour recuperer le JWT + headers exacts,
#   3) on REJOUE fibi (api.tradingcentral.com, hors Cloudflare-Exness) pour les 8 paires.
# Prerequis : login fait via tc_login.py (meme profil). FERME le navigateur de login avant.
#   python tools\tc_fetch_pw.py
import os, sys, json, subprocess, datetime as dt, urllib.parse, re
from tc_scoring import score_tc_record, score_fields, local_time_label, playwright_proxy, enrich_detail_fields
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    except Exception:
        pass
PROFILE = os.path.normpath(os.environ.get("TC_PROFILE") or os.path.join(os.path.expanduser("~"), "tc_profile"))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS_DIR = os.path.join(ROOT, "logs")
RAW_JSONL = os.path.join(LOGS_DIR, "tc_raw.jsonl")
RAW_JSONL_MAX_BYTES = 20 * 1024 * 1024  # rotation simple -> tc_raw.jsonl.1
VPS  = os.environ.get("TC_VPS_SSH", "vps-mt5")
UMED = os.environ.get("TC_UMED", "metatrader-5-umed-mt5-1")
COMMON = "/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
HEADLESS = os.environ.get("TC_HEADLESS", "1") != "0"
MAX_PUBLISHED_HOURS = float(os.environ.get("TC_MAX_PUBLISHED_HOURS", "12"))
# domaines a essayer (white-label d'abord, puis exness) - surchargeable par TC_ANALYST_URL
ANALYST_URLS = ([os.environ["TC_ANALYST_URL"]] if os.environ.get("TC_ANALYST_URL") else
                ["https://my.ex-markets.pro/pa/analytics/analystViews"])  # le compte est sur le white-label ex-markets.pro
DEFAULT_PAIRS = {"XAU/USD":"XAUUSD","EUR/USD":"EURUSD","USD/JPY":"USDJPY","GBP/USD":"GBPUSD",
                 "USD/CHF":"USDCHF","AUD/USD":"AUDUSD","USD/CAD":"USDCAD","NZD/USD":"NZDUSD",
                 # 2026-07-14 (etape 1 plan de niveau) : BTC/XAG etaient TC_MISSING a 100% dans
                 # l'etude 16j -> la porte TC leur etait inapplicable. XAG = meme route que XAU.
                 # BTC : asset_class crypto (si TC ne le couvre pas, le fetch loggue "fibi 404"
                 # et continue — echec par paire non bloquant).
                 "XAG/USD":"XAGUSD",
                 # 21/07 : USDSGD retire du live (remplace par le petrole WTI) ; USOIL prend sa
                 # place. Route "recognia" comme les indices : TC publie une vue niveaux pour le
                 # brut, sans R/R -> bareme plafonne (jamais GOOD/STRONG sans R/R).
                 "Crude Oil":{"symbol":"USOIL","route":"recognia","ric":".CLc1","asset_class":"COMMODITY"},
                 # Couverture TC confirmee par technical_views_coverage (23/07) :
                 # Brent ICE = 0#LCO:, gaz naturel NYMEX = 0#NG:.
                 "Brent (ICE)":{"symbol":"UKOIL","route":"recognia","ric":"0#LCO:","asset_class":"COMMODITY"},
                 "Natural Gas (NYMEX)":{"symbol":"XNGUSD","route":"recognia","ric":"0#NG:","asset_class":"COMMODITY"},
                 # CRYPTO (14/07) : le stream fibi n'existe PAS pour la crypto (5 formats d'id
                 # testes = 404 ; verdict sonde tc_probe_btc : la vue est rendue SERVEUR par
                 # site.recognia.com/exness/serve.shtml?symbol=<ric>) -> route "recognia" :
                 # GET de la page HTML + parse (preference/pivot/cible/heure). Bareme HONNETE
                 # documente : TC ne publie NI R/R NI entree sur la crypto -> plafond WEAK
                 # bias 0.50 si niveaux coherents et frais (jamais GOOD/STRONG sans R/R).
                 "BTC/USD":{"symbol":"BTCUSD","route":"recognia","ric":".BTCUSD","asset_class":"CRYPTO"},
                 "ETH/USD":{"symbol":"ETHUSD","route":"recognia","ric":".ETHUSD","asset_class":"CRYPTO"},
                 "Nasdaq 100":{"symbol":"USTEC","route":"recognia","ric":".NDX","asset_class":"INDEX"},
                 "S&P 500":{"symbol":"US500","route":"recognia","ric":".SPX","asset_class":"INDEX"},
                 "Nikkei 225":{"symbol":"JP225","route":"recognia","ric":".N225","asset_class":"INDEX"},
                 "S&P-ASX 200":{"symbol":"AUS200","route":"recognia","ric":".AXJO","asset_class":"INDEX"},
                 # 23/07 : 9 instruments ajoutes au live (demande user). RIC Reuters standards pour les
                 # indices ; croises FX simples. TC ne couvre pas forcement tout : un echec est NON
                 # BLOQUANT et loggue "fibi 404" (auto-validation, comme le "null" TV). A affiner si un
                 # RIC s'avere faux (aucune vue TC ne sortira, l'instrument reste juste sans 2e porte).
                 "EUR/GBP":"EURGBP","EUR/JPY":"EURJPY","USD/CNH":"USDCNH",
                 "DAX 40":{"symbol":"DE30","route":"recognia","ric":".GDAXI","asset_class":"INDEX"},
                 "CAC 40":{"symbol":"FR40","route":"recognia","ric":".FCHI","asset_class":"INDEX"},
                 "FTSE 100":{"symbol":"UK100","route":"recognia","ric":".FTSE","asset_class":"INDEX"},
                 "Euro Stoxx 50":{"symbol":"STOXX50","route":"recognia","ric":".STOXX50E","asset_class":"INDEX"},
                 "Hang Seng":{"symbol":"HK50","route":"recognia","ric":".HSI","asset_class":"INDEX"},
                 # Platinum est absent de la couverture TC capturee le 23/07. Ne plus interroger
                 # l'identifiant invente .XPT : publier un etat neutre explicite et mesurable.
                 "Platinum":{"symbol":"XPTUSD","route":"none","asset_class":"COMMODITY",
                             "reason":"instrument_absent_tc_coverage"}}

def load_pairs():
    raw=os.environ.get("TC_PAIRS","").strip()
    if not raw:
        return DEFAULT_PAIRS
    try:
        parsed=json.loads(raw)
        return parsed if isinstance(parsed,dict) and parsed else DEFAULT_PAIRS
    except Exception as e:
        print("[tc_fetch] TC_PAIRS illisible -> liste par defaut:", e)
        return DEFAULT_PAIRS

PAIRS = load_pairs()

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

def push_file(name, content):
    try:
        subprocess.run(["ssh", VPS, f"docker exec -i {UMED} sh -c 'cat > \"{COMMON}/{name}.tmp\" && mv \"{COMMON}/{name}.tmp\" \"{COMMON}/{name}\"'"],
                       input=str(content).encode(), timeout=30, check=True); return True
    except Exception as e: print("  push err", e); return False

def push(sym, val):
    return push_file(f"AI_TC_{symbol_key(sym)}.txt", f"{val:.3f}")

def push_no_coverage(tc_pair, sym, reason="instrument_absent_tc_coverage"):
    """Publie un etat TC neutre, valide et explicite pour un instrument non couvert."""
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    fields = {
        "asof": now,
        "published": "",
        "published_age_h": "",
        "freshness": "no_coverage",
        "tc_pair": tc_pair,
        "symbol": sym,
        "symbol_key": symbol_key(sym),
        "bias": "0.000",
        "score_model": "no_coverage",
        "score_action": "NO_COVERAGE",
        "score_confidence": "0",
        "score_reason": clean_text(reason, 80),
        "trend": "",
        "horizon": "",
        "rr": "",
        "assessment": "no_coverage",
        "source": "tc_fetch_pw",
        "tc_coverage": "none",
    }
    detail = "|".join(f"{k}={v}" for k, v in fields.items())
    return push(sym, 0.0) and push_file(
        f"AI_TC_DETAIL_{symbol_key(sym)}.txt", detail
    )

def dump_raw_events(pair, ev):
    """ADDITIF : append des payloads SSE bruts par paire dans logs/tc_raw.jsonl
    (une ligne JSON compacte {ts,pair,event,payload} par event) pour trancher ce
    que TC fournit vraiment. Rotation simple : >20 Mo -> renomme en .1 (ecrase
    l'ancien .1). Jamais bloquant pour le fetch."""
    try:
        os.makedirs(LOGS_DIR, exist_ok=True)
        try:
            if os.path.exists(RAW_JSONL) and os.path.getsize(RAW_JSONL) > RAW_JSONL_MAX_BYTES:
                os.replace(RAW_JSONL, RAW_JSONL + ".1")
        except Exception as e:
            print("  raw rotate err", e)
        ts = dt.datetime.now(dt.timezone.utc).isoformat()
        with open(RAW_JSONL, "a", encoding="utf-8") as f:
            for name, raw in (ev or {}).items():
                f.write(json.dumps({"ts": ts, "pair": pair, "event": name, "payload": raw},
                                   ensure_ascii=False, separators=(",", ":")) + "\n")
    except Exception as e:
        print("  raw dump err", e)

def save_coverage(resp):
    """Capture PASSIVE : si la page Analyst Views a appele technical_views_coverage,
    sauvegarde le corps brut dans logs/tc_coverage_latest.json (aucun appel actif)."""
    if resp is None:
        return
    try:
        body = resp.body()
        os.makedirs(LOGS_DIR, exist_ok=True)
        path = os.path.join(LOGS_DIR, "tc_coverage_latest.json")
        with open(path, "wb") as f:
            f.write(body)
        n = None
        try:
            data = json.loads(body.decode("utf-8", "replace"))
            if isinstance(data, list):
                n = len(data)
            elif isinstance(data, dict):
                for key in ("instruments", "items", "data", "results", "symbols", "coverage"):
                    if isinstance(data.get(key), list):
                        n = len(data[key]); break
                if n is None:
                    n = len(data)
        except Exception:
            pass
        extra = f", ~{n} instruments" if n is not None else ""
        print(f"[tc_fetch] coverage capturee -> {path} ({len(body)} octets{extra})")
    except Exception as e:
        print("  coverage err", e)

def parse_sse(t):
    ev={}; cur=None
    for l in (t or "").splitlines():
        if l.startswith("event:"): cur=l[6:].strip()
        elif l.startswith("data:") and cur:
            try: ev[cur]=json.loads(l[5:].strip())
            except Exception: pass
    return ev

def payload(ev, key):
    v=ev.get(key,{}) or {}
    return v.get(key,v) if isinstance(v,dict) else {}

def numbers(v):
    if v is None: return []
    if isinstance(v,(int,float)): return [float(v)]
    if isinstance(v,str):
        return [float(x) for x in re.findall(r"(?<![A-Za-z])[-+]?\d+(?:\.\d+)?", v)]
    if isinstance(v,list):
        out=[]
        for x in v: out += numbers(x)
        return out
    if isinstance(v,dict):
        out=[]
        for x in v.values(): out += numbers(x)
        return out
    return []

def fmt_nums(vals, limit=6):
    clean=[]
    for v in vals:
        if v not in clean:
            clean.append(v)
    return ",".join(f"{x:.6g}" for x in clean[:limit])

def clean_text(v, limit=80):
    # '|' = separateur du DETAIL ; ';' = separateur CSV de l'EA (les champs TC remontent au Context)
    s=str(v or "").replace("|","/").replace(";",",").replace("\n"," ").replace("\r"," ").strip()
    return re.sub(r"\s+"," ",s)[:limit]

def error_kind(exc):
    """Retour court sans URL, header, cookie ou JWT dans les logs."""
    return type(exc).__name__

def published_age_hours(*vals):
    for v in vals:
        if not v: continue
        try:
            s=str(v).replace("Z","+00:00")
            x=dt.datetime.fromisoformat(s)
            if x.tzinfo is None: x=x.replace(tzinfo=dt.timezone.utc)
            return max(0.0,(dt.datetime.now(dt.timezone.utc)-x.astimezone(dt.timezone.utc)).total_seconds()/3600.0)
        except Exception:
            pass
    return -1.0

def normalize(tc_pair, sym, ev, bias, score=None):
    j=payload(ev,"journey"); intr=payload(ev,"intraday"); st=payload(ev,"shortTerm")
    insights=payload(ev,"insights")
    rr=(j.get("riskRewardRatio") or {})
    strat=(j.get("recommendedStrategy") or {})
    pub=j.get("dateTime") or intr.get("dateTime") or st.get("dateTime") or ""
    ageh=published_age_hours(pub)
    score_vals=score_fields(score or {})
    rec={
        "asof": dt.datetime.now(dt.timezone.utc).isoformat(),
        "published": pub,
        "published_local_gmt1": local_time_label(pub),
        "published_age_h": f"{ageh:.1f}" if ageh>=0 else "",
        "freshness": "old" if ageh>MAX_PUBLISHED_HOURS else ("unknown" if ageh<0 else "fresh"),
        "tc_pair": tc_pair,
        "symbol": sym,
        "symbol_key": symbol_key(sym),
        "bias": f"{bias:.3f}",
        "score_model": score_vals.get("score_model",""),
        "score_action": score_vals.get("score_action",""),
        "score_confidence": score_vals.get("score_confidence",""),
        "score_reason": score_vals.get("score_reason",""),
        "score_horizon_relation": score_vals.get("score_horizon_relation",""),
        "ai_score": score_vals.get("ai_score",""),
        "ai_reason": score_vals.get("ai_reason",""),
        "trend": clean_text((j.get("trend") or intr.get("trend") or st.get("trend") or "").lower(),20),
        "horizon": clean_text(j.get("horizon") or intr.get("horizon") or "",20),
        "rr": clean_text(rr.get("value") or "",20),
        "assessment": clean_text((rr.get("assessment") or "").lower(),30),
        "pivot": clean_text(intr.get("pivot") or "",30),
        "entry": fmt_nums(numbers(strat.get("entryRange"))),
        "targets": fmt_nums(numbers(strat.get("targetPrices"))),
        "support": fmt_nums(numbers([intr.get("support1"),intr.get("support2"),intr.get("support3")])),
        "resistance": fmt_nums(numbers([intr.get("resistance1"),intr.get("resistance2"),intr.get("resistance3")])),
        "title": clean_text((ev.get("title",{}) or {}).get("title"),80),
        "source": "tc_fetch_pw",
    }
    line="|".join(f"{k}={v}" for k,v in rec.items())
    # cles ADDITIVES en fin de ligne (ih_/st_/jr_/mt_, comment, tc_*, payload_keys) ;
    # les cles existantes ci-dessus restent inchangees (compat EA/ai_pairs/archive).
    for k,v in enrich_detail_fields(ev).items():
        if k not in rec:
            line += f"|{k}={v}"
    return line

def parse_recognia_view(html):
    """Parse la vue Technical Views rendue serveur (route crypto). Retourne le bloc le plus
    court terme (INTRADAY d'abord dans la page) : dict {trend,pivot,target,support,age_h,pref}
    ou None. Tolerant EN/FR ; nombres avec virgules de milliers."""
    t = re.sub(r"<script.*?</script>", " ", html, flags=re.S)
    t = re.sub(r"<style.*?</style>", " ", t, flags=re.S)
    t = re.sub(r"<[^>]+>", "|", t)
    t = re.sub(r"[|\s]+", " ", t)
    def num(pat):
        m = re.search(pat + r"[ :]*([\d][\d,  ]*(?:\.\d+)?)", t, re.I)
        if not m: return 0.0
        try: return float(m.group(1).replace(",", "").replace(" ", "").replace(" ", ""))
        except Exception: return 0.0
    pivot   = num(r"(?:Pivot level found at|Point pivot|Niveau pivot)")
    target  = num(r"(?:Target level found at|Objectif|Niveau cible)")
    support = num(r"(?:Support level found at|Niveau de support|Support)")
    m = re.search(r"(?:Our preference|Notre pr[ée]f[ée]rence)\s*:?\s*(.{5,160}?)\s*(?:Alternative|Sc[ée]nario)", t, re.I)
    pref = (m.group(1).strip() if m else "")
    # direction : les niveaux d'abord (cible vs pivot), les mots en contre-verification
    ndir = 1 if (target > pivot > 0) else (-1 if (0 < target < pivot) else 0)
    lo = pref.lower()
    wdir = 1 if re.search(r"upside|rebound|rise|bounce|advance|hauss|rebond", lo) else \
          (-1 if re.search(r"downside|decline|drop|pullback|under pressure|baiss|repli", lo) else 0)
    if ndir == 0: ndir = wdir
    if ndir == 0 or (wdir != 0 and wdir != ndir): return None          # incoherent -> pas d'avis
    # heure de publication "8:15 PM (UTC+1)" ou "20:15 (UTC+1)" -> age en heures
    age_h = -1.0
    m = re.search(r"(\d{1,2}):(\d{2})\s*(AM|PM)?\s*\(UTC([+-]\d{1,2})\)", t, re.I)
    if m:
        hh, mm = int(m.group(1)), int(m.group(2))
        ap = (m.group(3) or "").upper()
        if ap == "PM" and hh < 12: hh += 12
        if ap == "AM" and hh == 12: hh = 0
        tz = dt.timezone(dt.timedelta(hours=int(m.group(4))))
        now = dt.datetime.now(tz)
        pub = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if pub > now + dt.timedelta(minutes=10): pub -= dt.timedelta(days=1)
        age_h = (now - pub).total_seconds() / 3600.0
    return {"dir": ndir, "trend": ("bullish" if ndir == 1 else "bearish"), "pivot": pivot,
            "target": target, "support": support, "age_h": age_h, "pref": pref}

def _recognia_frame(pg):
    for fr in pg.frames:
        if "site.recognia.com" in fr.url: return fr
    return None

def fetch_recognia(pg, sid, pairs, n_ref, failures, no_coverage):
    """Route widget : NAVIGATION DANS L'IFRAME Recognia (JS execute -> l'heure de publication
    est rendue, contrairement au GET statique qui sort STALE) + parse + push.
    Bareme prudent (widget = niveaux sans R/R ni entree) : bias 0.50 WEAK
    si frais (<=MAX_PUBLISHED_HOURS) et niveaux coherents ; sinon 0.00 WATCH_ONLY/STALE."""
    if not sid:
        print("[tc_fetch] route recognia : session_id non capture -> widgets sautes")
        failures.extend(str(raw.get("symbol") or tcp) for tcp, raw in pairs)
        return
    for tcp, raw in pairs:
        sym = raw["symbol"]; ric = raw["ric"]
        asset = str(raw.get("asset_class") or "WIDGET").lower()
        url = ("https://site.recognia.com/exness/serve.shtml?ref=technical_views_home&sid="
               + urllib.parse.quote(sid) + "&page=technical_views&symbol=" + urllib.parse.quote(ric))
        try:
            fr = _recognia_frame(pg)
            if fr is None:
                print(f"{sym}: iframe recognia introuvable")
                failures.append(sym)
                continue
            fr.evaluate("u => { window.location.href = u; }", url)
            html = ""
            for _ in range(12):                        # attend le rendu JS (max ~12 s)
                pg.wait_for_timeout(1000)
                fr = _recognia_frame(pg)
                if fr is None: continue
                try: html = fr.content()
                except Exception: continue
                if re.search(r"(Pivot level found|Point pivot|Niveau pivot)", html) and "(UTC" in html:
                    break
            v = parse_recognia_view(html) if html else None
        except Exception as e:
            print(f"{sym}: recognia {error_kind(e)}")
            failures.append(sym)
            continue
        # PAS DE COUVERTURE TC (22/07) : certains instruments — le pétrole via Recognia/Exness — n'ont
        # AUCUNE analyse publiée. La page répond « No analysis is available for this instrument ». Ce
        # n'est PAS un échec de fetch (réseau/rendu) : c'est un état PERMANENT et attendu. Le compter
        # comme `failure` le faisait remonter en ERREUR à CHAQUE passage (le « TC erreur .CLc1 » qui
        # bombarde). On le traite comme une absence propre : saut SANS l'ajouter aux échecs, et une
        # trace claire écrite pour que l'aval sache que c'est « non couvert », pas « en panne ».
        if html and re.search(r"[Nn]o analysis is available|[Aa]ucune analyse (n'est )?disponible", html):
            print(f"{sym}: pas de couverture Trading Central (normal pour cet instrument) — saut sans erreur")
            push_no_coverage(tcp, sym, "no_analysis_available_for_instrument")
            no_coverage.append(sym)
            n_ref[0] += 1
            continue
        if v is None:
            print(f"{sym}: vue illisible/incoherente -> saut")
            failures.append(sym)
            continue
        stale = (v["age_h"] < 0 or v["age_h"] > MAX_PUBLISHED_HOURS)
        ok_lv = (v["pivot"] > 0 and v["target"] > 0)
        bias = 0.0; action = "WATCH_ONLY"; conf = 0; reason = f"{asset}_widget_niveaux_incomplets"
        if stale: action, reason = "STALE", f"publication_ancienne_{v['age_h']:.1f}h"
        elif ok_lv:
            bias = 0.50 * v["dir"]; action = "WEAK"; conf = 50
            reason = f"{asset}_widget_ladder,niveaux_coherents,rr_indisponible_plafond_weak"
        pub_iso = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=max(v["age_h"], 0.0))).isoformat()
        ev = {"intraday": {"trend": v["trend"], "pivot": v["pivot"], "dateTime": pub_iso,
                           "support1": (v["support"] or None), "horizon": "intraday"},
              "journey": {"horizon": "intraday",
                          "recommendedStrategy": {"targetPrices": [v["target"]] if v["target"] else []},
                          "riskRewardRatio": {}},
              "title": {"title": v["pref"][:80]}}
        score = {"bias": bias, "confidence": conf, "action": action,
                 "score_model": "recognia_widget_v1", "score_reason": reason, "ai_score": "off",
                 "horizon_relation": "unknown"}
        detail = normalize(tcp, sym, ev, bias, score)
        okp = push(sym, bias)
        okd = push_file(f"AI_TC_DETAIL_{symbol_key(sym)}.txt", detail)
        print(f"{sym}: {v['trend']:8} pivot(SL)={v['pivot']:g} cible={v['target']:g} age={v['age_h']:.1f}h"
              f" -> bias={bias:+.3f} action={action} conf={conf} [route recognia]{' [VPS]' if okp and okd else ''}")
        n_ref[0] += 1

def main():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(PROFILE, headless=HEADLESS,
                proxy=playwright_proxy(),
                args=["--disable-blink-features=AutomationControlled","--disable-dev-shm-usage"])
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        cap = {"hdrs": None, "token": None, "token_hdrs": None, "rec_sid": None}
        def on_req(req):
            url=req.url
            if "fibi/v2/trading-strategies/stream" in url and not cap["hdrs"]:
                cap["hdrs"] = dict(req.headers)
            if "api.tradingcentral.com/logs/v3" in url and "token=" in url and not cap["token"]:
                cap["token"] = urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get("token",[None])[0]
                cap["token_hdrs"] = dict(req.headers)
            if "site.recognia.com/exness/ajax.shtml" in url and "session_id=" in url and not cap["rec_sid"]:
                cap["rec_sid"] = urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get("session_id",[None])[0]
        pg.on("request", on_req)
        cov = {"resp": None}
        def on_resp(resp):
            # passif : on ne fait que memoriser la reponse coverage (corps lu apres la navigation)
            try:
                if resp.status == 200 and "technical_views_coverage" in resp.url:
                    cov["resp"] = resp
            except Exception:
                pass
        pg.on("response", on_resp)
        print("[tc_fetch] PROFIL:", PROFILE, "| existe:", os.path.isdir(PROFILE))
        # 1) absorbe le "switch" white-label (la 1ere nav redirige vers /pa/?sw=true puis /pa/trading/accounts)
        try:
            pg.goto("https://my.ex-markets.pro/pa/trading/accounts", wait_until="domcontentloaded", timeout=60000)
            pg.wait_for_timeout(5000)
        except Exception: pass
        # 2) va aux Vues techniques (ré-essaie si le switch redirige encore)
        for url in ANALYST_URLS:
            for attempt in range(3):
                try: pg.goto(url, wait_until="domcontentloaded", timeout=60000)
                except Exception as e: print("  goto échec", e); break
                pg.wait_for_timeout(9000)
                if cap["hdrs"] or cap["token"] or "analystViews" in pg.url: break
            print("  ->", url, "| fibi capté:", bool(cap["hdrs"]), "| token TC:", bool(cap["token"]), "| url finale:", pg.url[:75])
            if cap["hdrs"] or cap["token"]: break
        save_coverage(cov["resp"])  # capture passive coverage (si la page l'a appelee)
        if not cap["hdrs"] and not cap["token"]:
            print("[tc_fetch] AUCUN appel fibi ni token TC capté -> la page Vues techniques ne s'est pas chargée connectée.")
            print("           Relance tc_login.py, connecte-toi, passe le switch de domaine, puis relance avec TC_HEADLESS=0 si besoin.")
            # La couverture statique ne dépend pas de la session. Publier cet état même en panne
            # d'authentification empêche de confondre "TC ne couvre pas ce marché" avec TC_STALE.
            no_coverage = []
            for tcp, raw in PAIRS.items():
                if not isinstance(raw, dict) or raw.get("route") != "none":
                    continue
                sym = str(raw.get("symbol") or tcp.replace("/", ""))
                reason = str(raw.get("reason") or "instrument_absent_tc_coverage")
                if push_no_coverage(tcp, sym, reason):
                    no_coverage.append(sym)
                    print(f"{sym}: NO_COVERAGE ({reason}) [VPS]")
            failed = [
                pair_spec(tcp, raw)[0]
                for tcp, raw in PAIRS.items()
                if not isinstance(raw, dict) or raw.get("route") != "none"
            ]
            status = (
                f"asof={dt.datetime.now(dt.timezone.utc).isoformat()}|ok={len(no_coverage)}"
                f"|expected={len(PAIRS)}|complete=0|failed={','.join(sorted(set(failed)))}"
                f"|no_coverage={','.join(sorted(set(no_coverage)))}"
                f"|max_published_h={MAX_PUBLISHED_HOURS:g}|source=tc_fetch_pw|auth=missing"
            )
            push_file("TC_FETCH_STATUS.txt", status)
            # 2026-07-14 : sortir en ECHEC (avant : return -> exit 0 -> tc_fetch_task.cmd ecrivait
            # le marker de succes sur un fetch VIDE et le veilleur croyait TC frais pendant 2h).
            ctx.close(); sys.exit(2)
        if cap["hdrs"]:
            hdrs = cap["hdrs"]
            [hdrs.pop(k, None) for k in ("content-length","content-type",":path",":method",":authority",":scheme")]
        else:
            hdrs = {k:v for k,v in (cap["token_hdrs"] or {}).items() if not k.startswith(":")}
            [hdrs.pop(k, None) for k in ("content-length","content-type",":path",":method",":authority",":scheme")]
            hdrs.update({"accept":"text/event-stream","authorization":"Bearer "+cap["token"],"origin":"https://site.recognia.com","referer":"https://site.recognia.com/"})
        n=0
        failures=[]
        no_coverage=[]
        recognia_pairs=[(tcp,raw) for tcp,raw in PAIRS.items()
                        if isinstance(raw,dict) and raw.get("route")=="recognia"]
        no_coverage_pairs=[(tcp,raw) for tcp,raw in PAIRS.items()
                           if isinstance(raw,dict) and raw.get("route")=="none"]
        for tcp, raw in PAIRS.items():
            if isinstance(raw,dict) and raw.get("route") in ("recognia","none"):
                continue
            sym, tc_id = pair_spec(tcp, raw)
            # 2026-07-14 : essais multiples d'id (cle id_alt) — TC ne documente pas le format
            # des ids hors FOREX ; on tente les variantes jusqu'au premier 200 (cout : 1 GET/404).
            id_cands=[tc_id]
            if isinstance(raw,dict) and raw.get("id_alt"): id_cands+=[str(x) for x in raw["id_alt"]]
            try:
                r=None
                for cand in id_cands:
                    url=f"https://api.tradingcentral.com/fibi/v2/trading-strategies/stream?id={cand}&lang=fr-fr"
                    r=ctx.request.get(url, headers={**hdrs, "accept":"text/event-stream"})
                    if r.status!=200 and cap["token"]:
                        r=ctx.request.get(url+"&token="+urllib.parse.quote(cap["token"]), headers={"accept":"text/event-stream","origin":"https://site.recognia.com"})
                    if r.status==200:
                        if cand!=tc_id: print(f"{sym}: id retenu = {cand}")
                        break
                if r is None or r.status!=200:
                    print(f"{sym}: fibi {r.status if r is not None else 'n/a'} ({len(id_cands)} id testes)")
                    failures.append(sym)
                    continue
                d=r.text()
            except Exception as e:
                print(f"{sym}: {error_kind(e)}")
                failures.append(sym)
                continue
            ev=parse_sse(d)
            dump_raw_events(sym, ev)  # dump brut additif (diagnostic payloads TC)
            j=payload(ev,"journey"); intr=payload(ev,"intraday"); st=payload(ev,"shortTerm")
            insights=payload(ev,"insights"); rr=(j.get("riskRewardRatio")or{})
            strat=(j.get("recommendedStrategy") or {})
            tr=(j.get("trend") or intr.get("trend") or st.get("trend") or "").lower()
            assess=(rr.get("assessment") or "").lower(); rrv=rr.get("value") or 0
            ageh=published_age_hours(j.get("dateTime"), intr.get("dateTime"))
            old=(ageh>MAX_PUBLISHED_HOURS)
            rec_for_score={
                "published_age_h": ageh,
                "trend": tr,
                "horizon": j.get("horizon") or intr.get("horizon") or "",
                "rr_value": rrv,
                "rr_assessment": rr.get("assessment"),
                "pivot": intr.get("pivot"),
                "entry_range": strat.get("entryRange"),
                "targets": strat.get("targetPrices"),
                "support": [intr.get("support1"),intr.get("support2"),intr.get("support3")],
                "resistance": [intr.get("resistance1"),intr.get("resistance2"),intr.get("resistance3")],
                "title": (ev.get("title",{}) or {}).get("title"),
                "short_term_trend": st.get("trend"),
                "short_term_age_h": published_age_hours(st.get("dateTime")),
                "insights_trend": insights.get("trend"),
                "mtf_analysis": payload(ev,"multiTimeFrameAnalysis"),
                "symbol": sym,
                "tc_pair": tcp,
            }
            score=score_tc_record(rec_for_score, MAX_PUBLISHED_HOURS)
            bias=round(float(score.get("bias",0.0)),3)
            detail=normalize(tcp,sym,ev,bias,score)
            ok=push(sym,bias)
            ok_detail=push_file(f"AI_TC_DETAIL_{symbol_key(sym)}.txt", detail)
            age_txt=f" age={ageh:.1f}h" if ageh>=0 else ""
            old_txt=" OLD->neutral" if old else ""
            print(f"{sym}: {tr or 'n/a':8} pivot(SL)={intr.get('pivot')} RR={rrv}({assess}) horizon={j.get('horizon')}{age_txt}{old_txt} -> bias={bias:+.3f} action={score.get('action')} conf={score.get('confidence')} {'[VPS]' if ok and ok_detail else ''}")
            n+=1
        for tcp, raw in no_coverage_pairs:
            sym = str(raw.get("symbol") or tcp.replace("/", ""))
            reason = str(raw.get("reason") or "instrument_absent_tc_coverage")
            ok = push_no_coverage(tcp, sym, reason)
            print(f"{sym}: NO_COVERAGE ({reason}){' [VPS]' if ok else ''}")
            no_coverage.append(sym)
            n += 1
        if recognia_pairs:
            n_ref=[n]
            fetch_recognia(pg, cap.get("rec_sid"), recognia_pairs, n_ref, failures, no_coverage)
            n=n_ref[0]
        failures=sorted(set(failures))
        no_coverage=sorted(set(no_coverage))
        status=(
            f"asof={dt.datetime.now(dt.timezone.utc).isoformat()}|ok={n}|expected={len(PAIRS)}"
            f"|complete={1 if n==len(PAIRS) else 0}|failed={','.join(failures)}"
            f"|no_coverage={','.join(no_coverage)}"
            f"|max_published_h={MAX_PUBLISHED_HOURS:g}|source=tc_fetch_pw"
        )
        try:
            os.makedirs(LOGS_DIR, exist_ok=True)
            tmp=os.path.join(LOGS_DIR,"tc_fetch_status.txt.tmp")
            with open(tmp,"w",encoding="utf-8") as f:
                f.write(status)
            os.replace(tmp,os.path.join(LOGS_DIR,"tc_fetch_status.txt"))
        except Exception as e:
            print("[tc_fetch] statut local:",error_kind(e))
        push_file("TC_FETCH_STATUS.txt",status)
        ctx.close()
        print(f"[tc_fetch] FINI {dt.datetime.now():%H:%M} — {n}/{len(PAIRS)} instruments; echecs={','.join(failures) or '-'}.")

if __name__=="__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("[tc_fetch] interrompu")
        sys.exit(130)
    except Exception as exc:
        print(f"[tc_fetch] FATAL {error_kind(exc)}")
        sys.exit(1)
