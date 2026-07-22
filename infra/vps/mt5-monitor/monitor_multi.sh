#!/bin/bash
# monitor_multi.sh - MULTI-COMPTE. Lecture seule des journaux MT5 de TOUS les conteneurs/comptes
# -> trading-pg (forward_trades + colonne account) + Telegram a CHAQUE trade (ENTER/CLOSE) AVEC
# le compte source + news + IA DeepSeek en observation. Idempotent (row_hash inclut le compte +
# dedup ON CONFLICT). Cron /5 min. Secrets: monitor.env.
#
# PREREQUIS : appliquer infra/vps/trading-pg/migrate_multi_account.sql (colonne account + vues).
#
# CONFIG (monitor.env) : JOURNALS_MULTI liste un flux par ligne (ou separe par des espaces)
#   "account|container|journal|ea_label"
# Exemple dans monitor.env :
#   JOURNALS_MULTI="
#   live-8haa|metatrader-5-8haa-mt5-1|EA_CHOCH_journal.csv|CHOCH
#   live-8haa|metatrader-5-8haa-mt5-1|EA_AG_journal.csv|AGT
#   test-umed|metatrader-5-umed-mt5-1|EA_CHOCH_journal.csv|CHOCH
#   "
# Retro-compat : si JOURNALS_MULTI est vide, on retombe sur l'ancien JOURNALS (mono-compte,
#   account='live-8haa' par defaut via DEFAULT_ACCOUNT).
set +e
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env"
. "$DIR/market_guard.sh" 2>/dev/null || . /opt/mt5-monitor/market_guard.sh 2>/dev/null || true
COMMON="/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
AI_MODEL="${AI_MODEL:-deepseek-chat}"
DEFAULT_ACCOUNT="${DEFAULT_ACCOUNT:-live-8haa}"
DEFAULT_DEPOSIT="${DEFAULT_DEPOSIT:-1000}"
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
      echo "[telegram] send failed chat=$chat rc=$rc: $out" >&2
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

# Depart d'un compte (table account_meta), fallback DEFAULT_DEPOSIT.
deposit_of() {
  local acct="$1" d
  d=$(PGC -c "SELECT coalesce(deposit::text,'') FROM account_meta WHERE account='$acct';")
  [ -z "$d" ] && d="$DEFAULT_DEPOSIT"
  printf '%s' "$d"
}
# Libelle humain d'un compte, fallback = account brut.
label_of() {
  local acct="$1" l
  l=$(PGC -c "SELECT coalesce(label,'') FROM account_meta WHERE account='$acct';")
  [ -z "$l" ] && l="$acct"
  printf '%s' "$l"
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
system=("Tu es un auditeur de risque post-signal pour un EA MT5 multi-compte. "
        "Tu n'ouvres pas de trade et tu ne promets jamais un gain. "
        "Tu controles la coherence du setup: compte, sens, stop, objectif, spread, session, news, contexte EA, "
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

# process ACCOUNT CONTAINER JOURNAL EA_LABEL
# - tag chaque ligne avec l'account
# - row_hash inclut l'account (anti-collision multi-compte)
# - balance / DD / KPI calcules PAR COMPTE
process() {
  local account="$1" container="$2" journal="$3" ea="$4" data tsv newrows deposit acctlabel
  # Conteneur down / journal absent : on n'echoue pas, on passe au suivant (comptes volatils).
  docker inspect -f '{{.State.Running}}' "$container" 2>/dev/null | grep -q true || {
    [ "${MONITOR_VERBOSE_SKIPS:-0}" = "1" ] && echo "skip: $container down"
    return
  }
  data=$(docker exec "$container" bash -c "iconv -f UTF-16LE -t UTF-8 \"$COMMON/$journal\" 2>/dev/null" | tr -d '\r\000')
  [ -z "$data" ] && return
  deposit=$(deposit_of "$account"); acctlabel=$(label_of "$account")

  # row_hash = account|dt|reason|symbol|profit|exit_price  -> unique PAR COMPTE.
  tsv=$(printf '%s\n' "$data" | awk -F';' -v ea="$ea" -v acct="$account" 'BEGIN{OFS="\t"}
    $13 ~ /^ENTER/ || $13=="CLOSE" || $13 ~ /^BLOCK_/ || $13 ~ /^OBS_/ || $13 ~ /^DIAG_/ || $13=="NO_SIGNAL" || $13 ~ /^(SPREAD_TOO_HIGH|LOT_OR_MARGIN|REGIME_PAUSE|NO_TICK|INVALID_|GLOBAL_SL_HALT)/ {
      h=acct"|"$1"|"$2"|"$13"|"$8"|"$15"|"$16; print h,acct,ea,$1,$2,$3,$4,$5,$13,$14,$6,$7,$8,$9,$10,$11,$12,$15,$16,$17 }')
  [ -z "$tsv" ] && return

  newrows=$( { echo "CREATE TEMP TABLE stg(row_hash text,account text,ea text,dt text,symbol text,tf text,session text,dir text,reason text,exit_reason text,entry numeric,sl numeric,tp numeric,lot numeric,risk_pct numeric,spread numeric,atr numeric,profit numeric,exit_price numeric,ea_context text);";
       echo "COPY stg FROM STDIN;"; printf '%s\n' "$tsv"; echo "\\.";
       echo "INSERT INTO forward_trades(row_hash,account,ea,dt,symbol,tf,session,dir,reason,exit_reason,entry,sl,tp,lot,risk_pct,spread,atr,profit,exit_price,ea_context) SELECT row_hash,account,ea,dt,symbol,tf,session,dir,reason,exit_reason,entry,sl,tp,lot,risk_pct,spread,atr,profit,exit_price,ea_context FROM stg ON CONFLICT (row_hash) DO NOTHING RETURNING reason,account,ea,symbol,tf,session,dir,dt,entry,sl,tp,lot,risk_pct,spread,atr,exit_reason,profit,exit_price,ea_context;"; } | PG )
  [ -z "$newrows" ] && return

  # atr ajouté au RETURNING + au read (corrigé 21/07) : le message NO_SIGNAL affichait
  # « ATR : ${atr} » mais la variable n'était JAMAIS assignée → toujours vide.
  printf '%s\n' "$newrows" | while IFS='|' read -r reason r_acct r_ea sym tf sess dir dt entry sl tp lot risk spread atr exitr profit exitp ea_ctx; do
    [ -z "$reason" ] && continue
    local dts; dts=$(fmtdate "$dt")
    # En-tete compte commun a tous les messages -> l'utilisateur sait TOUJOURS quel compte.
    local acthdr; acthdr="🏦 Compte : <b>$acctlabel</b>"
    case "$reason" in
      ENTER_*)
        local snd bet vals slpips slpts sld tppips tppts tpd ns news_flag news_ev newstxt ctx av avis note risque raison
        if [ "$dir" = "BUY" ]; then snd="ACHAT 🔼"; bet="(on parie que le prix monte)"; else snd="VENTE 🔽"; bet="(on parie que le prix descend)"; fi
        vals=$(awk -v e="$entry" -v sl="$sl" -v tp="$tp" -v lot="$lot" -v sym="$sym" 'BEGIN{
          ps=(index(sym,"XAU"))?0.1:((index(sym,"JPY"))?0.01:0.0001); pv=(index(sym,"JPY"))?(1000/e):10;
          ds=e-sl; if(ds<0)ds=-ds; dt2=e-tp; if(dt2<0)dt2=-dt2;
          printf "%.1f %.0f %.2f %.1f %.0f %.2f", ds/ps, ds/ps*10, ds/ps*lot*pv, dt2/ps, dt2/ps*10, dt2/ps*lot*pv }')
        read slpips slpts sld tppips tppts tpd <<< "$vals"
        ns=$(news_status "$sym" "$dt"); IFS='|' read -r news_flag news_ev <<< "$ns"
        if [ "$news_flag" = "NEWS" ]; then newstxt="⚠️ grosse annonce proche${news_ev:+ ($news_ev)}"; else newstxt="✅ tranquille (pas d'annonce majeure)"; fi
        ctx="Signal de trading (compte $acctlabel). Paire $sym, sens $dir, prix entree $entry, stop $sl, objectif $tp, session $sess, spread $spread points, rapport risque rendement 1 pour 1. Contexte technique au signal: ${ea_ctx:-non disponible} (tendance de fond, ADX = force du mouvement, RSI = momentum). Contexte annonces economiques: $([ "$news_flag" = NEWS ] && echo "ATTENTION, grosse annonce proche, volatilite imprevisible" || echo "pas d annonce majeure proche"). La strategie a un petit edge mesure. Analyse technique + fondamentale rapide. Reponds en JSON une seule ligne avec EXACTEMENT ces champs: avis (ACCEPTE, REFUSE ou ATTENDRE), note (entier 0 a 10 = qualite du setup), risque (le risque principal en quelques mots), raison (une phrase courte en francais)."
        av=$(ai_verdict "$ctx" "$sym"); IFS='|' read -r avis note risque raison <<< "$av"
        avis="${avis//\'/}"; risque="${risque//\'/}"; raison="${raison//\'/}"
        local note_sql avis_sql risque_sql raison_sql news_sql events_sql
        note_sql=$(sql_int_or_null "$note")
        [ -z "$note_sql" ] && note_sql=NULL
        avis_sql=$(sql_escape "$avis"); risque_sql=$(sql_escape "$risque"); raison_sql=$(sql_escape "$raison")
        news_sql=$(sql_escape "$news_flag"); events_sql=$(sql_escape "$news_ev")
        [ -n "$avis_sql" ] && PGC -c "UPDATE forward_trades SET ai_verdict='$avis_sql', ai_note=$note_sql, ai_risque='$risque_sql', ai_reason='$raison_sql', news_flag='$news_sql', news_events='$events_sql' WHERE account='$r_acct' AND ea='$r_ea' AND symbol='$sym' AND dt='$dt' AND reason='$reason';" >/dev/null
        tg "🟢 <b>NOUVELLE POSITION — $r_ea</b>
$acthdr
Paire : $sym · graphique ${tf:-?} · séance $sess
Sens : <b>$snd</b> $bet
Prix d'entrée : <b>$entry</b>
🎯 Objectif (gain visé) : $tp
   +${tppips} pips (${tppts} points) ≈ <b>+${tpd} \$</b>
🛑 Sécurité (on coupe si ça tourne) : $sl
   −${slpips} pips (${slpts} points) ≈ <b>−${sld} \$</b>
Taille : $lot lot · on risque ${risk}% (≈ ${sld} \$)
📈 Technique : ${ea_ctx:-—}
📰 News : $newstxt
🤖 Avis IA (observation, n'agit pas) : <b>${avis:-—}</b> · note <b>${note:-?}/10</b>
   risque : ${risque:-—}
   ${raison}
🕒 $dts" ;;
      OBS_SIGNAL|DIAG_NO_ORDER)
        local ns news_flag news_ev newstxt ctx av avis note risque raison
        ns=$(news_status "$sym" "$dt"); IFS='|' read -r news_flag news_ev <<< "$ns"
        if [ "$news_flag" = "NEWS" ]; then newstxt="annonce importante proche${news_ev:+ ($news_ev)}"; else newstxt="pas d'annonce majeure proche"; fi
        ctx="Signal SHADOW uniquement, aucun ordre envoye. Compte $acctlabel, EA $r_ea, paire $sym, sens $dir, entree theorique $entry, stop $sl, objectif $tp, lot theorique $lot, risque final $risk%, spread $spread points, session $sess. Contexte complet OMNI: ${ea_ctx:-non disponible}. News: $newstxt. Analyse si le plan est coherent, ce qui confirme, ce qui contredit, et le principal risque."
        av=$(ai_verdict "$ctx" "$sym"); IFS='|' read -r avis note risque raison <<< "$av"
        avis="${avis//\'/}"; risque="${risque//\'/}"; raison="${raison//\'/}"
        local note_sql avis_sql risque_sql raison_sql news_sql events_sql
        note_sql=$(sql_int_or_null "$note")
        [ -z "$note_sql" ] && note_sql=NULL
        avis_sql=$(sql_escape "$avis"); risque_sql=$(sql_escape "$risque"); raison_sql=$(sql_escape "$raison")
        news_sql=$(sql_escape "$news_flag"); events_sql=$(sql_escape "$news_ev")
        [ -n "$avis_sql" ] && PGC -c "UPDATE forward_trades SET ai_verdict='$avis_sql', ai_note=$note_sql, ai_risque='$risque_sql', ai_reason='$raison_sql', news_flag='$news_sql', news_events='$events_sql' WHERE account='$r_acct' AND ea='$r_ea' AND symbol='$sym' AND dt='$dt' AND reason='$reason';" >/dev/null
        tg "<b>SHADOW OMNI — SIGNAL OBSERVE</b>
$acthdr
EA : $r_ea
Paire : <b>$sym</b> · $tf · session $sess
Sens : <b>$dir</b>
Entree theorique : $entry
Stop theorique : $sl
Objectif theorique : $tp
Lot theorique : <b>$lot</b> · risque final <b>${risk}%</b>
News : $newstxt
Contexte : ${ea_ctx:-non disponible}
Avis IA shadow : <b>${avis:-?}</b> · note <b>${note:-?}/10</b>
Risque : ${risque:-non precise}
Raison : ${raison:-non precise}
$dts" ;;
      NO_SIGNAL)
        if [ "${TELEGRAM_NOTIFY_NO_SIGNAL:-1}" = "1" ]; then
          local ns news_flag news_ev newstxt snap ctxline notice_reason
          ns=$(news_status "$sym" "$dt"); IFS='|' read -r news_flag news_ev <<< "$ns"
          if [ "$news_flag" = "NEWS" ]; then newstxt="annonce importante proche${news_ev:+ ($news_ev)}"; else newstxt="pas d'annonce majeure proche"; fi
          notice_reason="$(no_signal_notice_reason "${r_acct}_${r_ea}" "$sym" "$news_flag" "$ea_ctx" "$spread")"
          [ -z "$notice_reason" ] && continue
          snap="$(external_snapshot "$container" "$sym")"
          if [ -n "$ea_ctx" ]; then ctxline="Contexte OMNI : $ea_ctx"; else ctxline="Contexte OMNI : indisponible sur cette ligne; il sera ajoute aux prochains cycles apres rechargement de l'EA."; fi
          tg "<b>SHADOW OMNI — AUCUN SIGNAL</b>
$acthdr
EA : $r_ea
Paire : $sym · $tf · session $sess
Etat : OMNI a analyse la bougie cloturee, mais aucun setup complet n'a ete valide. Aucun ordre envoye.
Spread : ${spread} points - ATR : ${atr}
News proches : $newstxt
Pourquoi cette notification : $notice_reason
$snap
$ctxline
$dts"
        fi ;;
      OBS_*|DIAG_*|SPREAD_TOO_HIGH|LOT_OR_MARGIN|REGIME_PAUSE|NO_TICK|INVALID_*|GLOBAL_SL_HALT)
        tg "<b>ALERTE OMNI SHADOW</b>
$acthdr
EA : $r_ea
Paire : <b>$sym</b> · $tf · session $sess
Evenement : <b>$reason</b>
Sens : $dir
Entree/SL/TP : $entry / $sl / $tp
Lot/risk : $lot / ${risk}%
Contexte : ${ea_ctx:-non disponible}
$dts" ;;
      CLOSE)
        local em e_dt e_entry e_lot rp rpips rpts res why dur tot bal today ntoday dd cum N win
        em=$(PGC -c "SELECT dt,entry,lot FROM forward_trades WHERE account='$r_acct' AND ea='$r_ea' AND symbol='$sym' AND reason LIKE 'ENTER%' AND dt <= '$dt' ORDER BY dt DESC LIMIT 1;")
        IFS='|' read -r e_dt e_entry e_lot <<< "$em"
        rp=$(awk -v pr="$profit" -v lot="$e_lot" -v e="$e_entry" -v sym="$sym" 'BEGIN{
          pv=(index(sym,"JPY"))?(1000/(e==0?1:e)):10; pp=lot*pv; if(pp<=0)pp=1; pips=pr/pp; printf "%.1f %.0f", pips, pips*10 }')
        read rpips rpts <<< "$rp"
        dur=$(durh "$e_dt" "$dt")
        if [ "$exitr" = "EXIT_TP" ]; then res="✅ GAGNÉ"; why="objectif atteint"; elif [ "$exitr" = "EXIT_SL" ]; then res="❌ PERDU"; why="sécurité touchée";
        else res=$(awk -v p="$profit" 'BEGIN{print (p>0)?"✅ GAGNÉ":((p<0)?"❌ PERDU":"➖ NUL")}'); why="position close"; fi
        # --- TOUT ce qui suit est calcule PAR COMPTE (account=$r_acct) ---
        tot=$(PGC -c "SELECT coalesce(round(sum(profit) FILTER (WHERE reason='CLOSE'),2),0) FROM forward_trades WHERE account='$r_acct';")
        bal=$(awk -v t="$tot" -v dep="$deposit" 'BEGIN{printf "%.2f", dep+t}')
        today=$(date -u +%Y.%m.%d); ntoday=$(PGC -c "SELECT count(*) FILTER (WHERE reason='CLOSE' AND dt LIKE '$today%') FROM forward_trades WHERE account='$r_acct';")
        dd=$(PGC -c "WITH c AS (SELECT id,sum(profit) OVER (ORDER BY id) eq FROM forward_trades WHERE reason='CLOSE' AND account='$r_acct'), m AS (SELECT eq, max(eq) OVER (ORDER BY id) pk FROM c) SELECT coalesce(round(max(CASE WHEN pk>0 THEN (pk-eq)/($deposit+pk)*100 ELSE 0 END),1),0) FROM m;")
        cum=$(PGC -c "SELECT closed,coalesce(win_pct,0) FROM v_forward_kpi_acct WHERE account='$r_acct' AND ea='$r_ea' AND symbol='$sym';")
        IFS='|' read -r N win <<< "$cum"
        tg "🔴 <b>POSITION FERMÉE — $r_ea</b>
$acthdr
Paire : $sym
Résultat : <b>$res</b>
   <b>${profit} \$</b>  (${rpips} pips · ${rpts} points)
Pourquoi : $why · Durée : $dur
━━━━━━━━━━━━
💼 Solde estimé du compte <b>${bal} \$</b>
   gain total depuis le début : ${tot} \$
📅 Aujourd'hui (ce compte) : ${ntoday} trade(s)
📉 Pire baisse traversée : ${dd} %
📊 $sym : ${N} trade(s) · ${win}% gagnés
🕒 $dts" ;;
      BLOCK_*)
        tg "⛔ <b>SIGNAL BLOQUÉ — $r_ea</b>
$acthdr
$sym · un garde-fou s'est déclenché → <b>aucune position prise</b> (sécurité).
🕒 $dts" ;;
    esac
  done
}

# --------- Boucle principale : multi-compte ---------
# JOURNALS_MULTI prioritaire ("account|container|journal|ea"). Sinon retombe sur JOURNALS
# ("container:journal:label") en taguant DEFAULT_ACCOUNT (retro-compat).
if [ -n "${JOURNALS_MULTI:-}" ]; then
  printf '%s\n' "$JOURNALS_MULTI" | while IFS='|' read -r A C F L; do
    A="$(printf '%s' "$A"|tr -d '[:space:]')"; [ -z "$A" ] && continue   # saute lignes vides
    C="$(printf '%s' "$C"|tr -d '[:space:]')"; F="$(printf '%s' "$F"|sed 's/^ *//;s/ *$//')"; L="$(printf '%s' "$L"|tr -d '[:space:]')"
    process "$A" "$C" "$F" "$L"
  done
else
  for j in $JOURNALS; do
    IFS=':' read -r C F L <<< "$j"
    process "$DEFAULT_ACCOUNT" "$C" "$F" "$L"
  done
fi
