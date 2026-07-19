#!/usr/bin/env python3
# tc_signals.py - DAEMON SIGNAUX TRADING CENTRAL (Exness "Vues techniques").
# ------------------------------------------------------------------------------
# Tourne dans le conteneur dédié tc-scraper (image Playwright officielle, Chromium inclus).
# Réutilise le PROFIL PERSISTANT /data/tc_profile (connecté une fois via tc_login.py + noVNC).
# Charge la page analystViews HEADLESS, intercepte la 1ère requête fibi (pour récupérer ses
# headers exacts), puis rejoue fibi pour chaque paire -> normalise -> biais signé [-1,+1]
# -> écrit AI_TC_<SYM>.txt dans /data (le wrapper host les copie vers le COMMON d'umed).
#
# Ancrage honnête : TC->sizing = signal-conditioning, famille mesurée nulle (AUC~0.50).
# Le seam EA est défensif + log-only-mesurable. Ce daemon ALIMENTE, il ne décide pas.
import os, sys, json, tempfile, datetime as dt, re
from tc_scoring import score_tc_record, score_fields, local_time_label, playwright_proxy, enrich_detail_fields

PROFILE_DIR   = os.environ.get("TC_PROFILE", "/data/tc_profile")
OUT_DIR       = os.environ.get("TC_OUT_DIR", "/data/out")          # AI_TC_*.txt + TC_VIEWS.jsonl (le host copie vers umed)
ANALYST_URL   = "https://my.exness.com/pa/analytics/analystViews"
FIBI_TMPL     = "https://api.tradingcentral.com/fibi/v2/trading-strategies/stream?id={id}&lang={lang}"
LANG          = os.environ.get("TC_LANG", "fr-fr")
HEADLESS      = os.environ.get("TC_HEADLESS", "1") != "0"
MAX_PUBLISHED_HOURS = float(os.environ.get("TC_MAX_PUBLISHED_HOURS", "12"))
DEFAULT_PAIRS = {
    "XAU/USD": "XAUUSD", "EUR/USD": "EURUSD", "USD/JPY": "USDJPY", "GBP/USD": "GBPUSD",
    "USD/CHF": "USDCHF", "AUD/USD": "AUDUSD", "USD/CAD": "USDCAD", "NZD/USD": "NZDUSD",
}

def load_pairs():
    raw=os.environ.get("TC_PAIRS","").strip()
    if not raw:
        return DEFAULT_PAIRS
    try:
        parsed=json.loads(raw)
        return parsed if isinstance(parsed,dict) and parsed else DEFAULT_PAIRS
    except Exception as e:
        print("[tc_signals] TC_PAIRS illisible -> liste par defaut:", e, file=sys.stderr, flush=True)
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

def log(*a): print("[tc_signals]", *a, file=sys.stderr, flush=True)
def telegram(msg):
    tok=os.environ.get("TELEGRAM_BOT_TOKEN") or os.environ.get("TELEGRAM_TOKEN","")
    chats=os.environ.get("TELEGRAM_CHAT_ID") or os.environ.get("TELEGRAM_CHAT","")
    if not tok or not chats: return
    try:
        import urllib.request, urllib.parse
        for chat in str(chats).replace(";"," ").replace(","," ").split():
            urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage",
                data=urllib.parse.urlencode({"chat_id":chat,"text":msg}).encode()), timeout=10)
    except Exception as e: log("telegram fail", e)

def parse_sse(text):
    ev={}; cur=None
    for line in text.splitlines():
        if line.startswith("event:"): cur=line[6:].strip()
        elif line.startswith("data:") and cur:
            try: ev[cur]=json.loads(line[5:].strip())
            except Exception: pass
    return ev

def payload(ev, key):
    v=ev.get(key,{}) or {}
    return v.get(key,v) if isinstance(v,dict) else {}

def normalize(tc_pair, broker_sym, ev):
    j=payload(ev,"journey"); intr=payload(ev,"intraday"); st=payload(ev,"shortTerm")
    insights=payload(ev,"insights")
    rr=(j.get("riskRewardRatio") or {})
    pub=j.get("dateTime") or intr.get("dateTime")
    ageh=published_age_hours(pub)
    return {"asof": dt.datetime.now(dt.timezone.utc).isoformat(),
        "published": pub,
        "published_local_gmt1": local_time_label(pub),
        "published_age_h": ageh,
        "freshness": "old" if ageh>MAX_PUBLISHED_HOURS else ("unknown" if ageh<0 else "fresh"),
        "tc_pair": tc_pair, "symbol": broker_sym, "symbol_key": symbol_key(broker_sym),
        "trend": (j.get("trend") or intr.get("trend") or st.get("trend") or "").lower(),
        "horizon": j.get("horizon") or intr.get("horizon") or "",
        "pivot": intr.get("pivot"),
        "support":[intr.get("support1"),intr.get("support2"),intr.get("support3")],
        "resistance":[intr.get("resistance1"),intr.get("resistance2"),intr.get("resistance3")],
        "entry_range":(j.get("recommendedStrategy") or {}).get("entryRange"),
        "targets":(j.get("recommendedStrategy") or {}).get("targetPrices"),
        "rr_value":rr.get("value"), "rr_assessment":rr.get("assessment"),
        "title":(ev.get("title",{}) or {}).get("title"),
        "short_term_trend":st.get("trend"),
        "short_term_age_h":published_age_hours(st.get("dateTime")),
        "insights_trend":insights.get("trend"),
        "mtf_analysis":payload(ev,"multiTimeFrameAnalysis")}

def bias_from(rec):
    score=score_tc_record(rec, MAX_PUBLISHED_HOURS)
    rec.update(score_fields(score))
    return round(float(score.get("bias",0.0)),3)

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

def published_age_hours(v):
    try:
        if not v: return -1.0
        s=str(v).replace("Z","+00:00")
        x=dt.datetime.fromisoformat(s)
        if x.tzinfo is None: x=x.replace(tzinfo=dt.timezone.utc)
        return max(0.0,(dt.datetime.now(dt.timezone.utc)-x.astimezone(dt.timezone.utc)).total_seconds()/3600.0)
    except Exception:
        return -1.0

def detail_line(rec):
    vals={
        "asof": rec.get("asof",""),
        "published": rec.get("published",""),
        "published_local_gmt1": rec.get("published_local_gmt1",""),
        "published_age_h": f"{rec.get('published_age_h',-1):.1f}" if rec.get("published_age_h",-1)>=0 else "",
        "freshness": rec.get("freshness",""),
        "tc_pair": rec.get("tc_pair",""),
        "symbol": rec.get("symbol",""),
        "symbol_key": rec.get("symbol_key",""),
        "bias": f"{rec.get('_bias',0.0):.3f}",
        "score_model": rec.get("score_model",""),
        "score_action": rec.get("score_action",""),
        "score_confidence": rec.get("score_confidence",""),
        "score_reason": rec.get("score_reason",""),
        "score_horizon_relation": rec.get("score_horizon_relation",""),
        "ai_score": rec.get("ai_score",""),
        "ai_reason": rec.get("ai_reason",""),
        "trend": clean_text(rec.get("trend"),20),
        "horizon": clean_text(rec.get("horizon",""),20),
        "rr": clean_text(rec.get("rr_value",""),20),
        "assessment": clean_text((rec.get("rr_assessment") or "").lower(),30),
        "pivot": clean_text(rec.get("pivot",""),30),
        "entry": fmt_nums(numbers(rec.get("entry_range"))),
        "targets": fmt_nums(numbers(rec.get("targets"))),
        "support": fmt_nums(numbers(rec.get("support") or [])),
        "resistance": fmt_nums(numbers(rec.get("resistance") or [])),
        "title": clean_text(rec.get("title"),80),
        "source": "tc_signals",
    }
    line="|".join(f"{k}={v}" for k,v in vals.items())
    # cles ADDITIVES en fin de ligne (ih_/st_/jr_/mt_, comment, tc_*, payload_keys) ;
    # les cles existantes ci-dessus restent inchangees (compat EA/ai_pairs/archive).
    for k,v in (rec.get("_extra_detail") or {}).items():
        if k not in vals:
            line += f"|{k}={v}"
    return line

def atomic_write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(path))
    with os.fdopen(fd,"w") as f: f.write(content)
    os.replace(tmp,path)

def run():
    from playwright.sync_api import sync_playwright
    captured={"headers":None}; results={}
    with sync_playwright() as p:
        ctx=p.chromium.launch_persistent_context(PROFILE_DIR, headless=HEADLESS,
              proxy=playwright_proxy(),
              args=["--no-sandbox","--disable-dev-shm-usage"])
        page=ctx.pages[0] if ctx.pages else ctx.new_page()
        def on_request(req):
            if "fibi/v2/trading-strategies/stream" in req.url and captured["headers"] is None:
                captured["headers"]=req.headers
        page.on("request", on_request)
        page.goto(ANALYST_URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(9000)
        if not captured["headers"]:
            log("aucun appel fibi capté (session Exness expirée ?) -> relancer tc_login.py")
            telegram("⚠️ tc_signals: pas d'appel fibi (session Exness à rafraîchir via tc_login).")
            ctx.close(); return {}
        hdrs=dict(captured["headers"]); hdrs.pop("content-length",None)
        for tc_pair,raw in PAIRS.items():
            broker, tc_id = pair_spec(tc_pair, raw)
            try:
                url=FIBI_TMPL.format(id=tc_id, lang=LANG)
                resp=ctx.request.get(url, headers=hdrs, timeout=25000)
                if resp.status!=200: log(f"{tc_pair}: fibi {resp.status}"); continue
                ev=parse_sse(resp.text())
                rec=normalize(tc_pair,broker,ev); rec["_bias"]=bias_from(rec)
                rec["_extra_detail"]=enrich_detail_fields(ev)  # cles additives detail (apres scoring: n'influence pas le score)
                results[broker]=rec
            except Exception as e: log(f"{tc_pair}: {e}")
        ctx.close()
    return results

def main():
    try: results=run()
    except Exception as e: log("FATAL",e); telegram(f"⚠️ tc_signals FATAL: {str(e)[:120]}"); sys.exit(1)
    if not results:
        log("0 signal -> rien ecrit (EA neutralise via AIStaleGuard).")
        sys.exit(2)
    os.makedirs(OUT_DIR, exist_ok=True)
    for sym,rec in results.items():
        key=symbol_key(sym)
        atomic_write(os.path.join(OUT_DIR,f"AI_TC_{key}.txt"), f"{rec['_bias']:.3f}")
        atomic_write(os.path.join(OUT_DIR,f"AI_TC_DETAIL_{key}.txt"), detail_line(rec))
        try:
            with open(os.path.join(OUT_DIR,"TC_VIEWS.jsonl"),"a",encoding="utf-8") as f: f.write(json.dumps(rec)+"\n")
        except Exception as e: log("archive fail",e)
        log(f"{sym}: trend={rec['trend']} rr={rec.get('rr_assessment')} pivot={rec.get('pivot')} -> bias={rec['_bias']:+.3f}")
    log(f"OK {len(results)} paires -> {OUT_DIR}")

if __name__=="__main__": main()
