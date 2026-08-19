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
DIR="$(cd "$(dirname "$0")" && pwd)"
LOG="${TV_RATINGS_LOG:-/opt/mt5-monitor/tv_ratings.log}"   # surchargeable pour pouvoir tester a blanc
[ -f /opt/mt5-monitor/monitor.env ] && . /opt/mt5-monitor/monitor.env
# alert_lib : anti-spam + retour a la normale. Sans lui, les gardes ci-dessous seraient muettes.
# shellcheck source=/dev/null
. "$DIR/alert_lib.sh" 2>/dev/null || . /opt/mt5-monitor/alert_lib.sh 2>/dev/null || true
type alert_once >/dev/null 2>&1 || { alert_once() { return 1; }; alert_clear() { return 0; }; }
PGC() { docker exec trading-pg-db-1 psql -U trading -d trading -X -A -t -c "$1" 2>>"$LOG"; }

# symbole MT5 (suffixe m) -> symbole TradingView.
# 14/07 : les 11 premiers, testes un par un.
# 20/07 (audit : le live suit 16 symboles, le mapping n'en couvrait que 11 -> 5 instruments
# n'avaient JAMAIS de note technique et personne ne le savait) : les 5 manquants, chacun
# teste depuis le VPS le 20/07 et repondant une vraie valeur.
declare -A TV=(
  [EURUSDm]="OANDA:EURUSD"  [GBPUSDm]="OANDA:GBPUSD"  [USDJPYm]="OANDA:USDJPY"
  [USDCHFm]="OANDA:USDCHF"  [USDCADm]="OANDA:USDCAD"  [AUDUSDm]="OANDA:AUDUSD"
  [NZDUSDm]="OANDA:NZDUSD"  [XAUUSDm]="OANDA:XAUUSD"  [XAGUSDm]="TVC:SILVER"
  [BTCUSDm]="COINBASE:BTCUSD" [ETHUSDm]="COINBASE:ETHUSD"
  [US500m]="SP:SPX"         [USTECm]="NASDAQ:NDX"     [JP225m]="TVC:NI225"
  [AUS200m]="OANDA:AU200AUD" [USOILm]="FX:USOIL"
  # Verifies sur le scanner TradingView le 23/07 : valeurs H1/H4 non nulles.
  [UKOILm]="FX:UKOIL"        [XNGUSDm]="OANDA:NATGASUSD"
  # 23/07 : 9 instruments ajoutes au live (demande user). Tickers OANDA (le scanner TV les couvre bien) ;
  # un ticker faux renvoie « null » -> la garde de couverture / le compteur d'echecs le signalera
  # (auto-validation, meme principe que le test d'existence broker cote EA).
  # 5 valides via OANDA (testes 23/07) ; 4 indices via tickers TVC (OANDA:*EUR/*GBP renvoyaient vide).
  [DE30m]="OANDA:DE30EUR"    [FR40m]="TVC:CAC40"       [UK100m]="TVC:UKX"
  [STOXX50m]="TVC:SX5E"      [HK50m]="OANDA:HK33HKD"    [XPTUSDm]="TVC:PLATINUM"
  [USDCNHm]="OANDA:USDCNH"   [EURGBPm]="OANDA:EURGBP"   [EURJPYm]="OANDA:EURJPY"
)

# Tickers de CONTEXTE : collectes en base comme les autres, mais ce ne sont pas des instruments
# tradables — aucun fichier AI_TV_* n'est ecrit pour eux et la garde de couverture les ignore.
# DXY = l'indice dollar, deja utilise comme contexte macro (BARS_DXY_*.csv).
declare -A TV_CTX=(
  [DXY]="TVC:DXY"
)

# Un mauvais ticker renvoie « null » SANS erreur HTTP : l'echec est SILENCIEUX. On compte donc
# les reponses vides consecutives par symbole et on alerte au-dela du seuil (un trou ponctuel
# n'est pas une panne ; trois d'affilee, si).
TV_NULL_STREAK_MAX="${TV_NULL_STREAK_MAX:-3}"
STREAK_DIR="$(alert_state_dir 2>/dev/null || printf '%s' /tmp/mt5-monitor-alerts)/tv_null"
mkdir -p "$STREAK_DIR" 2>/dev/null || true

streak_bump() {  # streak_bump SYM -> nouvelle valeur du compteur
  local f="$STREAK_DIR/$1" v=0
  [ -f "$f" ] && v="$(cat "$f" 2>/dev/null || echo 0)"
  case "$v" in ''|*[!0-9]*) v=0 ;; esac
  v=$((v + 1))
  printf '%s' "$v" > "$f" 2>/dev/null || true
  printf '%s' "$v"
}
streak_reset() { rm -f "$STREAK_DIR/$1" 2>/dev/null || true; }

# fetch_one SYM TV_SYMBOL WRITE_EA(0|1) -> 0 si valeur inseree, 1 si reponse vide/illisible
fetch_one() {
  local sym="$1" tvs="$2" write_ea="$3" enc body vals h1 h4 d1 streak
  enc="${tvs/:/%3A}"
  body=$(curl -s --max-time 12 "https://scanner.tradingview.com/symbol?symbol=${enc}&fields=Recommend.All%7C60,Recommend.All%7C240,Recommend.All&no_404=true" || true)
  if [ -z "$body" ] || [ "$body" = "null" ]; then
    echo "[$(date -u +%FT%TZ)] $sym ($tvs): reponse vide" >> "$LOG"
    tv_null_seen "$sym" "$tvs" "réponse vide"
    return 1
  fi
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
  if [ "$vals" = "ERR" ]; then
    echo "[$(date -u +%FT%TZ)] $sym ($tvs): parse err: $body" >> "$LOG"
    tv_null_seen "$sym" "$tvs" "réponse illisible"
    return 1
  fi
  read -r h1 h4 d1 <<< "$vals"
  if [ "$h1" = "NULL" ] && [ "$h4" = "NULL" ] && [ "$d1" = "NULL" ]; then
    # Le ticker existe cote HTTP mais ne porte AUCUNE note : c'est exactement le cas
    # « mauvais ticker » qui echoue en silence. On l'enregistre quand meme (trace), on compte.
    echo "[$(date -u +%FT%TZ)] $sym ($tvs): aucune note (3 champs NULL)" >> "$LOG"
    tv_null_seen "$sym" "$tvs" "ticker sans aucune note"
    return 1
  fi
  PGC "INSERT INTO tv_ratings(symbol, tv_symbol, rec_h1, rec_h4, rec_d) VALUES ('$sym','$tvs',$h1,$h4,$d1);" >/dev/null
  # 15/07 (decision utilisateur "les faire partie de l'orchestre") : pont EA — ecrit la note
  # H1 dans les Common Files du conteneur MT5 (AI_TV_<SYM>.txt, meme mecanique que AI_TC_*,
  # source distincte JAMAIS melangee aux fichiers TC). L'EA v2.16 la lit pour la 2e porte.
  if [ "$write_ea" = "1" ] && [ "$h1" != "NULL" ]; then
    key="${sym%m}"
    printf '%s' "$h1" | docker exec -i metatrader-5-umed-mt5-1 sh -c "cat > '/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files/AI_TV_${key}.txt.tmp' && mv '/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files/AI_TV_${key}.txt.tmp' '/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files/AI_TV_${key}.txt'" 2>>"$LOG"
  fi
  streak=$(cat "$STREAK_DIR/$sym" 2>/dev/null || echo 0)
  streak_reset "$sym"
  [ "${streak:-0}" != "0" ] && alert_clear "tv_null_$sym" \
    "✅ <b>OMNI</b> — la note TradingView de <b>${sym}</b> revient (<code>${tvs}</code>)."
  return 0
}

# tv_null_seen SYM TV_SYMBOL RAISON : compte les echecs silencieux et alerte au seuil.
tv_null_seen() {
  local sym="$1" tvs="$2" why="$3" s
  s="$(streak_bump "$sym")"
  [ "$s" -lt "$TV_NULL_STREAK_MAX" ] && return 0
  alert_once "tv_null_$sym" "📉 <b>OMNI — note TradingView absente</b>
Instrument : <b>${sym}</b> (ticker <code>${tvs}</code>)
Constat : ${why}, ${s} fois de suite.
Un ticker faux ne renvoie pas d'erreur, il renvoie « null » : sans ce compteur, l'instrument
resterait sans note technique en silence. À vérifier sur TradingView (le ticker a pu changer)." || true
}

n=0; ok=0
for sym in "${!TV[@]}"; do
  n=$((n + 1))
  fetch_one "$sym" "${TV[$sym]}" 1 && ok=$((ok + 1))
done
for sym in "${!TV_CTX[@]}"; do
  # Contexte : en base seulement, aucun fichier AI_TV_* (ce n'est pas un instrument tradable).
  fetch_one "$sym" "${TV_CTX[$sym]}" 0 || true
done
echo "[$(date -u +%FT%TZ)] $ok/$n symboles inseres (+${#TV_CTX[@]} contexte)" >> "$LOG"

# --- GARDE DE COUVERTURE (20/07) : l'univers reellement suivi par le live est-il entierement
# cartographie ici ? Jusqu'a aujourd'hui, ajouter un symbole au live le laissait DEFINITIVEMENT
# sans note TradingView, sans que rien ne le signale. On compare donc, a chaque passage, les
# symboles reellement suivis (fichiers de bougies H4 + index des signaux) aux cles du mapping.
COMMON_HOST="${MT5_COMMON_DIR_HOST:-/var/lib/docker/volumes/metatrader-5-umed_mt5-config/_data/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files}"
TV_IGNORE_SYMBOLS="${TV_IGNORE_SYMBOLS:-DXY}"

TV_UNIVERSE_MAX_AGE_D="${TV_UNIVERSE_MAX_AGE_D:-7}"

followed=""
if [ -d "$COMMON_HOST" ]; then
  followed=$(
    {
      # Un symbole retire du live laisse son BARS_*.csv derriere lui : sans borne d'age, la
      # garde reclamerait un ticker pour un instrument abandonne, indefiniment. On ne regarde
      # donc que les fichiers ecrits dans les derniers jours (week-ends et feries compris).
      # AUTORITE : le CERVEAU dit qui est suivi (il publie BIAS_<SYM>.txt par instrument du
      # registre). Un BARS_*.csv ne prouve rien : l'EA exporte aussi des symboles de test ou de
      # contexte, et un instrument retire laisse ses fichiers derriere lui (21/07 : UKOILm a
      # reclame un ticker TV apres un simple test de nom de symbole).
      for f in $(find "$COMMON_HOST" -maxdepth 1 -name 'BIAS_*.txt' -mtime "-$TV_UNIVERSE_MAX_AGE_D" 2>/dev/null); do
        [ -e "$f" ] || continue
        b="$(basename "$f")"; b="${b#BIAS_}"; b="${b%.txt}"
        printf '%s\n' "$b"
      done
      python3 - "$COMMON_HOST/SIGNALS_INDEX.json" <<'PYEOF' 2>/dev/null || true
import json, sys
try:
    d = json.load(open(sys.argv[1], encoding="utf-8", errors="replace"))
    sig = d.get("signals") if isinstance(d, dict) else None
    it = sig.values() if isinstance(sig, dict) else (sig or [])
    for s in it:
        if isinstance(s, dict) and s.get("symbol"):
            print(str(s["symbol"]))
except Exception:
    pass
PYEOF
    } | tr -d '\r' | sort -u
  )
fi

missing=""
for sym in $followed; do
  skip=0
  for ig in $TV_IGNORE_SYMBOLS; do [ "$sym" = "$ig" ] && skip=1; done
  [ "$skip" = "1" ] && continue
  [ -n "${TV[$sym]+x}" ] && continue
  [ -n "${TV_CTX[$sym]+x}" ] && continue
  missing="${missing:+$missing }$sym"
done

if [ -z "$followed" ]; then
  echo "[$(date -u +%FT%TZ)] couverture : univers illisible ($COMMON_HOST)" >> "$LOG"
elif [ -n "$missing" ]; then
  echo "[$(date -u +%FT%TZ)] couverture : sans ticker TV -> $missing" >> "$LOG"
  alert_once "tv_coverage" "🗺️ <b>OMNI — instruments sans note TradingView</b>
Suivis en live mais absents du mapping : <b>${missing}</b>
Le cerveau travaille sur ces instruments SANS la 2e porte technique, et rien d'autre ne le dirait.
À corriger dans <code>tv_ratings.sh</code> (tableau TV) après avoir testé le ticker." || true
else
  alert_clear "tv_coverage" "✅ <b>OMNI</b> — tous les instruments suivis ont un ticker TradingView."
fi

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
