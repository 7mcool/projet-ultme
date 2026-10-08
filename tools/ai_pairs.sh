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
AI_PAIRS_LIST="${AI_PAIRS_LIST:-EURUSD USDJPY GBPUSD USDCHF AUDUSD USDCAD NZDUSD XAUUSD BTCUSD ETHUSD USOIL UKOIL XNGUSD XPTUSD}"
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
# ETAT DU COMPTE : lire le ledger OMNI ACTUEL, pas l'ancienne table forward_trades.
PGC="${PG_CONTAINER:-trading-pg-db-1}"
SESS=$(cat /opt/mt5-monitor/ai_session_start 2>/dev/null || echo '2000-01-01')   # ARDOISE PROPRE : l'IA ne compte que les trades depuis le top-up (ignore les vieilles pertes)
STATE=$(docker exec "$PGC" psql -U trading -d trading -tA -c "SELECT 'net '||round(coalesce(sum(profit),0)::numeric,2)||' USD sur '||count(*)||' trades, '||count(*) FILTER(WHERE result_r>0)||' gagnes' FROM omni_trades WHERE status='CLOSED' AND closed_at >= '$SESS';" 2>/dev/null)
RECENT=$(docker exec "$PGC" psql -U trading -d trading -tA -c "SELECT string_agg(CASE WHEN result_r>0 THEN 'G' ELSE 'P' END,'') FROM (SELECT result_r FROM omni_trades WHERE status='CLOSED' AND result_r IS NOT NULL AND closed_at >= '$SESS' ORDER BY closed_at DESC LIMIT 6) t;" 2>/dev/null)
[ -z "$STATE" ] && STATE="aucun trade ferme"
CT=metatrader-5-umed-mt5-1
CF="/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
ACCOUNT=$(docker exec "$CT" sh -c "cat '$CF/ACCT.txt' 2>/dev/null" 2>/dev/null | cut -c1-900)
[ -z "$ACCOUNT" ] && ACCOUNT="etat compte indisponible"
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
    XAU*|XAG*|XPT*|BTC*|ETH*|USOIL*|UKOIL*|XNGUSD*) c1=USD; c2=ZZZ;;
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
  TCINFO=$(docker exec "$CT" bash -lc "f=\"$CF/AI_TC_${key}.txt\"; d=\"$CF/AI_TC_DETAIL_${key}.txt\"; if [ ! -f \"\$f\" ]; then echo 'MISSING|NA'; else age=\$(( \$(date +%s) - \$(stat -c %Y \"\$f\" 2>/dev/null || echo 0) )); v=\$(tr -d '\r\n ' < \"\$f\"); status=FRESH; [ \"\$age\" -gt 21600 ] && status=STALE; [ ! -f \"\$d\" ] && status=DETAIL_MISSING; if [ -f \"\$d\" ] && grep -qi 'freshness=old\|freshness=stale' \"\$d\"; then status=OLD_PUBLICATION; fi; if [ -f \"\$d\" ] && grep -qi 'freshness=no_coverage\|score_action=NO_COVERAGE' \"\$d\"; then status=NO_COVERAGE; fi; echo \"\$status|\${v:-NA}\"; fi" 2>/dev/null)
  TCSTATUS=${TCINFO%%|*}; TCBIAS=${TCINFO#*|}
  [ -z "$TCSTATUS" ] && TCSTATUS="MISSING"
  [ -z "$TCBIAS" ] && TCBIAS="NA"
  TCDETAIL=$(docker exec "$CT" bash -lc "d=\"$CF/AI_TC_DETAIL_${key}.txt\"; [ -f \"\$d\" ] && tr '|' '\n' < \"\$d\" | grep -E '^(score_action|score_confidence|score_reason|rr|assessment|trend)=' | tr '\n' '; ' || true" 2>/dev/null)
  [ -z "$TCDETAIL" ] && TCDETAIL="detail indisponible"
  TVINFO=$(docker exec "$CT" bash -lc "f=\"$CF/AI_TV_${key}.txt\"; if [ ! -f \"\$f\" ]; then echo 'MISSING|NA'; else age=\$(( \$(date +%s) - \$(stat -c %Y \"\$f\" 2>/dev/null || echo 0) )); v=\$(tr -d '\r\n ' < \"\$f\"); status=FRESH; [ \"\$age\" -gt 21600 ] && status=STALE; echo \"\$status|\${v:-NA}\"; fi" 2>/dev/null)
  TVSTATUS=${TVINFO%%|*}; TVBIAS=${TVINFO#*|}
  [ -z "$TVSTATUS" ] && TVSTATUS="MISSING"
  [ -z "$TVBIAS" ] && TVBIAS="NA"
  EVIDENCE=$(docker exec "$PGC" psql -U trading -d trading -tA -c "SELECT 'shadow resolu paire: n='||count(*)||', gains='||count(*) FILTER(WHERE result_r>0)||', R moyen='||coalesce(round(avg(result_r)::numeric,3)::text,'NA')||', PF='||coalesce(round((sum(result_r) FILTER(WHERE result_r>0)/nullif(abs(sum(result_r) FILTER(WHERE result_r<0)),0))::numeric,3)::text,'NA') FROM omni_setups WHERE symbol='${key}m' AND result_r IS NOT NULL AND coalesce(resolved_at,updated_at)>=now()-interval '90 days';" 2>/dev/null)
  [ -z "$EVIDENCE" ] && EVIDENCE="historique shadow indisponible"
  SYS="Tu es l'analyste contextuel SHADOW d'un EA mecanique. Tu ne passes jamais d'ordre et tu ne remplaces pas le signal technique OMNI. Tu dois exploiter toutes les preuves fournies sans inventer les donnees manquantes. Reponds uniquement avec un objet JSON valide contenant: risk_factor (0.3 a 1.3), directional_bias (-1 a 1, observation seulement), market_regime (TREND_UP,TREND_DOWN,RANGE,HIGH_VOL,LOW_LIQUIDITY,UNCERTAIN), pair_priority (0 a 100), confidence (0 a 100, confiance dans l'analyse et non probabilite de gain), data_quality (COMPLETE,PARTIAL,INSUFFICIENT), action (FAVOR,NEUTRAL,REDUCE,AVOID,WAIT), thesis, opposite_case, invalidation, monitor_next, history_assessment. risk_factor peut depasser 1.0 uniquement si aucune news HIGH n'est proche, FRED est calme, le compte est stable, le drawdown est faible, les donnees sont fraiches et TC n'est pas contradictoire. Une source absente ou perimee interdit seulement l'amplification; elle n'interdit pas l'analyse ni une reduction. Le biais et la priorite sont faits pour etre mesures en shadow, jamais pour ouvrir seuls un trade. Explique les limites d'un petit echantillon."
  USR="Paire $key (devises $c1 et $c2), $DATE. Annonces HIGH imminentes: $HIGH. Stress marche (FRED): $FREDCTX. Trading Central: statut $TCSTATUS, biais [-1 baissier,+1 haussier,NA absent]: $TCBIAS. Detail TC: $TCDETAIL. TradingView H1: statut $TVSTATUS, note [-1 vente,+1 achat,NA absent]: $TVBIAS. RESULTATS MESURES: $EVIDENCE. TRADES REELS OMNI: $STATE; 6 derniers (recent vers ancien): $RECENT. ETAT LIVE DU COMPTE: $ACCOUNT. Produis l'analyse JSON demandee, concise, en francais."
  BODY=$(python3 -c "import json,sys; print(json.dumps({'model':sys.argv[3],'temperature':0,'max_tokens':750,'messages':[{'role':'system','content':sys.argv[1]},{'role':'user','content':sys.argv[2]}]}))" "$SYS" "$USR" "$PAIR_MODEL")
  RESP=$(curl -s --max-time 120 https://api.deepseek.com/chat/completions -H "Authorization: Bearer $DEEPSEEK_KEY" -H "Content-Type: application/json" -d "$BODY" 2>/dev/null)
  CONTEXT=$(printf '%s' "$RESP" | python3 -c '
import datetime as dt, json, re, sys
symbol = sys.argv[1]
def clip(value, lo, hi, default):
    try: return max(lo, min(hi, float(value)))
    except (TypeError, ValueError): return default
def text(value, limit=360):
    return " ".join(str(value or "").split())[:limit]
raw = {}
status = "ERROR"
try:
    envelope = json.load(sys.stdin)
    content = envelope["choices"][0]["message"]["content"].strip()
    content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content, flags=re.I)
    start, end = content.find("{"), content.rfind("}")
    raw = json.loads(content[start:end + 1])
    status = "OK"
except Exception:
    raw = {}
regime = str(raw.get("market_regime") or "UNCERTAIN").upper()
if regime not in {"TREND_UP","TREND_DOWN","RANGE","HIGH_VOL","LOW_LIQUIDITY","UNCERTAIN"}:
    regime = "UNCERTAIN"
action = str(raw.get("action") or "WAIT").upper()
if action not in {"FAVOR","NEUTRAL","REDUCE","AVOID","WAIT"}:
    action = "WAIT"
quality = str(raw.get("data_quality") or "INSUFFICIENT").upper()
if quality not in {"COMPLETE","PARTIAL","INSUFFICIENT"}:
    quality = "INSUFFICIENT"
out = {
    "schema": 1,
    "asof": dt.datetime.now(dt.timezone.utc).isoformat(),
    "symbol": symbol,
    "analysis_status": status,
    "risk_factor_proposed": clip(raw.get("risk_factor"), 0.3, 1.3, 1.0),
    "directional_bias_shadow": clip(raw.get("directional_bias"), -1.0, 1.0, 0.0),
    "market_regime": regime,
    "pair_priority_shadow": round(clip(raw.get("pair_priority"), 0, 100, 0)),
    "confidence_shadow": round(clip(raw.get("confidence"), 0, 100, 0)),
    "data_quality": quality,
    "action_shadow": action,
    "thesis": text(raw.get("thesis") or "Analyse IA indisponible"),
    "opposite_case": text(raw.get("opposite_case")),
    "invalidation": text(raw.get("invalidation")),
    "monitor_next": text(raw.get("monitor_next")),
    "history_assessment": text(raw.get("history_assessment")),
}
print(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
' "$key")
  MULT=$(python3 -c "import json,sys; print('%.2f'%json.loads(sys.argv[1])['risk_factor_proposed'])" "$CONTEXT" 2>/dev/null || echo 1.00)
  RAISON=$(python3 -c "import json,sys; print(json.loads(sys.argv[1]).get('thesis') or 'Analyse IA indisponible')" "$CONTEXT" 2>/dev/null | cut -c1-300)
  DATA_GUARD=""
  [ "$TCSTATUS" != "FRESH" ] && DATA_GUARD="TC_${TCSTATUS}"
  [ "$TVSTATUS" != "FRESH" ] && DATA_GUARD="${DATA_GUARD:+$DATA_GUARD,}TV_${TVSTATUS}"
  if printf '%s\n%s' "$HIGH" "$FREDCTX" | grep -Eqi 'indispo|indisponible|\\?'; then
    DATA_GUARD="${DATA_GUARD:+$DATA_GUARD,}EXTERNAL_DATA_MISSING"
  fi
  if [ -n "$DATA_GUARD" ] && python3 -c "import sys; sys.exit(0 if float('$MULT')>1.0 else 1)" 2>/dev/null; then
    MULT=1.00
  fi
  [ -z "$RAISON" ] && RAISON="contexte calme"
  CONTEXT=$(python3 -c '
import json,sys
d=json.loads(sys.argv[1]); effective=float(sys.argv[2]); guard=sys.argv[3]
d["risk_factor_effective"]=effective
d["amplification_applied"]=bool(effective>1.0 and not guard)
d["risk_guard"]=guard or "NONE"
print(json.dumps(d,ensure_ascii=False,separators=(",",":")))
' "$CONTEXT" "$MULT" "$DATA_GUARD")
  SAFE_RAISON=$(printf '%s' "$RAISON" | tr -d "'\r\n")
  CONTEXT_B64=$(printf '%s' "$CONTEXT" | base64 -w0)
  docker exec "$CT" bash -lc "tmp=\"$CF/AI_RISK_${key}.txt.tmp\"; printf '%s\n' '$MULT' > \"\$tmp\" && mv \"\$tmp\" \"$CF/AI_RISK_${key}.txt\"; tmp=\"$CF/AIWHY_${key}.txt.tmp\"; printf '%s\n' '$SAFE_RAISON' > \"\$tmp\" && mv \"\$tmp\" \"$CF/AIWHY_${key}.txt\"; tmp=\"$CF/AI_CONTEXT_${key}.json.tmp\"; printf '%s' '$CONTEXT_B64' | base64 -d > \"\$tmp\" && mv \"\$tmp\" \"$CF/AI_CONTEXT_${key}.json\"" 2>/dev/null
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
