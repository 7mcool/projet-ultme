#!/bin/bash
# monitor.sh - Journaux MT5 (lecture seule) -> trading-pg + alertes Telegram langage simple ($/pips/points, duree,
# solde, gain total, pire baisse) + CALENDRIER NEWS (tag near-news) + IA DeepSeek EN OBSERVATION (avis+note+risque+raison,
# n'agit JAMAIS). Idempotent. Cron /5 min. Secrets: monitor.env.
set +e
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env"
. "$DIR/market_guard.sh" 2>/dev/null || . /opt/mt5-monitor/market_guard.sh 2>/dev/null || true
COMMON="/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
AI_MODEL="${AI_MODEL:-deepseek-chat}"
CAL=/tmp/ff_calendar.json

PG() { docker exec -i "$PG_CONTAINER" psql -U trading -d trading -tA -F'|' "$@"; }
PGC() { docker exec "$PG_CONTAINER" psql -U trading -d trading -tA -F'|' "$@"; }
sql_escape() { printf '%s' "$1" | sed "s/'/''/g"; }
sql_int_or_null() {
  local v
  v=$(printf '%s' "$1" | tr -cd '0-9')
  if [ -n "$v" ]; then printf '%s' "$v"; else printf 'NULL'; fi
}
html_sanitize() {
  python3 -c 'import html,sys
s=html.escape(sys.stdin.read(), quote=False)
for t in ("b","/b","i","/i","code","/code"):
    s=s.replace("&lt;"+t+"&gt;","<"+t+">")
print(s,end="")' 2>/dev/null || cat
}
tg() {
  local token="${TELEGRAM_BOT_TOKEN:-${TELEGRAM_TOKEN:-}}" chats="${TELEGRAM_CHAT_ID:-${TELEGRAM_CHAT:-}}" chat out rc msg
  if [ -z "$token" ] || [ -z "$chats" ]; then
    echo "[telegram] disabled: missing token/chat" >&2
    return 0
  fi
  msg="$(printf '%s' "$1" | html_sanitize)"
  for chat in $(printf '%s' "$chats" | tr ',;' '  '); do
    [ -z "$chat" ] && continue
    out=$(curl -sS --max-time 15 --retry 2 "https://api.telegram.org/bot$token/sendMessage" -d chat_id="$chat" -d parse_mode=HTML --data-urlencode "text=$msg" 2>&1)
    rc=$?
    if [ $rc -ne 0 ] || printf '%s' "$out" | grep -q '"ok":false'; then
      echo "[telegram] send failed chat=$chat rc=$rc: $out" >&2; printf "%s
" "$msg" > /tmp/tg_failed_last.txt
    fi
  done
  return 0
}
fmtdate() { printf '%s' "$1" | awk '{split($1,d,"."); printf "%s/%s/%s a %s", d[3],d[2],d[1],$2}'; }
durh() { local a b s h; a=$(date -u -d "$(printf '%s' "$1"|sed 's/\./-/g')" +%s 2>/dev/null); b=$(date -u -d "$(printf '%s' "$2"|sed 's/\./-/g')" +%s 2>/dev/null);
  { [ -z "$a" ] || [ -z "$b" ]; } && { echo "?"; return; }; s=$((b-a)); h=$((s/3600)); if [ "$h" -lt 24 ]; then echo "${h} h"; else echo "$((h/24)) j $((h%24)) h"; fi; }
symbol_key() {
  printf '%s' "$1" | sed -E 's/^([A-Z0-9]+).*/\1/'
}

# --- Solde reel du compte (Correction #3, 17/07) : fini le depot fictif 1000$ ---
# Lit le dernier solde reel logue par l'EA (ligne ...ACCOUNT|... bal=XXXX) dans les logs MT5 (UTF-16LE),
# avec cache 15 min. Repli : REAL_START_DEPOSIT (defaut 10000) + resultat cumule reel si lecture impossible.
REAL_BAL_CACHE="${REAL_BAL_CACHE:-/tmp/mt5_real_balance}"
account_balance() {
  local c="$1" b now ts today yday
  now=$(date +%s)
  if [ -f "$REAL_BAL_CACHE" ]; then
    ts=$(stat -c %Y "$REAL_BAL_CACHE" 2>/dev/null || echo 0)
    if [ $((now-ts)) -lt 900 ]; then cat "$REAL_BAL_CACHE"; return; fi
  fi
  today=$(date -u +%Y%m%d); yday=$(date -u -d 'yesterday' +%Y%m%d 2>/dev/null)
  b=$(docker exec "$c" bash -c "base='/config/.wine/drive_c/Program Files/MetaTrader 5/MQL5/logs'; for d in $today $yday; do v=\$(iconv -f UTF-16LE -t UTF-8 \"\$base/\$d.log\" 2>/dev/null | grep -a ACCOUNT | grep -aoE 'bal=[0-9.]+' | tail -1 | sed 's/bal=//'); if [ -n \"\$v\" ]; then printf '%s' \"\$v\"; break; fi; done" 2>/dev/null)
  if [ -z "$b" ]; then
    b=$(PGC -c "SELECT round(${REAL_START_DEPOSIT:-10000} + coalesce(sum(profit) FILTER (WHERE reason='CLOSE'),0),2) FROM forward_trades;" 2>/dev/null)
  fi
  [ -n "$b" ] && printf '%s' "$b" > "$REAL_BAL_CACHE"
  printf '%s' "$b"
}

# --- Traduction du contexte technique brut en francais simple (Correction #3 : zero jargon) ---
humanize_ctx() {
  python3 - "$1" <<'PY' 2>/dev/null || printf '%s' "contexte technique standard"
import sys,re
ctx=sys.argv[1] if len(sys.argv)>1 else ""
d={}
for m in re.finditer(r'([A-Za-z_]+)=([^\s|]+)', ctx):
    d.setdefault(m.group(1), m.group(2))
tmap={'BAISSIER':'baissière','HAUSSIER':'haussière','DOWN':'baissière','UP':'haussière','FLAT':'neutre','NEUTRE':'neutre','RANGE':'sans direction'}
parts=[]
tr=d.get('tendance') or d.get('htf_bias')
if tr: parts.append("tendance de fond "+tmap.get(tr.upper(),tr.lower()))
try:
    a=float(d.get('ADX','')); parts.append("mouvement "+("fort" if a>=25 else "faible"))
except: pass
try:
    r=float(d.get('RSI','')); parts.append("momentum "+("acheteur" if r>=55 else "vendeur" if r<=45 else "équilibré"))
except: pass
tct=(d.get('TCtrend') or '').lower()
if 'bear' in tct: parts.append("Trading Central baissier")
elif 'bull' in tct: parts.append("Trading Central haussier")
out=", ".join(parts)
print(out[0].upper()+out[1:] if out else "contexte technique standard")
PY
}

# --- Classement du flux Telegram (2026-07-07, demande utilisateur) ---
# La MESURE en base continue pour TOUT ; on ne retire du feed que les familles
# condamnees par des proces concordants banc H4 + banc M15 + live (defaut : SCALP).
# Les hypotheses encore en proces ne sont PAS retirees, seulement taguees.
#   FEED_SUPPRESS_FAMILIES (monitor.env) : familles a masquer, defaut "SCALP".
# Sorties : FEED_SKIP=0|1, FEED_FAM, FEED_HEAD (prefixe du titre Telegram).
feed_grade() {
  local dir="$1" ctx="$2" f bias tcb bias_ok="" tc_ok=""
  FEED_SKIP=0; FEED_HEAD=""; FEED_FAM=""
  FEED_FAM=$(printf '%s' "$ctx" | grep -o 'setup_family=[A-Z_]*' | head -1 | cut -d= -f2)
  for f in ${FEED_SUPPRESS_FAMILIES:-SCALP}; do
    if [ -n "$FEED_FAM" ] && [ "$FEED_FAM" = "$f" ]; then FEED_SKIP=1; return; fi
  done
  bias=$(printf '%s' "$ctx" | grep -o 'htf_bias=[A-Z]*' | head -1 | cut -d= -f2)
  tcb=$(printf '%s' "$ctx" | grep -o 'tc_bias=-\{0,1\}[0-9.]*' | head -1 | cut -d= -f2)
  case "$bias:$dir" in
    UP:BUY|DOWN:SELL) bias_ok=1 ;;
    UP:SELL|DOWN:BUY) bias_ok=0 ;;
  esac
  if [ -n "$tcb" ] && awk -v b="$tcb" 'BEGIN{exit !(b>=0.5 || b<=-0.5)}'; then
    if awk -v b="$tcb" -v d="$dir" 'BEGIN{exit !((b>0 && d=="BUY") || (b<0 && d=="SELL"))}'; then tc_ok=1; else tc_ok=0; fi
  fi
  if [ "$tc_ok" = "1" ] && [ "$bias_ok" = "1" ]; then FEED_HEAD="⭐⭐ PREMIUM — TC + biais H4 alignes
"
  elif [ "$tc_ok" = "1" ]; then FEED_HEAD="⭐ TC ALIGNE
"
  elif [ "$tc_ok" = "0" ] && [ "$bias_ok" = "0" ]; then FEED_HEAD="⚠️⚠️ TC CONTRA + CONTRE-BIAIS H4 (en proces)
"
  elif [ "$tc_ok" = "0" ]; then FEED_HEAD="⚠️ TC CONTRA (en proces)
"
  elif [ "$bias_ok" = "0" ]; then FEED_HEAD="⚠️ CONTRE-BIAIS H4 (en proces)
"
  fi
  # FEED_QUIET=1 (2026-07-14, demande utilisateur "reduis les notifs Telegram") :
  # seuls les signaux TC alignes (etoiles) passent sur Telegram ; le reste est
  # masque du flux (FEED_SKIP=2) — la mesure DB et l avis IA continuent sur tout.
  if [ "${FEED_QUIET:-0}" = "1" ] && [ "$tc_ok" != "1" ]; then FEED_SKIP=2; fi
}

# Calendrier news : tague un signal "NEWS|events" (grosse annonce High proche +-90min) ou "CALME|"
news_status() {
  local sym="$1" dt="$2" key c1 c2
  key="$(symbol_key "$sym")"
  case "$key" in
    XAU*|XAG*|BTC*|ETH*) c1=USD; c2=ZZZ;;
    ??????) c1=${key:0:3}; c2=${key:3:3};;
    *) c1=USD; c2=ZZZ;;
  esac
  if command -v market_guard_should_call_ai_for_symbol >/dev/null 2>&1 && ! market_guard_should_call_ai_for_symbol "$sym"; then
    echo "MARCHE_FERME|calendrier non appele hors horaires Forex"
    return
  fi
  if [ ! -f "$CAL" ] || [ $(( $(date +%s) - $(stat -c %Y "$CAL" 2>/dev/null || echo 0) )) -gt 3600 ]; then
    curl -s --max-time 15 "https://nfs.faireconomy.media/ff_calendar_thisweek.json" > "$CAL.tmp" 2>/dev/null && mv "$CAL.tmp" "$CAL"
  fi
  python3 - "$CAL" "$dt" "$c1" "$c2" <<'PY' 2>/dev/null || echo "?|"
import sys,json,datetime
cal,dt,c1,c2=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4]
try: sig=datetime.datetime.strptime(dt,"%Y.%m.%d %H:%M")
except: print("?|"); sys.exit()
try: ev=json.load(open(cal))
except: print("?|"); sys.exit()
hits=[]
for e in ev:
  if e.get("impact")!="High" or e.get("country") not in (c1,c2): continue
  try:
    t=datetime.datetime.fromisoformat(e["date"]); tu=t.astimezone(datetime.timezone.utc).replace(tzinfo=None)
  except: continue
  if abs((tu-sig).total_seconds())<=5400: hits.append(e.get("country","")+":"+(e.get("title","")[:28]).replace("|","/"))
print(("NEWS|"+"; ".join(hits[:2])) if hits else "CALME|")
PY
}

external_snapshot() {
  local container="$1" sym="$2" key
  key="$(symbol_key "$sym")"
  docker exec "$container" python3 - "$COMMON" "$key" <<'PY' 2>/dev/null
import os, sys, time
cf, key = sys.argv[1], sys.argv[2]

def read(name):
    path = os.path.join(cf, name)
    if not os.path.exists(path):
        return None, None
    age = int(time.time() - os.path.getmtime(path))
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read().strip(), age

def parse_detail(txt):
    out = {}
    for part in (txt or "").split("|"):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k] = v
    return out

detail, _ = read(f"AI_TC_DETAIL_{key}.txt")
bias, _ = read(f"AI_TC_{key}.txt")
if detail:
    d = parse_detail(detail)
    print("TC : {fresh}, biais {bias}, score {action} ({conf}/100), RR {rr}, avis {assess}, publication {pub}. Raison : {reason}".format(
        fresh=d.get("freshness", "?"),
        bias=bias or d.get("bias", "?"),
        action=d.get("score_action") or "?",
        conf=d.get("score_confidence") or "?",
        rr=d.get("rr") or "?",
        assess=d.get("assessment") or "?",
        pub=d.get("published_local_gmt1") or d.get("published") or "?",
        reason=d.get("score_reason") or "-"
    ))
else:
    print(f"TC : absent pour {key}")

risk, _ = read(f"AI_RISK_{key}.txt")
why, _ = read(f"AIWHY_{key}.txt")
print(f"IA paire : multiplicateur {risk or 'absent'}" + (f" - {why[:150]}" if why else ""))
macro, mage = read("AI_MACRO.txt")
news, nage = read("AI_NEWS.txt")
print(f"Macro : {macro or 'absent'}" + (f" (age {mage}s)" if mage is not None else ""))
print(f"News global : {news or 'absent'}" + (f" (age {nage}s)" if nage is not None else ""))
PY
}

no_signal_notice_reason() {
  local scope="$1" sym="$2" news_flag="$3" ctx="$4" spread="$5" key mode reason tc_required spread_min cooldown state_dir slug state_file now last
  mode="${TELEGRAM_NOTIFY_NO_SIGNAL_MODE:-important}"
  case "$mode" in
    0|off|OFF|false|FALSE|none|NONE) return 1 ;;
    all|ALL) reason="surveillance complete activee" ;;
    *)
      key="$(symbol_key "$sym")"
      tc_required="${TELEGRAM_NO_SIGNAL_TC_REQUIRED:-XAUUSD EURUSD USDJPY GBPUSD USDCHF AUDUSD USDCAD NZDUSD}"
      spread_min="${TELEGRAM_NO_SIGNAL_SPREAD_MIN_POINTS:-0}"
      if [ "$news_flag" = "NEWS" ]; then
        reason="news importante proche"
      elif printf '%s' "$ctx" | grep -Eq 'AI_(MISSING|STALE|INVALID)|NEWS_(MISSING|STALE|INVALID)|MACRO_(MISSING|STALE|INVALID)|TC_(STALE|INVALID|DETAIL_MISSING|DETAIL_EMPTY)'; then
        reason="donnee externe absente, perimee ou invalide"
      elif printf '%s' "$ctx" | grep -q 'TC_MISSING' && case " $tc_required " in *" $key "*) true;; *) false;; esac; then
        reason="Trading Central attendu mais absent"
      elif printf '%s' "$ctx" | grep -Eq 'TCscore=STRONG|TCconf=(8[0-9]|9[0-9]|100)'; then
        reason="Trading Central tres fort, mais OMNI ne valide pas encore de setup"
      elif [ -z "$ctx" ]; then
        reason="contexte OMNI absent dans le CSV"
      elif [ "$spread_min" != "0" ] && awk -v s="$spread" -v m="$spread_min" 'BEGIN{exit !((s+0)>=(m+0))}'; then
        reason="spread eleve"
      elif [ "${TELEGRAM_NO_SIGNAL_HEARTBEAT:-0}" = "1" ]; then
        reason="rappel de sante shadow"
      else
        return 1
      fi
      ;;
  esac
  cooldown="${TELEGRAM_NO_SIGNAL_COOLDOWN_MIN:-360}"
  state_dir="${TELEGRAM_NO_SIGNAL_STATE_DIR:-/tmp/mt5-nosignal}"
  mkdir -p "$state_dir" 2>/dev/null || true
  slug="$(printf '%s' "${scope}_${sym}_${reason}" | tr -c 'A-Za-z0-9_.-' '_')"
  state_file="$state_dir/$slug.last"
  now="$(date +%s)"
  last="$(cat "$state_file" 2>/dev/null || echo 0)"
  if [ "$cooldown" != "0" ] && [ $((now-last)) -lt $((cooldown*60)) ]; then
    return 1
  fi
  printf '%s\n' "$now" > "$state_file" 2>/dev/null || true
  printf '%s' "$reason"
}

# IA DeepSeek en OBSERVATION : "AVIS|NOTE|RISQUE|RAISON" (n'agit jamais)
ai_verdict() {
  local ctx="$1" sym="${2:-}" resp body
  if command -v market_guard_should_call_ai_for_symbol >/dev/null 2>&1 && ! market_guard_should_call_ai_for_symbol "$sym"; then
    echo "IA_REPORTEE||Marche Forex ferme|Appel DeepSeek non lance hors horaires Forex"
    return
  fi
  [ -z "${DEEPSEEK_KEY:-}" ] && { echo "IA_INDISPONIBLE||Cle DeepSeek absente|Avis IA non calcule"; return; }
  body=$(python3 - "$AI_MODEL" "$ctx" <<'PY'
import json,sys
model=sys.argv[1]
ctx=sys.argv[2]
system=("Tu es un auditeur de risque post-signal pour un EA MT5. "
        "Tu n'ouvres pas de trade et tu ne promets jamais un gain. "
        "Tu controles la coherence du setup: sens, stop, objectif, spread, session, news, contexte EA, "
        "modules externes manquants/perimes et risque de volatilite. "
        "Reponds en JSON strict avec exactement ces champs: avis, note, risque, raison. "
        "avis doit etre ACCEPTE, REFUSE ou ATTENDRE; note est un entier 0 a 10; "
        "risque et raison doivent etre courts, en francais.")
payload={"model":model,"temperature":0,"max_tokens":260,
         "messages":[{"role":"system","content":system},{"role":"user","content":ctx}]}
print(json.dumps(payload,ensure_ascii=False))
PY
)
  resp=$(curl -s --max-time 45 https://api.deepseek.com/chat/completions -H "Content-Type: application/json" -H "Authorization: Bearer $DEEPSEEK_KEY" -d "$body" 2>/dev/null)
  printf '%s' "$resp" | python3 -c $'import sys,json,re\ntry:\n r=json.load(sys.stdin)\n if "error" in r:\n  msg=str(r["error"].get("message","erreur API"))[:140].replace("|","/").replace("\\n"," ")\n  print("IA_INDISPONIBLE||Erreur API DeepSeek|"+msg); raise SystemExit\n m=r["choices"][0]["message"]\n c=(m.get("content") or "").strip()\n if not c and m.get("reasoning_content"):\n  print("IA_INDISPONIBLE||Reponse finale vide|Le modele a raisonne mais na pas fourni de JSON final"); raise SystemExit\n if c.startswith("```"):\n  c=re.sub(r"^```(?:json)?\\s*|\\s*```$","",c,flags=re.I|re.S).strip()\n start,end=c.find("{"),c.rfind("}")\n d=json.loads(c[start:end+1] if start>=0 and end>=start else c)\n f=lambda k:str(d.get(k,"")).replace("|","/").replace("\\n"," ")\n avis=f("avis") or "IA_INDISPONIBLE"\n print(avis+"|"+f("note")+"|"+f("risque")[:90]+"|"+f("raison")[:170])\nexcept SystemExit:\n pass\nexcept Exception:\n print("IA_INDISPONIBLE||JSON IA illisible|DeepSeek na pas retourne les champs attendus")' 2>/dev/null || echo "IA_INDISPONIBLE||Erreur parse IA|Avis IA non calcule"
}

process() {
  local container="$1" journal="$2" ea="$3" data tsv newrows
  docker inspect -f '{{.State.Running}}' "$container" 2>/dev/null | grep -q true || {
    [ "${MONITOR_VERBOSE_SKIPS:-0}" = "1" ] && echo "skip: $container down"
    return
  }
  data=$(docker exec "$container" bash -c "iconv -f UTF-16LE -t UTF-8 \"$COMMON/$journal\" 2>/dev/null" | tr -d '\r\000')
  [ -z "$data" ] && return
  # PANNE DU 20/07 14:20 (trouvee le 21/07) : le journal contient des lignes ABIMEES — deux ecritures
  # de l'EA entrelacees (ex. « 0.0000 » colle a « 2026.07.20 14:17 » dans exit_price). Une SEULE de
  # ces lignes faisait echouer le COPY ENTIER, donc plus aucune ligne n'entrait : forward_trades gelee
  # pendant 21 h, et le bilan Telegram annoncait « 0 trade » — un faux « tout est calme ».
  # Ici : on exige NF==17 et on VALIDE chaque colonne numerique avant d'envoyer. Une ligne abimee est
  # ecartee et COMPTEE (jamais avalee en silence) ; les 344 000 lignes saines passent.
  tsv=$(printf '%s\n' "$data" | awk -F';' -v ea="$ea" 'BEGIN{OFS="\t"; bad=0}
    function num(v){ return (v=="" || v ~ /^-?[0-9]+(\.[0-9]+)?$/) }
    function nz(v){ return (v=="") ? "\\N" : v }
    NF==17 && ($13 ~ /^ENTER/ || $13=="CLOSE" || $13 ~ /^BLOCK_/ || $13 ~ /^OBS_/ || $13 ~ /^DIAG_/ || $13=="NO_SIGNAL" || $13 ~ /^(SPREAD_TOO_HIGH|LOT_OR_MARGIN|REGIME_PAUSE|NO_TICK|INVALID_|GLOBAL_SL_HALT)/) {
      if (!(num($6) && num($7) && num($8) && num($9) && num($10) && num($11) && num($12) && num($15) && num($16))) { bad++; next }
      h=$1"|"$2"|"$13"|"$8"|"$15"|"$16
      print h,ea,$1,$2,$3,$4,$5,$13,$14,nz($6),nz($7),nz($8),nz($9),nz($10),nz($11),nz($12),nz($15),nz($16),$17 }
    END{ if (bad>0) printf("[monitor] %s : %d ligne(s) de journal abimee(s) ecartee(s)\n", ea, bad) > "/dev/stderr" }')
  [ -z "$tsv" ] && return
  # La sortie d'erreur de psql est CAPTUREE : un COPY refuse ne doit plus passer pour un « rien de neuf ».
  local pgerr; pgerr=$(mktemp)
  newrows=$( { echo "CREATE TEMP TABLE stg(row_hash text,ea text,dt text,symbol text,tf text,session text,dir text,reason text,exit_reason text,entry numeric,sl numeric,tp numeric,lot numeric,risk_pct numeric,spread numeric,atr numeric,profit numeric,exit_price numeric,ea_context text);";
       echo "COPY stg FROM STDIN;"; printf '%s\n' "$tsv"; echo "\\.";
       echo "INSERT INTO forward_trades(row_hash,ea,dt,symbol,tf,session,dir,reason,exit_reason,entry,sl,tp,lot,risk_pct,spread,atr,profit,exit_price,ea_context) SELECT row_hash,ea,dt,symbol,tf,session,dir,reason,exit_reason,entry,sl,tp,lot,risk_pct,spread,atr,profit,exit_price,ea_context FROM stg ON CONFLICT (row_hash) DO NOTHING RETURNING reason,ea,symbol,tf,session,dir,dt,entry,sl,tp,lot,risk_pct,spread,exit_reason,profit,exit_price,ea_context;"; } | PG 2>"$pgerr" )
  if grep -q '^ERROR:' "$pgerr" 2>/dev/null; then
    INGEST_FAILED=1
    INGEST_ERROR=$(head -2 "$pgerr" | tr '\n' ' ')
    echo "[monitor] ERREUR d'ingestion ($ea) : $INGEST_ERROR" >&2
  fi
  rm -f "$pgerr"
  # psql renvoie aussi ses ETIQUETTES DE COMMANDE sur la sortie standard (« CREATE TABLE »,
  # « COPY 343999 », « INSERT 0 5 »). Elles ne sont pas des lignes de journal : sans ce filtre elles
  # entrent dans le compte et s'affichent comme des donnees — le premier message de rattrapage
  # annoncait « 1 × INSERT, 1 × CREATE, 1 × COPY » a cote des vrais motifs. On ne garde que les
  # lignes ayant la forme attendue : un MOTIF en majuscules suivi du separateur.
  newrows=$(printf '%s\n' "$newrows" | grep -E '^[A-Z][A-Z_]*\|' || true)
  [ -z "$newrows" ] && return

  # ANTI-DÉLUGE (21/07). En réparant l'ingestion gelée depuis 22 h, le rattrapage contenait
  # 312 317 lignes — dont 177 947 BLOCK_LOSS_STREAK, un type NOTIFIÉ : le script était à un
  # déploiement près d'envoyer 178 000 messages Telegram. Une reprise après panne ne doit jamais
  # pouvoir se transformer en harcèlement : au-delà du seuil, tout entre en base (la mesure est
  # intacte) mais il ne part qu'UN SEUL message de synthèse.
  local nnew; nnew=$(printf '%s\n' "$newrows" | grep -c .)
  if [ "$nnew" -gt "${MONITOR_MAX_NOTIFY:-50}" ]; then
    local resume
    resume=$(printf '%s\n' "$newrows" | cut -d'|' -f1 | sort | uniq -c | sort -rn | head -6 \
             | awk '{printf "• %s × %s\n", $1, $2}')
    tg "📥 <b>OMNI — rattrapage de mesure (${ea})</b>
<b>${nnew}</b> lignes de journal sont entrées en base d'un coup (reprise après une interruption de l'ingestion).
${resume}
Tout est enregistré et mesurable. Les messages ligne par ligne sont <b>volontairement supprimés</b> pour ce rattrapage — il y en aurait eu ${nnew}."
    echo "[monitor] rattrapage $ea : $nnew lignes ingérées, notifications ligne-à-ligne supprimées"
    return
  fi

  printf '%s\n' "$newrows" | while IFS='|' read -r reason r_ea sym tf sess dir dt entry sl tp lot risk spread exitr profit exitp ea_ctx; do
    [ -z "$reason" ] && continue
    local dts; dts=$(fmtdate "$dt")
    case "$reason" in
      ENTER_*)
        local snd bet vals slpips slpts sld tppips tppts tpd ns news_flag news_ev newstxt ctx av avis note risque raison bal today ntoday human
        if [ "$dir" = "BUY" ]; then snd="ACHAT 🔼"; bet="(on parie que le prix monte)"; else snd="VENTE 🔽"; bet="(on parie que le prix descend)"; fi
        bal=$(account_balance "$container")
        today=$(date -u +%Y.%m.%d); ntoday=$(PGC -c "SELECT count(*) FILTER (WHERE reason LIKE 'ENTER%' AND dt LIKE '$today%') FROM forward_trades;")
        # $ EXACTS via l'invariant de sizing : perte au SL = risque% x solde (valable pour TOUT instrument, FX/or/argent/crypto)
        vals=$(awk -v e="$entry" -v sl="$sl" -v tp="$tp" -v risk="$risk" -v bal="${bal:-0}" -v sym="$sym" 'BEGIN{
          ps=index(sym,"XAU")?0.1:index(sym,"XAG")?0.001:(index(sym,"BTC")||index(sym,"ETH"))?1:index(sym,"JPY")?0.01:0.0001;
          ds=e-sl; if(ds<0)ds=-ds; dd=e-tp; if(dd<0)dd=-dd; rr=(ds>0)?dd/ds:0;
          sld=(bal>0)?risk/100*bal:0; tpd=sld*rr;
          printf "%.1f %.0f %.2f %.1f %.0f %.2f", ds/ps, ds/ps*10, sld, dd/ps, dd/ps*10, tpd }')
        read slpips slpts sld tppips tppts tpd <<< "$vals"
        human=$(humanize_ctx "$ea_ctx")
        # --- NEWS ---
        ns=$(news_status "$sym" "$dt"); IFS='|' read -r news_flag news_ev <<< "$ns"
        if [ "$news_flag" = "NEWS" ]; then newstxt="⚠️ grosse annonce proche${news_ev:+ ($news_ev)}"; else newstxt="✅ tranquille (pas d'annonce majeure)"; fi
        # --- IA (avec contexte news) ---
        ctx="Signal de trading (compte demo). Paire $sym, sens $dir, prix entree $entry, stop $sl, objectif $tp, session $sess, spread $spread points, rapport risque rendement 1 pour 1. Contexte technique au signal: ${ea_ctx:-non disponible} (tendance de fond, ADX = force du mouvement, RSI = momentum). Contexte annonces economiques: $([ "$news_flag" = NEWS ] && echo "ATTENTION, grosse annonce proche, volatilite imprevisible" || echo "pas d annonce majeure proche"). La strategie a un petit edge mesure. Analyse technique + fondamentale rapide. Reponds en JSON une seule ligne avec EXACTEMENT ces champs: avis (ACCEPTE, REFUSE ou ATTENDRE), note (entier 0 a 10 = qualite du setup), risque (le risque principal en quelques mots), raison (une phrase courte en francais)."
        av=$(ai_verdict "$ctx" "$sym"); IFS='|' read -r avis note risque raison <<< "$av"
        avis="${avis//\'/}"; risque="${risque//\'/}"; raison="${raison//\'/}"
        local note_sql avis_sql risque_sql raison_sql news_sql events_sql
        note_sql=$(sql_int_or_null "$note")
        [ -z "$note_sql" ] && note_sql=NULL
        avis_sql=$(sql_escape "$avis"); risque_sql=$(sql_escape "$risque"); raison_sql=$(sql_escape "$raison")
        news_sql=$(sql_escape "$news_flag"); events_sql=$(sql_escape "$news_ev")
        [ -n "$avis_sql" ] && PGC -c "UPDATE forward_trades SET ai_verdict='$avis_sql', ai_note=$note_sql, ai_risque='$risque_sql', ai_reason='$raison_sql', news_flag='$news_sql', news_events='$events_sql' WHERE ea='$r_ea' AND symbol='$sym' AND dt='$dt' AND reason='$reason';" >/dev/null
        tg "🟢 <b>NOUVELLE POSITION — $r_ea</b>
Paire : $sym · graphique ${tf:-?} · séance $sess
Sens : <b>$snd</b> $bet
Prix d'entrée : <b>$entry</b>
🎯 Gain visé : $tp  →  +${tppips} pips (${tppts} points) ≈ <b>+${tpd} \$</b>
🛑 On coupe si ça tourne mal : $sl  →  −${slpips} pips (${slpts} points) ≈ <b>−${sld} \$</b>
Mise : $lot lot · on risque ${risk}% du compte (≈ ${sld} \$)
Pourquoi (en clair) : ${human:-—}
📰 News : $newstxt
🤖 Avis de l'assistant (info, n'agit pas) : <b>${avis:-—}</b> · note <b>${note:-?}/10</b>
   risque : ${risque:-—}${raison:+
   $raison}
💼 Compte : ${bal:-?} \$ · aujourd'hui : ${ntoday} trade(s)
🕒 $dts" ;;
      OBS_SIGNAL|DIAG_NO_ORDER|OBS_LOT_OR_MARGIN)
        local ns news_flag news_ev newstxt ctx av avis note risque raison
        ns=$(news_status "$sym" "$dt"); IFS='|' read -r news_flag news_ev <<< "$ns"
        if [ "$news_flag" = "NEWS" ]; then newstxt="annonce importante proche${news_ev:+ ($news_ev)}"; else newstxt="pas d'annonce majeure proche"; fi
        ctx="Signal SHADOW uniquement, aucun ordre envoye. EA $r_ea, paire $sym, sens $dir, entree theorique $entry, stop $sl, objectif $tp, lot theorique $lot, risque final $risk%, spread $spread points, session $sess. Contexte complet OMNI: ${ea_ctx:-non disponible}. News: $newstxt. Analyse si le plan est coherent, ce qui confirme, ce qui contredit, et le principal risque."
        av=$(ai_verdict "$ctx" "$sym"); IFS='|' read -r avis note risque raison <<< "$av"
        avis="${avis//\'/}"; risque="${risque//\'/}"; raison="${raison//\'/}"
        local note_sql avis_sql risque_sql raison_sql news_sql events_sql
        note_sql=$(sql_int_or_null "$note")
        [ -z "$note_sql" ] && note_sql=NULL
        avis_sql=$(sql_escape "$avis"); risque_sql=$(sql_escape "$risque"); raison_sql=$(sql_escape "$raison")
        news_sql=$(sql_escape "$news_flag"); events_sql=$(sql_escape "$news_ev")
        [ -n "$avis_sql" ] && PGC -c "UPDATE forward_trades SET ai_verdict='$avis_sql', ai_note=$note_sql, ai_risque='$risque_sql', ai_reason='$raison_sql', news_flag='$news_sql', news_events='$events_sql' WHERE ea='$r_ea' AND symbol='$sym' AND dt='$dt' AND reason='$reason';" >/dev/null
        feed_grade "$dir" "$ea_ctx"
        # Correction #2 (demande utilisateur 17/07) : "Signal observe" n'est PLUS envoye sur Telegram.
        # Mesure 100% conservee : INSERT forward_trades + UPDATE avis IA (ci-dessus) + digests email/HTML.
        echo "[obs] signal observe conserve en base seulement (plus d'envoi Telegram) : $sym $dir $dt ${FEED_FAM:+fam=$FEED_FAM}" ;;
      NO_SIGNAL)
        # Correction #1 (demande utilisateur 17/07) : plus de message "aucun signal" par bougie.
        # Ces lignes restent en base (forward_trades) ; un BILAN clair part 1x/jour via cron_summary.sh.
        : ;;
      OBS_*|DIAG_*|SPREAD_TOO_HIGH|LOT_OR_MARGIN|REGIME_PAUSE|NO_TICK|INVALID_*|GLOBAL_SL_HALT)
        tg "<b>ALERTE OMNI SHADOW</b>
EA : $r_ea
Paire : <b>$sym</b> · $tf · session $sess
Evenement : <b>$reason</b>
Sens : $dir
Entree/SL/TP : $entry / $sl / $tp
Lot/risk : $lot / ${risk}%
Contexte : ${ea_ctx:-non disponible}
$dts" ;;
      CLOSE)
        local em e_dt e_entry e_lot rpips rpts res why dur tot bal deposit today ntoday dd cum N win
        em=$(PGC -c "SELECT dt,entry,lot FROM forward_trades WHERE ea='$r_ea' AND symbol='$sym' AND reason LIKE 'ENTER%' AND dt <= '$dt' ORDER BY dt DESC LIMIT 1;")
        IFS='|' read -r e_dt e_entry e_lot <<< "$em"
        # pips = mouvement de prix reel entree->sortie (signe = resultat) ; le $ affiche est le profit REEL du broker
        rpips=$(awk -v ep="$exitp" -v en="$e_entry" -v pr="$profit" -v sym="$sym" 'BEGIN{
          ps=index(sym,"XAU")?0.1:index(sym,"XAG")?0.001:(index(sym,"BTC")||index(sym,"ETH"))?1:index(sym,"JPY")?0.01:0.0001;
          d=ep-en; if(d<0)d=-d; p=(ps>0)?d/ps:0; s=(pr>=0)?1:-1; printf "%.1f", s*p }')
        rpts=$(awk -v v="${rpips:-0}" 'BEGIN{printf "%.0f", v*10}')
        dur=$(durh "$e_dt" "$dt")
        if [ "$exitr" = "EXIT_TP" ]; then res="✅ GAGNÉ"; why="objectif atteint"; elif [ "$exitr" = "EXIT_SL" ]; then res="❌ PERDU"; why="sécurité touchée";
        else res=$(awk -v p="$profit" 'BEGIN{print (p>0)?"✅ GAGNÉ":((p<0)?"❌ PERDU":"➖ NUL")}'); why="position fermée"; fi
        tot=$(PGC -c "SELECT coalesce(round(sum(profit) FILTER (WHERE reason='CLOSE'),2),0) FROM forward_trades;")
        bal=$(account_balance "$container"); deposit="${REAL_START_DEPOSIT:-10000}"
        today=$(date -u +%Y.%m.%d); ntoday=$(PGC -c "SELECT count(*) FILTER (WHERE reason='CLOSE' AND dt LIKE '$today%') FROM forward_trades;")
        dd=$(PGC -c "WITH c AS (SELECT id,sum(profit) OVER (ORDER BY id) eq FROM forward_trades WHERE reason='CLOSE'), m AS (SELECT eq, max(eq) OVER (ORDER BY id) pk FROM c) SELECT coalesce(round(max(CASE WHEN ($deposit+pk)>0 THEN (pk-eq)/($deposit+pk)*100 ELSE 0 END),1),0) FROM m;")
        cum=$(PGC -c "SELECT closed,coalesce(win_pct,0) FROM v_forward_kpi WHERE ea='$r_ea' AND symbol='$sym';")
        IFS='|' read -r N win <<< "$cum"
        tg "🔴 <b>POSITION FERMÉE — $r_ea</b>
Paire : $sym
Résultat : <b>$res</b>  <b>${profit} \$</b> (${rpips} pips · ${rpts} points) · $why · durée $dur
━━━━━━━━━━━━
💼 Compte : ${bal:-?} \$ · résultat global depuis le début : ${tot} \$
📅 Aujourd'hui : ${ntoday} trade(s) · pire baisse traversée : ${dd} %
📊 $sym : ${N} trade(s) · ${win}% gagnés
🕒 $dts" ;;
      BLOCK_*)
        case "$reason" in
          BLOCK_DAILY_LOSS|BLOCK_DRAWDOWN|BLOCK_LOSS_STREAK|BLOCK_MAX_TRADES|BLOCK_EXPOSURE|BLOCK_POSITION_OPEN)
            # Gardes de RISQUE (importantes depuis l execution demo 14/07) : notifiees.
            tg "⛔ <b>SIGNAL BLOQUÉ — $r_ea</b>
$sym · garde-fou de risque <b>$reason</b> → <b>aucune position prise</b> (sécurité).
🕒 $dts" ;;
          *)
            # Blocs d ANALYSE (MTF contra, OB absent...) : masques du flux (mode silencieux).
            echo "[feed] block analyse masque du flux Telegram : $reason $sym $dt" ;;
        esac ;;
    esac
  done
}

backfill_missing_ai() {
  local rows
  rows=$(PGC -c "SELECT ea,symbol,tf,session,dir,dt,entry,sl,tp,lot,risk_pct,spread,coalesce(ea_context,''),reason FROM forward_trades WHERE ai_verdict IS NULL AND reason IN ('OBS_SIGNAL','DIAG_NO_ORDER','OBS_LOT_OR_MARGIN') AND ingest_at >= now()-interval '12 hours' ORDER BY ingest_at DESC LIMIT 20;")
  [ -z "$rows" ] && return
  printf '%s\n' "$rows" | while IFS='|' read -r r_ea sym tf sess dir dt entry sl tp lot risk spread ea_ctx reason; do
    [ -z "$reason" ] && continue
    local ns news_flag news_ev newstxt ctx av avis note risque raison note_sql avis_sql risque_sql raison_sql news_sql events_sql
    ns=$(news_status "$sym" "$dt"); IFS='|' read -r news_flag news_ev <<< "$ns"
    if [ "$news_flag" = "NEWS" ]; then newstxt="annonce importante proche${news_ev:+ ($news_ev)}"; else newstxt="pas d'annonce majeure proche"; fi
    ctx="Signal SHADOW uniquement, aucun ordre envoye. EA $r_ea, paire $sym, sens $dir, entree theorique $entry, stop $sl, objectif $tp, lot theorique $lot, risque final $risk%, spread $spread points, session $sess. Contexte complet OMNI: ${ea_ctx:-non disponible}. News: $newstxt. Analyse si le plan est coherent, ce qui confirme, ce qui contredit, et le principal risque."
    av=$(ai_verdict "$ctx" "$sym"); IFS='|' read -r avis note risque raison <<< "$av"
    avis="${avis//\'/}"; risque="${risque//\'/}"; raison="${raison//\'/}"
    note_sql=$(sql_int_or_null "$note")
    avis_sql=$(sql_escape "$avis"); risque_sql=$(sql_escape "$risque"); raison_sql=$(sql_escape "$raison")
    news_sql=$(sql_escape "$news_flag"); events_sql=$(sql_escape "$news_ev")
    [ -n "$avis_sql" ] && PGC -c "UPDATE forward_trades SET ai_verdict='$avis_sql', ai_note=$note_sql, ai_risque='$risque_sql', ai_reason='$raison_sql', news_flag='$news_sql', news_events='$events_sql' WHERE ea='$r_ea' AND symbol='$sym' AND dt='$dt' AND reason='$reason';" >/dev/null
  done
}

INGEST_FAILED=0
INGEST_ERROR=""

for j in $JOURNALS; do
  IFS=':' read -r C F L <<< "$j"
  process "$C" "$F" "$L"
done

# Rafraichit le cache du solde reel a chaque cycle (alimente le bilan quotidien de cron_summary.sh)
FIRST_C=$(printf '%s' "$JOURNALS" | awk '{print $1}' | cut -d: -f1)
[ -n "$FIRST_C" ] && account_balance "$FIRST_C" >/dev/null 2>&1

backfill_missing_ai

# NE JAMAIS ECHOUER EN SILENCE (21/07). Ce script a tourne 257 cycles en journalisant « OK » alors que
# l'ingestion etait morte : cron_notify.sh ne regarde que le code de sortie, et il valait 0. Un
# surveillant qui se tait quand il casse est pire que pas de surveillant — desormais il sort en erreur
# et le dit, une seule fois (alert_once evite le harcelement si la panne dure).
if [ "${INGEST_FAILED:-0}" = "1" ]; then
  if [ -f "$DIR/alert_lib.sh" ]; then
    # shellcheck source=/dev/null
    . "$DIR/alert_lib.sh" 2>/dev/null || true
    type alert_once >/dev/null 2>&1 && alert_once "monitor_ingest_failed" "🧮 <b>OMNI — la mesure des trades n'entre plus en base</b>
L'import du journal de l'EA a été refusé par la base : <code>${INGEST_ERROR:-erreur inconnue}</code>
Tant que ça dure, le bilan quotidien annonce « 0 trade » alors que le système travaille — c'est un faux calme.
Les trades eux-mêmes ne sont PAS affectés : c'est la mesure qui est aveugle." || true
  fi
  echo "[monitor] ingestion en echec -> sortie en erreur (le cron doit le voir)"
  exit 1
fi
type alert_clear >/dev/null 2>&1 && alert_clear "monitor_ingest_failed" "✅ <b>OMNI</b> — la mesure des trades rentre de nouveau en base."
exit 0
