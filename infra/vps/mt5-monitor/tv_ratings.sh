#!/bin/bash
# tv_ratings.sh — Flux "equivalent TC" VPS-NATIF (2026-07-15, demande utilisateur :
# "reprendre les recherches, adopter des choses jamais essayees pour avoir TC ou
# equivalents sur le VPS").
# Source : notes techniques TradingView (scanner.tradingview.com, endpoint public,
# sans authentification, accessible depuis IP datacenter — teste 200 OK le 14/07 ;
# TC direct = 403 Cloudflare depuis le VPS, on ne contourne pas).
# Echelle Recommend.All : [-1;+1] (>=0.5 strong buy, 0.1..0.5 buy, +/-0.1 neutre,
# -0.5..-0.1 sell, <=-0.5 strong sell) — meme esprit que le biais TC.
# MESURE SEULE : insertion en base (table tv_ratings), AUCUN fichier AI_TC_* ecrit
# (ne JAMAIS melanger les sources TC/TV — le proces TC en cours doit rester pur).
# Cron : 1x/heure a :58 (snapshot juste avant la cloture H1 -> joignable au signal).
set -u
LOG=/opt/mt5-monitor/tv_ratings.log
[ -f /opt/mt5-monitor/monitor.env ] && . /opt/mt5-monitor/monitor.env
PGC() { docker exec trading-pg-db-1 psql -U trading -d trading -X -A -t -c "$1" 2>>"$LOG"; }

# symbole MT5 (suffixe m) -> symbole TradingView (teste un par un le 14/07)
declare -A TV=(
  [EURUSDm]="OANDA:EURUSD"  [GBPUSDm]="OANDA:GBPUSD"  [USDJPYm]="OANDA:USDJPY"
  [USDCHFm]="OANDA:USDCHF"  [USDCADm]="OANDA:USDCAD"  [AUDUSDm]="OANDA:AUDUSD"
  [NZDUSDm]="OANDA:NZDUSD"  [XAUUSDm]="OANDA:XAUUSD"  [XAGUSDm]="TVC:SILVER"
  [BTCUSDm]="COINBASE:BTCUSD" [ETHUSDm]="COINBASE:ETHUSD"
)

n=0
for sym in "${!TV[@]}"; do
  tvs="${TV[$sym]}"
  enc="${tvs/:/%3A}"
  body=$(curl -s --max-time 12 "https://scanner.tradingview.com/symbol?symbol=${enc}&fields=Recommend.All%7C60,Recommend.All%7C240,Recommend.All&no_404=true" || true)
  [ -z "$body" ] || [ "$body" = "null" ] && { echo "[$(date -u +%FT%TZ)] $sym: reponse vide" >> "$LOG"; continue; }
  vals=$(python3 - "$body" <<'PYEOF'
import json, sys
try:
    d = json.loads(sys.argv[1])
    def f(k):
        v = d.get(k)
        return "NULL" if v is None else f"{float(v):.4f}"
    print(f("Recommend.All|60"), f("Recommend.All|240"), f("Recommend.All"))
except Exception:
    print("ERR")
PYEOF
)
  [ "$vals" = "ERR" ] && { echo "[$(date -u +%FT%TZ)] $sym: parse err: $body" >> "$LOG"; continue; }
  read -r h1 h4 d1 <<< "$vals"
  PGC "INSERT INTO tv_ratings(symbol, tv_symbol, rec_h1, rec_h4, rec_d) VALUES ('$sym','$tvs',$h1,$h4,$d1);" >/dev/null
  # 15/07 (decision utilisateur "les faire partie de l'orchestre") : pont EA — ecrit la note
  # H1 dans les Common Files du conteneur MT5 (AI_TV_<SYM>.txt, meme mecanique que AI_TC_*,
  # source distincte JAMAIS melangee aux fichiers TC). L'EA v2.16 la lit pour la 2e porte.
  if [ "$h1" != "NULLV" ] && [ "$h1" != "NULL" ]; then
    key="${sym%m}"
    printf '%s' "$h1" | docker exec -i metatrader-5-umed-mt5-1 sh -c "cat > '/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files/AI_TV_${key}.txt.tmp' && mv '/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files/AI_TV_${key}.txt.tmp' '/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files/AI_TV_${key}.txt'" 2>>"$LOG"
  fi
  n=$((n+1))
done
echo "[$(date -u +%FT%TZ)] $n/11 symboles inseres" >> "$LOG"

# --- Sentiment retail crypto (2026-07-15, jamais essaye) : ratio comptes long/short
# Binance Futures, endpoint PUBLIC (teste OK depuis le VPS ; Myfxbook/DailyFX = 403,
# non contournes). MESURE SEULE — table crypto_ls, interpretation au verdict, pas avant.
for pair in "BTCUSDm:BTCUSDT" "ETHUSDm:ETHUSDT"; do
  sym="${pair%%:*}"; bsym="${pair##*:}"
  body=$(curl -s --max-time 12 "https://fapi.binance.com/futures/data/globalLongShortAccountRatio?symbol=${bsym}&period=1h&limit=1" || true)
  vals=$(python3 - "$body" <<'PYEOF'
import json, sys
try:
    d = json.loads(sys.argv[1])[0]
    print(f"{float(d['longAccount']):.4f} {float(d['longShortRatio']):.4f}")
except Exception:
    print("ERR")
PYEOF
)
  [ "$vals" = "ERR" ] && { echo "[$(date -u +%FT%TZ)] $sym: binance L/S err" >> "$LOG"; continue; }
  read -r lacc lsr <<< "$vals"
  PGC "INSERT INTO crypto_ls(symbol, long_account, ls_ratio) VALUES ('$sym',$lacc,$lsr);" >/dev/null
done

# --- Titres news forex Finnhub (2026-07-15, cle FINNHUB_KEY dans monitor.env) : seul flux
# UTILE du tier gratuit (quote forex + indicateurs techniques = premium, VERIFIE). Alimente
# le futur role "contexte LLM 1x/jour" (roadmap phase 3) — MESURE/COLLECTE seule, dedup par id.
if [ -n "${FINNHUB_KEY:-}" ]; then
  curl -s --max-time 15 "https://finnhub.io/api/v1/news?category=forex&token=${FINNHUB_KEY}" -o /tmp/fh_news.json || true
  nfh=$(python3 - <<'PYEOF'
import json, subprocess
try:
    items = json.load(open("/tmp/fh_news.json"))
except Exception:
    print(0); raise SystemExit
rows = []
for it in items[:60]:
    try:
        hid = int(it["id"]); ts = int(it["datetime"])
        h = (it.get("headline") or "").replace("'", " ")[:300]
        src = (it.get("source") or "")[:60].replace("'", " ")
        rows.append(f"({hid}, to_timestamp({ts}), 'forex', '{h}', '{src}')")
    except Exception:
        continue
if rows:
    sql = "INSERT INTO fh_news(id, dt, category, headline, source) VALUES " + ",".join(rows) + " ON CONFLICT (id) DO NOTHING;"
    subprocess.run(["docker","exec","trading-pg-db-1","psql","-U","trading","-d","trading","-X","-q","-c",sql], capture_output=True)
print(len(rows))
PYEOF
)
  echo "[$(date -u +%FT%TZ)] finnhub news: $nfh titres traites" >> "$LOG"
fi
