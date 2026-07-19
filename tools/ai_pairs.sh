#!/bin/bash
# ai_pairs.sh - IA MUSCLEE PAR PAIRE (remplace le multiplicateur global unique). Pour CHAQUE paire, DeepSeek
# evalue le contexte propre (news des 2 devises + jour) et sort un facteur de TAILLE specifique : 0.4 (danger) /
# 0.7 (incertain) / 1.0 (calme) / 1.3 (tres favorable -> on mise PLUS). Ecrit AI_RISK_<PAIRE>.txt (l'EA le lit
# par paire) + un resume Telegram. L'IA AGIT (taille reelle), elle ne decore pas. A lancer en cron toutes les 3h.
set +e
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env
. "$DIR/market_guard.sh" 2>/dev/null || . /opt/mt5-monitor/market_guard.sh 2>/dev/null || true
export FRED_KEY DEEPSEEK_KEY AI_MODEL 2>/dev/null   # FIX : sans export, le python inline (enfant) ne voit pas FRED_KEY -> "FRED indisponible"
DATE=$(date -u +%Y-%m-%d)
PAIR_MODEL="${AI_PAIRS_MODEL:-deepseek-chat}"
CAL_CACHE="${CAL_CACHE_DIR:-/opt/mt5-monitor/cache}"
AI_PAIRS_LIST="${AI_PAIRS_LIST:-EURUSD USDJPY GBPUSD USDCHF AUDUSD USDCAD NZDUSD XAUUSD BTCUSD ETHUSD}"
if command -v market_guard_filter_pairs >/dev/null 2>&1; then
  FILTERED_PAIRS="$(market_guard_filter_pairs $AI_PAIRS_LIST)"
  if [ -z "$FILTERED_PAIRS" ]; then
    echo "[ai_pairs $DATE] SKIP_MARKET_CLOSED $(market_guard_reason)"
    exit 0
  fi
  if [ "$FILTERED_PAIRS" != "$AI_PAIRS_LIST" ]; then
    echo "[ai_pairs $DATE] MARKET_CLOSED crypto_only=$FILTERED_PAIRS"
    AI_PAIRS_LIST="$FILTERED_PAIRS"
  fi
fi
mkdir -p "$CAL_CACHE" 2>/dev/null
curl -s --max-time 20 "https://nfs.faireconomy.media/ff_calendar_thisweek.json" > /tmp/aipairs.json.tmp 2>/dev/null
if python3 - /tmp/aipairs.json.tmp <<'PY' >/dev/null 2>&1
import json,sys
d=json.load(open(sys.argv[1]))
raise SystemExit(0 if isinstance(d,list) else 1)
PY
then
  mv /tmp/aipairs.json.tmp /tmp/aipairs.json
  cp /tmp/aipairs.json "$CAL_CACHE/ff_calendar_thisweek.json" 2>/dev/null
elif [ -s "$CAL_CACHE/ff_calendar_thisweek.json" ]; then
  cp "$CAL_CACHE/ff_calendar_thisweek.json" /tmp/aipairs.json
else
  mv /tmp/aipairs.json.tmp /tmp/aipairs.json 2>/dev/null || true
fi
# ETAT DU COMPTE : l'IA VOIT desormais les trades (P&L, drawdown, serie recente)
PGC="${PG_CONTAINER:-trading-pg-db-1}"
SESS=$(cat /opt/mt5-monitor/ai_session_start 2>/dev/null || echo '2000-01-01')   # ARDOISE PROPRE : l'IA ne compte que les trades depuis le top-up (ignore les vieilles pertes)
STATE=$(docker exec "$PGC" psql -U trading -d trading -tA -c "SELECT 'net '||round(coalesce(sum(profit),0)::numeric,2)||' USD sur '||count(*)||' trades, '||count(*) FILTER(WHERE profit>0)||' gagnes' FROM forward_trades WHERE reason='CLOSE' AND ingest_at >= '$SESS';" 2>/dev/null)
DDNOW=$(docker exec "$PGC" psql -U trading -d trading -tA -c "WITH c AS (SELECT id,sum(profit) OVER (ORDER BY id) eq FROM forward_trades WHERE reason='CLOSE' AND ingest_at >= '$SESS'), m AS (SELECT eq,max(eq) OVER (ORDER BY id) pk FROM c) SELECT coalesce(round(max(CASE WHEN pk>0 THEN (pk-eq)/(1000+pk)*100 ELSE 0 END),1),0) FROM m;" 2>/dev/null)
RECENT=$(docker exec "$PGC" psql -U trading -d trading -tA -c "SELECT string_agg(CASE WHEN profit>0 THEN 'G' ELSE 'P' END,'') FROM (SELECT profit FROM forward_trades WHERE reason='CLOSE' AND ingest_at >= '$SESS' ORDER BY id DESC LIMIT 6) t;" 2>/dev/null)
[ -z "$STATE" ] && STATE="aucun trade ferme"
CT=metatrader-5-umed-mt5-1
CF="/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
symbol_key() {
  printf '%s' "$1" | sed -E 's/^([A-Z0-9]+).*/\1/'
}
# stress marche DUR (VIX peur / spread credit HY) - calcule une fois, donne a l'IA pour chaque paire
FREDCTX=$(python3 - <<'PY' 2>/dev/null
import os,json,urllib.request
k=os.environ.get("FRED_KEY","")
def f(s):
    try:
        u="https://api.stlouisfed.org/fred/series/observations?series_id=%s&api_key=%s&file_type=json&sort_order=desc&limit=1"%(s,k)
        return [o["value"] for o in json.load(urllib.request.urlopen(u,timeout=10))["observations"] if o["value"]!="."][0]
    except Exception: return "?"
print(("VIX=%s spread_credit_HY=%s%%"%(f("VIXCLS"),f("BAMLH0A0HYM2"))) if k else "FRED indisponible")
PY
)
SUMMARY=""
for p in $AI_PAIRS_LIST; do
  key=$(symbol_key "$p")
  case "$key" in
    XAU*|XAG*|BTC*|ETH*) c1=USD; c2=ZZZ;;
    ??????) c1=${key:0:3}; c2=${key:3:3};;
    *) c1=USD; c2=ZZZ;;
  esac
  HIGH=$(python3 - "$c1" "$c2" <<'PY' 2>/dev/null
import json,sys,datetime as dt
c1,c2=sys.argv[1],sys.argv[2]; now=dt.datetime.now(dt.timezone.utc)
try:
    d=json.load(open("/tmp/aipairs.json")); ev=[]
    for e in d:
        if e.get("impact")!="High" or e.get("country") not in (c1,c2): continue
        try:
            t=dt.datetime.fromisoformat(str(e.get("date","")))
            if t.tzinfo is None: t=t.replace(tzinfo=dt.timezone.utc)
        except Exception: continue
        mins=(t-now).total_seconds()/60
        if -60 <= mins <= 360:   # PROSPECTIF : de 1h passée à 6h à venir (ignore les news déjà digérées)
            ev.append(f"{e.get('country')}:{e.get('title','')[:34]}")
    print(" ; ".join(ev[:4]) if ev else "aucune annonce majeure imminente")
except Exception: print("calendrier indispo")
PY
)
  TCINFO=$(docker exec "$CT" bash -lc "f=\"$CF/AI_TC_${key}.txt\"; d=\"$CF/AI_TC_DETAIL_${key}.txt\"; if [ ! -f \"\$f\" ]; then echo 'MISSING|NA'; else age=\$(( \$(date +%s) - \$(stat -c %Y \"\$f\" 2>/dev/null || echo 0) )); v=\$(tr -d '\r\n ' < \"\$f\"); status=FRESH; [ \"\$age\" -gt 21600 ] && status=STALE; [ ! -f \"\$d\" ] && status=DETAIL_MISSING; if [ -f \"\$d\" ] && grep -qi 'freshness=old\|freshness=stale' \"\$d\"; then status=OLD_PUBLICATION; fi; echo \"\$status|\${v:-NA}\"; fi" 2>/dev/null)
  TCSTATUS=${TCINFO%%|*}; TCBIAS=${TCINFO#*|}
  [ -z "$TCSTATUS" ] && TCSTATUS="MISSING"
  [ -z "$TCBIAS" ] && TCBIAS="NA"
  TCDETAIL=$(docker exec "$CT" bash -lc "d=\"$CF/AI_TC_DETAIL_${key}.txt\"; [ -f \"\$d\" ] && tr '|' '\n' < \"\$d\" | grep -E '^(score_action|score_confidence|score_reason|rr|assessment|trend)=' | tr '\n' '; ' || true" 2>/dev/null)
  [ -z "$TCDETAIL" ] && TCDETAIL="detail indisponible"
  SYS="Tu es un gestionnaire de RISQUE par paire pour un EA mecanique. Tu ne predis jamais la direction et tu ne crees jamais un signal. Tu ajustes uniquement la TAILLE du lot via un facteur. Reponds EXACTEMENT 'nombre|raison'. nombre est entre 0.3 et 1.3. Tu peux monter au-dessus de 1.0 seulement si toutes les conditions sont presentes: aucune news HIGH proche, stress FRED calme, compte stable ou gagnant, drawdown faible, et Trading Central non contradictoire ou neutre. Si une donnee externe est absente, perimee, contradictoire, ou si le compte est en perte/serie de pertes, reduis ou reste a 1.0. Le biais Trading Central est un contexte de risque, pas une autorisation de trade. raison=phrase courte en francais citant le facteur dominant."
  USR="Paire $key (devises $c1 et $c2), $DATE. Annonces HIGH imminentes: $HIGH. Stress marche (FRED): $FREDCTX. Trading Central: statut $TCSTATUS, biais lu par l'EA [-1 baissier, +1 haussier, NA absent]: $TCBIAS. Detail scoring TC: $TCDETAIL. ETAT DU COMPTE: $STATE, drawdown $DDNOW%, 6 derniers trades (recent->ancien): $RECENT (G=gain,P=perte). Donne le facteur de taille [0.3-1.3] et la raison."
  BODY=$(python3 -c "import json,sys; print(json.dumps({'model':sys.argv[3],'temperature':0,'max_tokens':360,'messages':[{'role':'system','content':sys.argv[1]},{'role':'user','content':sys.argv[2]}]}))" "$SYS" "$USR" "$PAIR_MODEL")
  RESP=$(curl -s --max-time 120 https://api.deepseek.com/chat/completions -H "Authorization: Bearer $DEEPSEEK_KEY" -H "Content-Type: application/json" -d "$BODY" 2>/dev/null)
  CONTENT=$(echo "$RESP" | python3 -c "import json,sys
try: print(json.load(sys.stdin)['choices'][0]['message']['content'])
except Exception: print('')" 2>/dev/null)
  MULT=$(printf '%s' "$CONTENT" | grep -oE '0?\.[0-9]+|1\.[0-9]+' | awk '{v=$1+0; if(v>=0.3&&v<=1.3) last=v} END{if(last!="")print last}')
  RAISON=$(printf '%s' "$CONTENT" | tr '\n' ' ' | grep -oE '[^|]+$' | sed 's/^ *//' | cut -c1-120)
  [ -z "$MULT" ] && { MULT=1.0; RAISON="${RAISON:-IA indispo}"; }
  MULT=$(python3 -c "v=float('$MULT'); print('%.2f'%(0.3 if v<0.3 else (1.3 if v>1.3 else v)))" 2>/dev/null || echo 1.0)
  if { [ "$TCSTATUS" != "FRESH" ] || printf '%s\n%s' "$HIGH" "$FREDCTX" | grep -Eqi 'indispo|indisponible|\\?'; } && python3 -c "import sys; sys.exit(0 if float('$MULT')>1.0 else 1)" 2>/dev/null; then
    MULT=1.00
    RAISON="plafonne a 1.0: donnee externe absente/perimee"
  fi
  [ -z "$RAISON" ] && RAISON="contexte calme"
  SAFE_RAISON=$(printf '%s' "$RAISON" | tr -d "'\r\n")
  docker exec "$CT" bash -lc "tmp=\"$CF/AI_RISK_${key}.txt.tmp\"; printf '%s\n' '$MULT' > \"\$tmp\" && mv \"\$tmp\" \"$CF/AI_RISK_${key}.txt\"; tmp=\"$CF/AIWHY_${key}.txt.tmp\"; printf '%s\n' '$SAFE_RAISON' > \"\$tmp\" && mv \"\$tmp\" \"$CF/AIWHY_${key}.txt\"" 2>/dev/null
  ic=$([ "$MULT" = "0.4" ] && echo 🔴 || ([ "$MULT" = "1.3" ] && echo 🟢 || ([ "$MULT" = "0.7" ] && echo 🟡 || echo ⚪)))
  SUMMARY="$SUMMARY
$ic <b>$key</b> ×$MULT — ${RAISON}"
done
# fallback global = moyenne simple (pour les EA qui n'ont pas de fichier paire)
tg(){
  local token="${TELEGRAM_BOT_TOKEN:-${TELEGRAM_TOKEN:-}}" chats="${TELEGRAM_CHAT_ID:-${TELEGRAM_CHAT:-}}" chat
  if [ -z "$token" ] || [ -z "$chats" ]; then return 0; fi
  for chat in $(printf '%s' "$chats" | tr ',;' '  '); do
    [ -z "$chat" ] && continue
    curl -s "https://api.telegram.org/bot$token/sendMessage" -d chat_id="$chat" -d parse_mode=HTML --data-urlencode "text=$1" >/dev/null 2>&1
  done
}
# (récap Telegram par paire supprimé à la demande de l'user — l'IA agit toujours via les fichiers AI_RISK_*.txt)
echo "[ai_pairs $DATE] per-pair ecrit model=$PAIR_MODEL (sans recap telegram)"
