#!/bin/bash
# digest_periodic.sh - Digest forward-test demo (MT5) parametrable par periode.
# Usage : digest_periodic.sh {daily|weekly|monthly|yearly}
# Lit trading-pg (table forward_trades + vue v_forward_kpi), agrege par flux sur la
# fenetre temporelle de la periode, compare au benchmark backtest B+ (PF cible ~1.31),
# formate un BODY texte et l'envoie au SMTP_TO (meme logique curl smtps que digest.sh).
#
# Lecture seule. Demo only. Ne touche a rien sur le VPS hormis SELECT + envoi mail.
set +e

# ---------- 0. Periode ----------
PERIOD="${1:-daily}"
case "$PERIOD" in
  daily)   INTERVAL="1 day"   ; LABEL="QUOTIDIEN (24h)" ;;
  weekly)  INTERVAL="7 days"  ; LABEL="HEBDOMADAIRE (7 jours)" ;;
  monthly) INTERVAL="1 month" ; LABEL="MENSUEL (30 jours)" ;;
  yearly)  INTERVAL="1 year"  ; LABEL="ANNUEL (12 mois)" ;;
  *)
    echo "Usage: $0 {daily|weekly|monthly|yearly}" >&2
    exit 2
    ;;
esac

# ---------- 1. Config / secrets ----------
DIR="$(cd "$(dirname "$0")" && pwd)"
# monitor.env fournit : PG_CONTAINER SMTP_HOST SMTP_PORT SMTP_USER SMTP_PASS SMTP_TO
if [ -f "$DIR/monitor.env" ]; then
  . "$DIR/monitor.env"
elif [ -f /opt/mt5-monitor/monitor.env ]; then
  . /opt/mt5-monitor/monitor.env
fi
PG_CONTAINER="${PG_CONTAINER:-trading-pg-db-1}"

DATE=$(date -u '+%Y-%m-%d %H:%M UTC')

# Helper : execute du SQL en mode tuples-only/aligne (-tA) et renvoie le resultat.
psql_tA() {
  docker exec -i "$PG_CONTAINER" psql -U trading -d trading -tA -F '|' -c "$1" 2>/dev/null
}
# Helper : execute du SQL en mode tableau lisible (pour les blocs affiches tels quels).
psql_table() {
  docker exec -i "$PG_CONTAINER" psql -U trading -d trading -c "$1" 2>/dev/null
}

# Fenetre temporelle commune. On filtre sur ingest_at (timestamptz fiable) ; dt est du
# texte broker non garanti parsable. Toutes les sous-requetes reutilisent ce predicat.
WHERE_WINDOW="ingest_at >= now() - interval '${INTERVAL}'"

# ---------- 2. Agregat par flux (trades, win%, net, PF, best/worst, DD approx) ----------
# DD approx = max drawdown de la courbe d'equity cumulee des trades CLOSE de la periode,
# calcule par flux via window functions (running sum - running max). Robuste a 0 ligne
# grace aux NULLIF / coalesce.
SQL_FLOWS="
WITH closes AS (
  SELECT ea, symbol, profit, ingest_at
  FROM forward_trades
  WHERE reason='CLOSE' AND ${WHERE_WINDOW}
),
eq AS (
  SELECT ea, symbol, ingest_at,
         sum(profit) OVER (PARTITION BY ea,symbol ORDER BY ingest_at, id) AS cum
  FROM forward_trades
  WHERE reason='CLOSE' AND ${WHERE_WINDOW}
),
dd AS (
  SELECT ea, symbol,
         max( (max(cum) OVER (PARTITION BY ea,symbol ORDER BY ingest_at)) - cum ) AS max_dd
  FROM eq
  GROUP BY ea, symbol
)
SELECT
  c.ea,
  c.symbol,
  count(*)                                                              AS closed,
  coalesce(round(100.0*count(*) FILTER (WHERE profit>0)
        / NULLIF(count(*),0), 1), 0)                                    AS win_pct,
  coalesce(round(sum(profit),2), 0)                                     AS net,
  coalesce(round( sum(profit) FILTER (WHERE profit>0)
       / NULLIF(-sum(profit) FILTER (WHERE profit<0),0), 2), 0)         AS pf,
  coalesce(round(max(profit),2), 0)                                     AS best,
  coalesce(round(min(profit),2), 0)                                     AS worst,
  coalesce(round((SELECT max_dd FROM dd WHERE dd.ea=c.ea AND dd.symbol=c.symbol),2),0) AS dd_approx
FROM closes c
GROUP BY c.ea, c.symbol
ORDER BY c.ea, c.symbol;
"

FLOWS=$(psql_tA "$SQL_FLOWS")

# ---------- 3. Cumul portefeuille sur la periode ----------
SQL_TOTALS="
SELECT
  coalesce(count(*) FILTER (WHERE reason='CLOSE'),0),
  coalesce(round(sum(profit) FILTER (WHERE reason='CLOSE'),2),0),
  coalesce(round(100.0*count(*) FILTER (WHERE reason='CLOSE' AND profit>0)
        / NULLIF(count(*) FILTER (WHERE reason='CLOSE'),0),1),0),
  coalesce(round( sum(profit) FILTER (WHERE reason='CLOSE' AND profit>0)
       / NULLIF(-sum(profit) FILTER (WHERE reason='CLOSE' AND profit<0),0),2),0),
  coalesce(count(*) FILTER (WHERE reason LIKE 'ENTER%'),0)
FROM forward_trades
WHERE ${WHERE_WINDOW};
"
TOT_RAW=$(psql_tA "$SQL_TOTALS")
IFS='|' read -r T_CLOSED T_NET T_WIN T_PF T_SIGNALS <<EOF
$TOT_RAW
EOF
T_CLOSED="${T_CLOSED:-0}"; T_NET="${T_NET:-0}"; T_WIN="${T_WIN:-0}"; T_PF="${T_PF:-0}"; T_SIGNALS="${T_SIGNALS:-0}"

# DD approx portefeuille (equity agregee tous flux confondus) sur la periode.
SQL_PORT_DD="
WITH eq AS (
  SELECT ingest_at,
         sum(profit) OVER (ORDER BY ingest_at, id) AS cum
  FROM forward_trades
  WHERE reason='CLOSE' AND ${WHERE_WINDOW}
)
SELECT coalesce(round(max( (max(cum) OVER (ORDER BY ingest_at)) - cum ),2),0) FROM eq;
"
PORT_DD=$(psql_tA "$SQL_PORT_DD")
PORT_DD="${PORT_DD:-0}"

# ---------- 4. IA shadow + news (info, n'agit pas sur le trade) ----------
# Verdicts DeepSeek sur les CLOSE de la periode + part de trades en fenetre news.
SQL_AI="
SELECT
  coalesce(count(*) FILTER (WHERE reason='CLOSE' AND ai_verdict ILIKE 'REFUSE%'),0),
  coalesce(count(*) FILTER (WHERE reason='CLOSE' AND ai_verdict ILIKE 'ACCEPTE%'),0),
  coalesce(count(*) FILTER (WHERE reason='CLOSE' AND news_flag ILIKE 'NEWS%'),0)
FROM forward_trades
WHERE ${WHERE_WINDOW};
"
AI_RAW=$(psql_tA "$SQL_AI")
IFS='|' read -r AI_REFUSE AI_ACCEPT NEWS_N <<EOF
$AI_RAW
EOF
AI_REFUSE="${AI_REFUSE:-0}"; AI_ACCEPT="${AI_ACCEPT:-0}"; NEWS_N="${NEWS_N:-0}"

# ---------- 5. Formatage du bloc par-flux (lisible, aligne a la main) ----------
if [ -z "$FLOWS" ]; then
  FLOWS_TXT="(aucun trade ferme sur la periode)"
else
  FLOWS_TXT=$(printf '%s\n' "$FLOWS" | awk -F'|' '
    BEGIN {
      printf "%-7s %-9s %6s %6s %10s %5s %9s %9s %9s\n",
             "EA","SYMBOLE","CLOS","WIN%","NET","PF","MEILLEUR","PIRE","DD~";
    }
    {
      printf "%-7s %-9s %6s %6s %10s %5s %9s %9s %9s\n",
             $1,$2,$3,$4,$5,$6,$7,$8,$9;
    }')
fi

# ---------- 6. KPI cumulatifs (vue, hors fenetre - reference vie entiere du forward) ----------
KPI_LIFETIME=$(psql_table "SELECT ea,symbol,signals,closed,win_pct,net,pf FROM v_forward_kpi;")
[ -z "$KPI_LIFETIME" ] && KPI_LIFETIME="(aucun flux enregistre)"

# ---------- 7. Comparaison benchmark B+ ----------
# Cible portefeuille B+ : PF ~1.31 (OOS). Par flux : USDJPY/USDCHF filtres ONNX (~1.5/2.0),
# EURUSD-OB ~1.15, AGT XAU ~1.50. On affiche un verdict simple sur le PF portefeuille.
PF_CMP="(PF non calculable - pas assez de trades clotures)"
if [ "$T_CLOSED" -gt 0 ] 2>/dev/null; then
  PF_CMP=$(awk -v pf="$T_PF" 'BEGIN{
    if (pf=="" || pf==0) { print "PF=0 (aucune perte ou aucun gain - echantillon trop court)"; }
    else if (pf+0 >= 1.31) printf "PF %.2f >= cible 1.31  -> AU NIVEAU / AU-DESSUS du backtest B+ ", pf;
    else if (pf+0 >= 1.16) printf "PF %.2f (entre 1.16 brut et 1.31 cible) -> conforme zone B, sous cible B+", pf;
    else printf "PF %.2f < 1.16 -> SOUS le plancher backtest (surveiller, echantillon court ?)", pf;
  }')
fi

# ---------- 8. BODY ----------
BODY="==================================================
 RAPPORT ${LABEL}
 Forward-test demo MT5 - genere le ${DATE}
 Fenetre : trades des ${INTERVAL} ecoules (ingest_at)
==================================================

--- PORTEFEUILLE (sur la periode) ---
Signaux (ENTER)   : ${T_SIGNALS}
Trades fermes     : ${T_CLOSED}
Win %             : ${T_WIN}
Net               : ${T_NET}
Profit Factor     : ${T_PF}
Drawdown approx   : ${PORT_DD}  (max repli equity cumulee, devise du compte)

Benchmark B+ : ${PF_CMP}
Cible PF portefeuille = 1.31 (OOS). Plancher brut = 1.16. DD backtest 5 ans = 16.6%.

--- DETAIL PAR FLUX (sur la periode) ---
${FLOWS_TXT}

(Benchmark flux : EURUSD-OB ~1.15 | USDJPY filtre ONNX ~1.5 | USDCHF filtre ONNX ~2.0 | AGT XAU ~1.50)

--- IA (observation seule, n'agit pas sur les trades) ---
DeepSeek sur trades fermes : ${AI_ACCEPT} ACCEPTE / ${AI_REFUSE} REFUSE
Trades en fenetre news High-impact : ${NEWS_N}
(On mesure si les REFUS de l'IA tombent sur les pertes - pas de gate live.)

--- KPI CUMULATIFS (depuis le debut du forward-test) ---
${KPI_LIFETIME}

==================================================
 Rapport automatique, lecture seule, demo only.
 Source : trading-pg / forward_trades + v_forward_kpi.
=================================================="

# ---------- 9. Envoi SMTP (meme logique que digest.sh) ----------
SUBJECT="[MT5] Rapport ${LABEL} forward-test - ${DATE}"
MAIL=/tmp/digest_${PERIOD}_mail.txt
printf "From: MT5 Monitor <%s>\nTo: %s\nSubject: %s\n\n%s\n" \
  "$SMTP_USER" "$SMTP_TO" "$SUBJECT" "$BODY" > "$MAIL"
curl -s --url "smtps://$SMTP_HOST:$SMTP_PORT" --ssl-reqd \
  --mail-from "$SMTP_USER" --mail-rcpt "$SMTP_TO" \
  --user "$SMTP_USER:$SMTP_PASS" -T "$MAIL"
echo "digest_periodic[$PERIOD] exit=$?"
rm -f "$MAIL"
