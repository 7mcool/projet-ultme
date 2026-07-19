#!/bin/bash
# ai_regime.sh - L'IA MACRO EN LIVE (le "Gardien intelligent"). 1x/jour : DeepSeek lit news HIGH + stress FRED
# (VIX/credit) + facteur macro deja calcule, classe le DANGER du jour et sort un MULTIPLICATEUR DE RISQUE
# DEFENSIF [0.3-1.0]. Ecrit AI_RISK.txt (l'EA scale le lot) + Telegram + log. Ne PREDIT PAS ; il dit "danger -> reduis".
set +e
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env
. "$DIR/market_guard.sh" 2>/dev/null || . /opt/mt5-monitor/market_guard.sh 2>/dev/null || true
export FRED_KEY DEEPSEEK_KEY AI_MODEL 2>/dev/null   # FIX : sans export, le python inline (enfant) ne voit pas FRED_KEY -> "FRED indisponible"
DATE=$(date -u +%Y-%m-%d)
AI_PAIRS_LIST="${AI_PAIRS_LIST:-EURUSD USDJPY GBPUSD USDCHF AUDUSD USDCAD NZDUSD XAUUSD}"
if command -v market_guard_should_run_global >/dev/null 2>&1 && ! market_guard_should_run_global $AI_PAIRS_LIST; then
  echo "[ai_regime $DATE] SKIP_MARKET_CLOSED $(market_guard_reason)"
  exit 0
fi
# 1) news HIGH du jour (FairEconomy)
curl -s --max-time 20 "https://nfs.faireconomy.media/ff_calendar_thisweek.json" > /tmp/aical.json 2>/dev/null
HIGH=$(python3 - <<PY 2>/dev/null
import json,datetime as dt
try:
    d=json.load(open("/tmp/aical.json")); today=dt.datetime.utcnow().strftime("%Y-%m-%d")
    ev=[f"{e.get('country','')}:{e.get('title','')}" for e in d if e.get('impact','')=="High" and str(e.get('date','')).startswith(today)]
    print(" ; ".join(ev[:10]) if ev else "aucune annonce HIGH aujourd'hui")
except Exception: print("calendrier indisponible")
PY
)
# 1b) contexte DUR : stress FRED (VIX peur / spread credit HY) + facteur macro dollar deja calcule par macro_live
FREDCTX=$(python3 - <<'PY' 2>/dev/null
import os,json,urllib.request
k=os.environ.get("FRED_KEY","")
def f(s):
    try:
        u="https://api.stlouisfed.org/fred/series/observations?series_id=%s&api_key=%s&file_type=json&sort_order=desc&limit=1"%(s,k)
        return [o["value"] for o in json.load(urllib.request.urlopen(u,timeout=10))["observations"] if o["value"]!="."][0]
    except Exception: return "?"
print(("VIX=%s ; spread_credit_HY=%s%%"%(f("VIXCLS"),f("BAMLH0A0HYM2"))) if k else "FRED indisponible")
PY
)
MACRO=$(docker exec metatrader-5-umed-mt5-1 bash -lc "cat \"/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files/AI_MACRO.txt\" 2>/dev/null" | tr -d "\r\n ")
# 2) DeepSeek = analyste macro DEFENSIF -> MULT|raison
SYS="Tu es l'auditeur macro defensif d'un systeme de trading mecanique multi-paires. Tu ne predis jamais la direction et tu n'ajoutes jamais un trade. Ton seul role est de reduire ou neutraliser la taille quand le contexte macro augmente le risque: banque centrale, NFP, CPI, gaps, liquidite, VIX, credit, donnees FRED absentes ou incoherentes. Reponds uniquement au format MULT|raison. MULT est entre 0.3 et 1.0: 0.3 crise ou news majeures multiples, 0.5 danger eleve, 0.7 incertain, 0.85 prudence, 1.0 calme verifie. Si le calendrier, FRED ou le facteur macro sont absents/perimes/incoherents, ne mets pas 1.0. raison=phrase courte en francais citant le facteur dominant."
USR="Date $DATE. Annonces HIGH du jour: $HIGH. Stress de marche (FRED): $FREDCTX. Facteur macro dollar/synchro deja calcule (1=risk-on, 0.5=risk-off): ${MACRO:-NA}. Donne le multiplicateur de risque DEFENSIF du jour."
AI_MODEL="${AI_MODEL:-deepseek-reasoner}"   # PRO (raisonnement) par defaut pour ce call quotidien (1x/jour, cout negligeable) ; AI_MODEL=deepseek-chat pour le flash
AIMAXTOK=700
BODY=$(python3 -c "import json,sys; print(json.dumps({'model':sys.argv[3],'temperature':0,'max_tokens':int(sys.argv[4]),'messages':[{'role':'system','content':sys.argv[1]},{'role':'user','content':sys.argv[2]}]}))" "$SYS" "$USR" "$AI_MODEL" "$AIMAXTOK")
RESP=$(curl -s --max-time 150 https://api.deepseek.com/chat/completions -H "Authorization: Bearer $DEEPSEEK_KEY" -H "Content-Type: application/json" -d "$BODY" 2>/dev/null)
CONTENT=$(echo "$RESP" | python3 -c "import json,sys
try: print(json.load(sys.stdin)['choices'][0]['message']['content'])
except Exception: print('')" 2>/dev/null)
# parse robuste : dernier nombre plausible 0.3-1.0 ; raison = texte apres le dernier '|'
MULT=$(printf '%s' "$CONTENT" | grep -oE '0?\.[0-9]+|1\.0+' | awk '{v=$1+0; if(v>=0.3&&v<=1.0) last=v} END{if(last!="")print last}')
RAISON=$(printf '%s' "$CONTENT" | tr '\n' ' ' | grep -oE '[^|]+$' | sed 's/^ *//' | cut -c1-160)
[ -z "$MULT" ] && { MULT=0.7; RAISON="${RAISON:-IA indisponible (defaut prudent)}"; }
MULT=$(python3 -c "v=float('$MULT'); print('%.2f'%(0.3 if v<0.3 else (1.0 if v>1.0 else v)))" 2>/dev/null || echo 0.7)
REGIME=$(python3 -c "v=float('$MULT'); print('RISK_OFF' if v<0.55 else ('RISK_ON' if v>=0.9 else 'NEUTRAL'))" 2>/dev/null || echo NEUTRAL)
# 3) ecrire AI_RISK.txt dans le Common du banc umed (l'EA lit ce multiplicateur)
docker exec metatrader-5-umed-mt5-1 bash -lc "tmp=\"/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files/AI_RISK.txt.tmp\"; printf '%s\n' '$MULT' > \"\$tmp\" && mv \"\$tmp\" \"/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files/AI_RISK.txt\"" 2>/dev/null
# 4) Telegram + log
tg(){
  local token="${TELEGRAM_BOT_TOKEN:-${TELEGRAM_TOKEN:-}}" chats="${TELEGRAM_CHAT_ID:-${TELEGRAM_CHAT:-}}" chat
  if [ -z "$token" ] || [ -z "$chats" ]; then return 0; fi
  for chat in $(printf '%s' "$chats" | tr ',;' '  '); do
    [ -z "$chat" ] && continue
    curl -s "https://api.telegram.org/bot$token/sendMessage" -d chat_id="$chat" -d parse_mode=HTML --data-urlencode "text=$1" >/dev/null 2>&1
  done
}
ICON=$([ "$REGIME" = "RISK_OFF" ] && echo "🔴" || ([ "$REGIME" = "RISK_ON" ] && echo "🟢" || echo "🟡"))
tg "$ICON <b>IA Macro — $DATE</b> (<i>$AI_MODEL</i>)
Régime : <b>$REGIME</b>  ·  risque ×<b>$MULT</b>
$RAISON
FRED : $FREDCTX
News HIGH : $HIGH"
echo "[ai_regime $DATE] $REGIME mult=$MULT model=$AI_MODEL : $RAISON"
