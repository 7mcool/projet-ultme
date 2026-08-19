#!/usr/bin/env bash
# digest_shadow.sh - Rapport Gmail HTML du mode shadow OMNI.
# Usage: digest_shadow.sh {daily|weekly|monthly|yearly}
set +e

DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env

PERIOD="${1:-daily}"
case "$PERIOD" in
  daily)   INT="1 day";   LABEL="journalier";   TITLE="Aujourd'hui";;
  weekly)  INT="7 days";  LABEL="hebdomadaire"; TITLE="Cette semaine";;
  monthly) INT="1 month"; LABEL="mensuel";       TITLE="Ce mois-ci";;
  yearly)  INT="1 year";  LABEL="annuel";        TITLE="Cette annee";;
  *)       INT="1 day";   LABEL="journalier";   TITLE="Aujourd'hui";;
esac

PG_CONTAINER="${PG_CONTAINER:-trading-pg-db-1}"
MT5_CONTAINER="${TC_TARGET_CONTAINER:-metatrader-5-umed-mt5-1}"
COMMON="${MT5_COMMON_DIR_CONTAINER:-/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files}"
EVENT_LOG="${CRON_EVENT_LOG:-/var/log/mt5-cron-events.log}"
DATE="$(date -u '+%Y-%m-%d %H:%M UTC')"
NOW="$(date +%s)"

PG() {
  docker exec -i "$PG_CONTAINER" psql -U trading -d trading -tAF'|' -c "$1" 2>/dev/null
}

for required in SMTP_HOST SMTP_PORT SMTP_USER SMTP_PASS SMTP_TO; do
  if [ -z "${!required:-}" ]; then
    echo "[digest_shadow] configuration SMTP incomplete: $required absent" >&2
    exit 2
  fi
done
if [ "$(PG "SELECT CASE WHEN to_regclass('public.omni_setups') IS NOT NULL THEN 'OK' ELSE 'MISSING' END;")" != "OK" ]; then
  echo "[digest_shadow] PostgreSQL indisponible ou table omni_setups absente; rapport suspendu" >&2
  exit 3
fi

esc() {
  python3 -c 'import html,sys; print(html.escape(sys.stdin.read()), end="")' 2>/dev/null || cat
}

reason_label() {
  case "$1" in
    OBS_SIGNAL) echo "Signal observe" ;;
    DIAG_NO_ORDER) echo "Plan calcule, ordre bloque volontairement" ;;
    NO_SIGNAL) echo "Aucun signal sur la bougie" ;;
    OBS_LOT_OR_MARGIN) echo "Lot ou marge theorique impossible" ;;
    OBS_INVALID_PLAN) echo "Plan theorique invalide" ;;
    BLOCK_MTF_CONTRA) echo "Les horizons ne sont pas d'accord" ;;
    BLOCK_NO_OB) echo "Contexte de prix insuffisant" ;;
    BLOCK_DRAWDOWN) echo "Baisse du compte trop forte" ;;
    BLOCK_DAILY_LOSS) echo "Perte du jour trop elevee" ;;
    BLOCK_EXPOSURE) echo "Risque global deja trop eleve" ;;
    *) echo "$1" ;;
  esac
}

role_of() {
  case "$1" in
    monitor.sh) echo "observe MT5, remplit la base, envoie les alertes" ;;
    digest_html_*) echo "rapport Gmail performance" ;;
    digest_shadow_*) echo "rapport Gmail shadow complet" ;;
    ai_regime.sh) echo "risque macro global avec DeepSeek" ;;
    ai_news_window.sh) echo "annonces economiques proches" ;;
    ai_pairs.sh) echo "risque IA par paire" ;;
    macro_live.sh) echo "contexte macro/FRED" ;;
    shadow_audit_refresh.sh) echo "mesure les signaux shadow avec les bougies MT5" ;;
    omni_setups_resolve.sh) echo "calcule ce qu'aurait donne chaque scenario du moteur Zone" ;;
    cron_summary.sh) echo "resume matin/soir de la sante des automatismes" ;;
    *) echo "script technique" ;;
  esac
}

Q="ingest_at >= now() - interval '$INT'"

TOTALS=$(PG "
SELECT
  count(*),
  count(*) FILTER (WHERE reason='OBS_SIGNAL'),
  count(*) FILTER (WHERE reason='DIAG_NO_ORDER'),
  count(*) FILTER (WHERE reason='NO_SIGNAL'),
  count(*) FILTER (WHERE reason LIKE 'BLOCK_%'),
  count(*) FILTER (WHERE reason LIKE 'OBS_%' AND reason<>'OBS_SIGNAL'),
  count(*) FILTER (WHERE reason LIKE '%FAIL%' OR reason LIKE '%INVALID%' OR reason LIKE '%MISSING%' OR reason LIKE '%STALE%' OR reason LIKE '%ERROR%'),
  coalesce(round(avg(ai_note)::numeric,1),0),
  count(*) FILTER (WHERE news_flag ILIKE 'NEWS%')
FROM forward_trades
WHERE $Q;
")
IFS='|' read -r TOTAL OBS DIAG NOSIG BLOCKS OBSERR ERRORS AINOTE NEWSN <<EOF
$TOTALS
EOF
TOTAL=${TOTAL:-0}; OBS=${OBS:-0}; DIAG=${DIAG:-0}; NOSIG=${NOSIG:-0}; BLOCKS=${BLOCKS:-0}; OBSERR=${OBSERR:-0}; ERRORS=${ERRORS:-0}; AINOTE=${AINOTE:-0}; NEWSN=${NEWSN:-0}

# Moteur Zone actuel : source de vérité de la nouvelle architecture OMNI.
ZONE_TOTALS=$(PG "
SELECT count(*),
       count(*) FILTER (WHERE status IN ('PENDING_FILL','PENDING_MORE_BARS')),
       count(*) FILTER (WHERE status='CANCELLED'),
       count(*) FILTER (WHERE result_r IS NOT NULL),
       count(*) FILTER (WHERE result_r>0),
       count(*) FILTER (WHERE status='TP_HIT'),
       count(*) FILTER (WHERE status='SL_HIT'),
       count(*) FILTER (WHERE status='AMBIGUOUS_FILL_BAR'),
       count(*) FILTER (WHERE lifecycle_closed_at IS NOT NULL),
       coalesce(round(avg(result_r)::numeric,3),0),
       coalesce(round(sum(result_r)::numeric,3),0),
       coalesce(round((sum(result_r) FILTER (WHERE result_r>0) /
         nullif(-sum(result_r) FILTER (WHERE result_r<0),0))::numeric,3)::text,'n/a')
FROM omni_setups
WHERE coalesce(signal_dt,created_at) >= now() - interval '$INT';
")
IFS='|' read -r ZTOTAL ZPENDING ZCANCEL ZRESOLVED ZWINS ZTP ZSL ZAMBIG ZCLOSED ZAVG ZSUM ZPF <<EOF
$ZONE_TOTALS
EOF
ZTOTAL=${ZTOTAL:-0}; ZPENDING=${ZPENDING:-0}; ZCANCEL=${ZCANCEL:-0}; ZRESOLVED=${ZRESOLVED:-0}
ZWINS=${ZWINS:-0}; ZTP=${ZTP:-0}; ZSL=${ZSL:-0}; ZAMBIG=${ZAMBIG:-0}; ZCLOSED=${ZCLOSED:-0}
ZAVG=${ZAVG:-0}; ZSUM=${ZSUM:-0}; ZPF=${ZPF:-n/a}

ZONE_PAIR_ROWS=""
while IFS='|' read -r sym tag total resolved wins cancelled pending avg_r sum_r pf; do
  [ -z "$sym" ] && continue
  ZONE_PAIR_ROWS="${ZONE_PAIR_ROWS}<tr><td>$(printf '%s' "$sym" | esc)</td><td>$(printf '%s' "$tag" | esc)</td><td class='num'>$total</td><td class='num'>$resolved</td><td class='num'>$wins</td><td class='num'>$cancelled</td><td class='num'>$pending</td><td class='num'>$avg_r</td><td class='num'>$sum_r</td><td class='num'>$pf</td></tr>"
done <<EOF
$(PG "SELECT symbol,coalesce(tag,'?'),count(*),count(*) FILTER(WHERE result_r IS NOT NULL),
 count(*) FILTER(WHERE result_r>0),count(*) FILTER(WHERE status='CANCELLED'),
 count(*) FILTER(WHERE status IN ('PENDING_FILL','PENDING_MORE_BARS')),
 coalesce(round(avg(result_r)::numeric,3),0),coalesce(round(sum(result_r)::numeric,3),0),
 coalesce(round((sum(result_r) FILTER(WHERE result_r>0)/nullif(-sum(result_r) FILTER(WHERE result_r<0),0))::numeric,3)::text,'n/a')
 FROM omni_setups WHERE coalesce(signal_dt,created_at)>=now()-interval '$INT'
 GROUP BY symbol,tag ORDER BY sum(result_r) DESC NULLS LAST,count(*) DESC;")
EOF
[ -z "$ZONE_PAIR_ROWS" ] && ZONE_PAIR_ROWS="<tr><td colspan='10'>Aucun scenario Zone sur cette periode.</td></tr>"

ZONE_LIVE_SESSION_ROWS=""
while IFS='|' read -r sess trades wins win_pct avg_r sum_r pf profit avg_risk; do
  [ -z "$sess" ] && continue
  case "$sess" in
    asia) label="Asie" ;;
    london) label="Londres" ;;
    overlap) label="Londres + New York" ;;
    newyork) label="New York" ;;
    *) label="$sess" ;;
  esac
  ZONE_LIVE_SESSION_ROWS="${ZONE_LIVE_SESSION_ROWS}<tr><td>$(printf '%s' "$label" | esc)</td><td class='num'>$trades</td><td class='num'>$wins</td><td class='num'>$win_pct</td><td class='num'>$avg_r</td><td class='num'>$sum_r</td><td class='num'>$pf</td><td class='num'>$profit</td><td class='num'>$avg_risk</td></tr>"
done <<EOF
$(PG "SELECT fill_session,count(*),count(*) FILTER(WHERE result_r>0),
 round((100.0*count(*) FILTER(WHERE result_r>0)/nullif(count(*),0))::numeric,1),
 round(avg(result_r)::numeric,3),round(sum(result_r)::numeric,3),
 coalesce(round((sum(result_r) FILTER(WHERE result_r>0)/
   nullif(abs(sum(result_r) FILTER(WHERE result_r<0)),0))::numeric,3)::text,'n/a'),
 round(sum(profit)::numeric,2),coalesce(round(avg(risk_pct)::numeric,3),0)
 FROM v_omni_live_trade_context
 WHERE status='CLOSED' AND result_r IS NOT NULL AND opened_at>=now()-interval '$INT'
 GROUP BY fill_session ORDER BY sum(result_r) DESC;")
EOF
[ -z "$ZONE_LIVE_SESSION_ROWS" ] && ZONE_LIVE_SESSION_ROWS="<tr><td colspan='9'>Aucun trade reel Zone termine sur cette periode.</td></tr>"

ZONE_SOURCE_ROWS=""
while IFS='|' read -r source status total resolved avg_r; do
  [ -z "$source" ] && continue
  ZONE_SOURCE_ROWS="${ZONE_SOURCE_ROWS}<tr><td>$(printf '%s' "$source" | esc)</td><td>$(printf '%s' "$status" | esc)</td><td class='num'>$total</td><td class='num'>$resolved</td><td class='num'>$avg_r</td></tr>"
done <<EOF
$(PG "WITH b AS (
 SELECT shadow,result_r FROM omni_setups
 WHERE coalesce(signal_dt,created_at)>=now()-interval '$INT'
), x AS (
 SELECT v.source,coalesce(v.status,'INCONNU') status,b.result_r
 FROM b CROSS JOIN LATERAL (VALUES
  ('Trading Central',b.shadow->'source_status'->'tc'->>'status'),
  ('TradingView',b.shadow->'source_status'->'tv'->>'status'),
  ('Macro',b.shadow->'source_status'->'macro_risk'->>'status'),
  ('IA risque',b.shadow->'source_status'->'ai_risk'->>'status'),
  ('News',b.shadow->'source_status'->'news'->>'status')
 ) v(source,status)
) SELECT source,status,count(*),count(*) FILTER(WHERE result_r IS NOT NULL),
 coalesce(round(avg(result_r)::numeric,3),0)
 FROM x GROUP BY source,status ORDER BY source,count(*) DESC;")
EOF
[ -z "$ZONE_SOURCE_ROWS" ] && ZONE_SOURCE_ROWS="<tr><td colspan='5'>Aucun contexte externe Zone enregistre.</td></tr>"

ZONE_VARIANT_ROWS=""
while IFS='|' read -r variant origin observed finals wins avg_r sum_r pf open_r; do
  [ -z "$variant" ] && continue
  ZONE_VARIANT_ROWS="${ZONE_VARIANT_ROWS}<tr><td>$(printf '%s' "$variant" | esc)</td><td>$(printf '%s' "$origin" | esc)</td><td class='num'>$observed</td><td class='num'>$finals</td><td class='num'>$wins</td><td class='num'>$avg_r</td><td class='num'>$sum_r</td><td class='num'>$pf</td><td class='num'>$open_r</td></tr>"
done <<EOF
$(PG "SELECT variant_name,coalesce(origin,'?'),count(*),
 count(*) FILTER(WHERE final),count(*) FILTER(WHERE final AND result_r>0),
 coalesce(round((avg(result_r) FILTER(WHERE final))::numeric,3),0),
 coalesce(round((sum(result_r) FILTER(WHERE final))::numeric,3),0),
 coalesce(round((sum(result_r) FILTER(WHERE final AND result_r>0)/
   nullif(abs(sum(result_r) FILTER(WHERE final AND result_r<0)),0))::numeric,3)::text,'n/a'),
 coalesce(round((avg(mark_r) FILTER(WHERE NOT final AND mark_r IS NOT NULL))::numeric,3),0)
 FROM v_omni_variant_results WHERE signal_dt>=now()-interval '$INT'
 GROUP BY variant_name,origin ORDER BY variant_name,origin;")
EOF
[ -z "$ZONE_VARIANT_ROWS" ] && ZONE_VARIANT_ROWS="<tr><td colspan='9'>Aucune variante resolue sur cette periode.</td></tr>"

ZONE_AI_ROWS=""
while IFS='|' read -r verdict quality setups note weight eligible; do
  [ -z "$verdict" ] && continue
  ZONE_AI_ROWS="${ZONE_AI_ROWS}<tr><td>$(printf '%s' "$verdict" | esc)</td><td>$(printf '%s' "$quality" | esc)</td><td class='num'>$setups</td><td class='num'>$note</td><td class='num'>$weight</td><td class='num'>$eligible</td></tr>"
done <<EOF
$(PG "SELECT coalesce(ai_shadow->>'verdict','NON_ANALYSE'),
 coalesce(ai_shadow->>'data_quality','INCONNUE'),count(*),
 coalesce(round(avg(nullif(ai_shadow->>'score_10','')::numeric),2),0),
 coalesce(round(avg(nullif(ai_shadow->>'proposed_risk_multiplier','')::numeric),3),1),
 count(*) FILTER(WHERE coalesce((ai_shadow->>'amplification_eligible')::boolean,false))
 FROM omni_setups WHERE coalesce(signal_dt,created_at)>=now()-interval '$INT'
 GROUP BY 1,2 ORDER BY count(*) DESC;")
EOF
[ -z "$ZONE_AI_ROWS" ] && ZONE_AI_ROWS="<tr><td colspan='6'>Aucun avis IA structure sur cette periode.</td></tr>"

ZONE_AI_RESULT_ROWS=""
while IFS='|' read -r verdict action resolved wins winrate avgr sumr pf; do
  [ -z "$verdict" ] && continue
  ZONE_AI_RESULT_ROWS="${ZONE_AI_RESULT_ROWS}<tr><td>$(printf '%s' "$verdict" | esc)</td><td>$(printf '%s' "$action" | esc)</td><td class='num'>$resolved</td><td class='num'>$wins</td><td class='num'>$winrate</td><td class='num'>$avgr</td><td class='num'>$sumr</td><td class='num'>$pf</td></tr>"
done <<EOF
$(PG "SELECT coalesce(ai_shadow->>'verdict','INCONNU'),
 coalesce(ai_shadow->>'recommended_action','INCONNUE'),
 count(*),count(*) FILTER(WHERE result_r>0),
 round((100.0*count(*) FILTER(WHERE result_r>0)/nullif(count(*),0))::numeric,1),
 round(avg(result_r)::numeric,3),round(sum(result_r)::numeric,3),
 coalesce(round((sum(result_r) FILTER(WHERE result_r>0)/
   nullif(abs(sum(result_r) FILTER(WHERE result_r<0)),0))::numeric,3)::text,'n/a')
 FROM omni_setups
 WHERE coalesce(signal_dt,created_at)>=now()-interval '$INT'
   AND ai_shadow IS NOT NULL AND result_r IS NOT NULL
 GROUP BY 1,2 ORDER BY count(*) DESC;")
EOF
[ -z "$ZONE_AI_RESULT_ROWS" ] && ZONE_AI_RESULT_ROWS="<tr><td colspan='8'>Pas encore assez d'avis IA resolus pour mesurer leur utilite.</td></tr>"

REASON_ROWS=""
while IFS='|' read -r reason n; do
  [ -z "$reason" ] && continue
  label="$(reason_label "$reason" | esc)"
  REASON_ROWS="${REASON_ROWS}<tr><td>${label}</td><td class='num'>${n}</td></tr>"
done <<EOF
$(PG "SELECT reason, count(*) FROM forward_trades WHERE $Q GROUP BY reason ORDER BY count(*) DESC, reason LIMIT 20;")
EOF
[ -z "$REASON_ROWS" ] && REASON_ROWS="<tr><td>Aucune activite</td><td class='num'>0</td></tr>"

PAIR_ROWS=""
while IFS='|' read -r ea sym events shadow blocks note; do
  [ -z "$ea" ] && continue
  PAIR_ROWS="${PAIR_ROWS}<tr><td>$(printf '%s' "$ea" | esc)</td><td>$(printf '%s' "$sym" | esc)</td><td class='num'>${events}</td><td class='num'>${shadow}</td><td class='num'>${blocks}</td><td class='num'>${note}</td></tr>"
done <<EOF
$(PG "SELECT ea, symbol, count(*), count(*) FILTER (WHERE reason='OBS_SIGNAL'), count(*) FILTER (WHERE reason LIKE 'BLOCK_%'), coalesce(round(avg(ai_note)::numeric,1),0) FROM forward_trades WHERE $Q GROUP BY ea,symbol ORDER BY count(*) DESC, ea, symbol LIMIT 20;")
EOF
[ -z "$PAIR_ROWS" ] && PAIR_ROWS="<tr><td colspan='6'>Aucune paire observee</td></tr>"

OUTCOME_TOTALS=$(PG "
SELECT
  count(*),
  count(*) FILTER (WHERE result_r > 0),
  count(*) FILTER (WHERE result_r <= 0),
  coalesce(round(avg(result_r)::numeric,4),0),
  coalesce(round(sum(result_r)::numeric,4),0),
  coalesce(round((sum(CASE WHEN result_r > 0 THEN result_r ELSE 0 END) / nullif(abs(sum(CASE WHEN result_r < 0 THEN result_r ELSE 0 END)),0))::numeric,3),0)
FROM v_shadow_resolved
WHERE signal_ingest >= now() - interval '$INT';
")
IFS='|' read -r RESOLVED POSITIVE NONPOS AVG_R SUM_R PF_R <<EOF
$OUTCOME_TOTALS
EOF
RESOLVED=${RESOLVED:-0}; POSITIVE=${POSITIVE:-0}; NONPOS=${NONPOS:-0}; AVG_R=${AVG_R:-0}; SUM_R=${SUM_R:-0}; PF_R=${PF_R:-0}

OUTCOME_PAIR_ROWS=""
while IFS='|' read -r sym resolved positive avg_r sum_r pf_r; do
  [ -z "$sym" ] && continue
  OUTCOME_PAIR_ROWS="${OUTCOME_PAIR_ROWS}<tr><td>$(printf '%s' "$sym" | esc)</td><td class='num'>${resolved}</td><td class='num'>${positive}</td><td class='num'>${avg_r}</td><td class='num'>${sum_r}</td><td class='num'>${pf_r}</td></tr>"
done <<EOF
$(PG "SELECT symbol, count(*), count(*) FILTER (WHERE result_r > 0), coalesce(round(avg(result_r)::numeric,4),0), coalesce(round(sum(result_r)::numeric,4),0), coalesce(round((sum(CASE WHEN result_r > 0 THEN result_r ELSE 0 END) / nullif(abs(sum(CASE WHEN result_r < 0 THEN result_r ELSE 0 END)),0))::numeric,3),0) FROM v_shadow_resolved WHERE signal_ingest >= now() - interval '$INT' GROUP BY symbol ORDER BY sum(result_r) DESC NULLS LAST LIMIT 20;")
EOF
[ -z "$OUTCOME_PAIR_ROWS" ] && OUTCOME_PAIR_ROWS="<tr><td colspan='6'>Aucun signal resolu sur cette periode</td></tr>"

OUTCOME_HORIZON_ROWS=""
while IFS='|' read -r horizon signals positive avg_r sum_r pf_r mfe_r mae_r; do
  [ -z "$horizon" ] && continue
  OUTCOME_HORIZON_ROWS="${OUTCOME_HORIZON_ROWS}<tr><td>${horizon}</td><td class='num'>${signals}</td><td class='num'>${positive}</td><td class='num'>${avg_r}</td><td class='num'>${sum_r}</td><td class='num'>${pf_r}</td><td class='num'>${mfe_r}</td><td class='num'>${mae_r}</td></tr>"
done <<EOF
$(PG "WITH r AS (SELECT * FROM v_shadow_resolved WHERE signal_ingest >= now() - interval '$INT'), h AS (
  SELECT '1h' horizon, r_1h result_r, mfe_1h mfe_r, mae_1h mae_r FROM r WHERE r_1h IS NOT NULL
  UNION ALL SELECT '3h', r_3h, mfe_3h, mae_3h FROM r WHERE r_3h IS NOT NULL
  UNION ALL SELECT '6h', r_6h, mfe_6h, mae_6h FROM r WHERE r_6h IS NOT NULL
  UNION ALL SELECT '12h', r_12h, mfe_12h, mae_12h FROM r WHERE r_12h IS NOT NULL
  UNION ALL SELECT '24h', r_24h, mfe_24h, mae_24h FROM r WHERE r_24h IS NOT NULL
) SELECT horizon, count(*), count(*) FILTER (WHERE result_r > 0), coalesce(round(avg(result_r)::numeric,4),0), coalesce(round(sum(result_r)::numeric,4),0), coalesce(round((sum(CASE WHEN result_r > 0 THEN result_r ELSE 0 END) / nullif(abs(sum(CASE WHEN result_r < 0 THEN result_r ELSE 0 END)),0))::numeric,3),0), coalesce(round(avg(mfe_r)::numeric,4),0), coalesce(round(avg(mae_r)::numeric,4),0) FROM h GROUP BY horizon ORDER BY CASE horizon WHEN '1h' THEN 1 WHEN '3h' THEN 2 WHEN '6h' THEN 3 WHEN '12h' THEN 4 WHEN '24h' THEN 5 ELSE 99 END;")
EOF
[ -z "$OUTCOME_HORIZON_ROWS" ] && OUTCOME_HORIZON_ROWS="<tr><td colspan='8'>Aucun horizon resolu sur cette periode</td></tr>"

OUTCOME_CONTEXT_ROWS=""
while IFS='|' read -r group_name item resolved positive avg_r sum_r pf_r; do
  [ -z "$group_name" ] && continue
  OUTCOME_CONTEXT_ROWS="${OUTCOME_CONTEXT_ROWS}<tr><td>${group_name}</td><td>$(printf '%s' "$item" | esc)</td><td class='num'>${resolved}</td><td class='num'>${positive}</td><td class='num'>${avg_r}</td><td class='num'>${sum_r}</td><td class='num'>${pf_r}</td></tr>"
done <<EOF
$(PG "WITH r AS (SELECT * FROM v_shadow_resolved WHERE signal_ingest >= now() - interval '$INT'), x AS (
  SELECT 'Session' group_name, session item, result_r FROM r
  UNION ALL SELECT 'Regime', regime, result_r FROM r
  UNION ALL SELECT 'TC', tc_alignment, result_r FROM r
  UNION ALL SELECT 'IA', ai_verdict, result_r FROM r
) SELECT group_name, coalesce(item,'inconnu'), count(*), count(*) FILTER (WHERE result_r > 0), coalesce(round(avg(result_r)::numeric,4),0), coalesce(round(sum(result_r)::numeric,4),0), coalesce(round((sum(CASE WHEN result_r > 0 THEN result_r ELSE 0 END) / nullif(abs(sum(CASE WHEN result_r < 0 THEN result_r ELSE 0 END)),0))::numeric,3),0) FROM x GROUP BY group_name,item ORDER BY group_name, sum(result_r) DESC NULLS LAST;")
EOF
[ -z "$OUTCOME_CONTEXT_ROWS" ] && OUTCOME_CONTEXT_ROWS="<tr><td colspan='7'>Aucun contexte resolu sur cette periode</td></tr>"

SMC_WHIPLASH_ROWS=""
while IFS='|' read -r grp resolved positive avg_r sum_r pf_r; do
  [ -z "$grp" ] && continue
  SMC_WHIPLASH_ROWS="${SMC_WHIPLASH_ROWS}<tr><td>$(printf '%s' "$grp" | esc)</td><td class='num'>${resolved}</td><td class='num'>${positive}</td><td class='num'>${avg_r}</td><td class='num'>${sum_r}</td><td class='num'>${pf_r}</td></tr>"
done <<EOF
$(PG "SELECT * FROM v_shadow_kpi_by_whiplash ORDER BY sum_r DESC NULLS LAST LIMIT 12;")
EOF
[ -z "$SMC_WHIPLASH_ROWS" ] && SMC_WHIPLASH_ROWS="<tr><td colspan='6'>Aucune donnee whiplash</td></tr>"

SMC_OBOTE_ROWS=""
while IFS='|' read -r grp resolved positive avg_r sum_r pf_r; do
  [ -z "$grp" ] && continue
  SMC_OBOTE_ROWS="${SMC_OBOTE_ROWS}<tr><td>$(printf '%s' "$grp" | esc)</td><td class='num'>${resolved}</td><td class='num'>${positive}</td><td class='num'>${avg_r}</td><td class='num'>${sum_r}</td><td class='num'>${pf_r}</td></tr>"
done <<EOF
$(PG "SELECT * FROM v_shadow_kpi_by_ob_ote ORDER BY sum_r DESC NULLS LAST LIMIT 12;")
EOF
[ -z "$SMC_OBOTE_ROWS" ] && SMC_OBOTE_ROWS="<tr><td colspan='6'>Aucune donnee OB/OTE</td></tr>"

SMC_FVG_ROWS=""
while IFS='|' read -r grp resolved positive avg_r sum_r pf_r; do
  [ -z "$grp" ] && continue
  SMC_FVG_ROWS="${SMC_FVG_ROWS}<tr><td>$(printf '%s' "$grp" | esc)</td><td class='num'>${resolved}</td><td class='num'>${positive}</td><td class='num'>${avg_r}</td><td class='num'>${sum_r}</td><td class='num'>${pf_r}</td></tr>"
done <<EOF
$(PG "SELECT * FROM v_shadow_kpi_by_fvg ORDER BY sum_r DESC NULLS LAST LIMIT 12;")
EOF
[ -z "$SMC_FVG_ROWS" ] && SMC_FVG_ROWS="<tr><td colspan='6'>Aucune donnee FVG</td></tr>"

SMC_AMD_ROWS=""
while IFS='|' read -r grp resolved positive avg_r sum_r pf_r; do
  [ -z "$grp" ] && continue
  SMC_AMD_ROWS="${SMC_AMD_ROWS}<tr><td>$(printf '%s' "$grp" | esc)</td><td class='num'>${resolved}</td><td class='num'>${positive}</td><td class='num'>${avg_r}</td><td class='num'>${sum_r}</td><td class='num'>${pf_r}</td></tr>"
done <<EOF
$(PG "SELECT * FROM v_shadow_kpi_by_amd ORDER BY sum_r DESC NULLS LAST LIMIT 12;")
EOF
[ -z "$SMC_AMD_ROWS" ] && SMC_AMD_ROWS="<tr><td colspan='6'>Aucune donnee AMD</td></tr>"

SMC_REGIME_SETUP_ROWS=""
while IFS='|' read -r regime setup resolved positive avg_r sum_r pf_r; do
  [ -z "$regime" ] && continue
  SMC_REGIME_SETUP_ROWS="${SMC_REGIME_SETUP_ROWS}<tr><td>$(printf '%s' "$regime" | esc)</td><td>$(printf '%s' "$setup" | esc)</td><td class='num'>${resolved}</td><td class='num'>${positive}</td><td class='num'>${avg_r}</td><td class='num'>${sum_r}</td><td class='num'>${pf_r}</td></tr>"
done <<EOF
$(PG "SELECT * FROM v_shadow_kpi_by_regime_setup LIMIT 12;")
EOF
[ -z "$SMC_REGIME_SETUP_ROWS" ] && SMC_REGIME_SETUP_ROWS="<tr><td colspan='7'>Aucune donnee regime/setup</td></tr>"

RR_ROWS=""
while IFS='|' read -r ctx item resolved winners win_rate avg_rr required_rr expectancy verdict; do
  [ -z "$ctx" ] && continue
  RR_ROWS="${RR_ROWS}<tr><td>${ctx}</td><td>$(printf '%s' "$item" | esc)</td><td class='num'>${resolved}</td><td class='num'>${winners}</td><td class='num'>${win_rate}%</td><td class='num'>${avg_rr}</td><td class='num'>${required_rr}</td><td class='num'>${expectancy}</td><td>${verdict}</td></tr>"
done <<EOF
$(PG "WITH base AS (
  SELECT 'GLOBAL' context_type, 'ALL' context_value, planned_rr, result_r FROM v_shadow_resolved WHERE signal_ingest >= now() - interval '$INT'
  UNION ALL SELECT 'SYMBOL', symbol, planned_rr, result_r FROM v_shadow_resolved WHERE signal_ingest >= now() - interval '$INT'
  UNION ALL SELECT 'REGIME', regime, planned_rr, result_r FROM v_shadow_resolved WHERE signal_ingest >= now() - interval '$INT'
  UNION ALL SELECT 'TC', tc_alignment, planned_rr, result_r FROM v_shadow_resolved WHERE signal_ingest >= now() - interval '$INT'
), agg AS (
  SELECT context_type, context_value, count(*) resolved, count(*) FILTER (WHERE result_r > 0) winners,
         (count(*) FILTER (WHERE result_r > 0))::numeric / nullif(count(*),0) win_rate,
         avg(planned_rr) avg_rr, avg(result_r) expectancy
  FROM base GROUP BY context_type, context_value
) SELECT context_type, context_value, resolved, winners,
         coalesce(round(win_rate*100,2)::text,'0'),
         coalesce(round(avg_rr,3)::text,'0'),
         coalesce(round(((1-win_rate)/nullif(win_rate,0)),3)::text,'n/a'),
         coalesce(round(expectancy,4)::text,'0'),
         CASE WHEN win_rate IS NULL OR win_rate=0 THEN 'NO_WIN' WHEN expectancy>0 THEN 'PROFIT' WHEN expectancy=0 THEN 'BREAK_EVEN' ELSE 'LOSS' END
  FROM agg
  ORDER BY CASE context_type WHEN 'GLOBAL' THEN 0 WHEN 'SYMBOL' THEN 1 WHEN 'REGIME' THEN 2 WHEN 'TC' THEN 3 ELSE 9 END, expectancy DESC NULLS LAST
  LIMIT 40;")
EOF
[ -z "$RR_ROWS" ] && RR_ROWS="<tr><td colspan='9'>Aucun signal resolu sur cette periode</td></tr>"

LATEST_ROWS=""
while IFS='|' read -r seen ea sym dir reason risk verdict note context; do
  [ -z "$seen" ] && continue
  label="$(reason_label "$reason" | esc)"
  ctx="$(printf '%s' "$context" | esc)"
  LATEST_ROWS="${LATEST_ROWS}<tr><td>${seen}</td><td>$(printf '%s' "$ea" | esc)</td><td>$(printf '%s' "$sym" | esc)</td><td>${dir}</td><td>${label}</td><td class='num'>${risk}</td><td>${verdict:-}</td><td class='num'>${note:-}</td></tr><tr class='context'><td colspan='8'>${ctx}</td></tr>"
done <<EOF
$(PG "SELECT to_char(ingest_at,'YYYY-MM-DD HH24:MI'), ea, symbol, dir, reason, coalesce(risk_pct::text,''), coalesce(ai_verdict,''), coalesce(ai_note::text,''), left(regexp_replace(coalesce(ea_context,''),'[[:space:]]+',' ','g'),260) FROM forward_trades WHERE $Q ORDER BY ingest_at DESC LIMIT 12;")
EOF
[ -z "$LATEST_ROWS" ] && LATEST_ROWS="<tr><td colspan='8'>Aucun evenement recent</td></tr>"

HEALTH_ROWS=$(docker exec "$MT5_CONTAINER" bash -lc "
CF='$COMMON'
now=\$(date +%s)
base_files='ZONE_LIVE.txt STRATEGY_HEALTH.txt TC_FETCH_STATUS.txt AI_NEWS.txt AI_MACRO.txt'
dynamic_files=\$(find \"\$CF\" -maxdepth 1 -type f \( -name 'AI_RISK_*.txt' -o -name 'AIWHY_*.txt' -o -name 'AI_TC_*.txt' -o -name 'AI_TC_DETAIL_*.txt' -o -name 'AI_TV_*.txt' \) -exec basename {} \; 2>/dev/null | sort | head -80)
for f in \$base_files \$dynamic_files; do
  p=\"\$CF/\$f\"
  if [ -f \"\$p\" ]; then
    age=\$((now-\$(stat -c %Y \"\$p\" 2>/dev/null || echo now)))
    val=\$(head -c 120 \"\$p\" | tr '\r\n' ' ')
    val=\${val//&/&amp;}; val=\${val//</&lt;}; val=\${val//>/&gt;}
    status=OK
    maxage=21600
    case \"\$f\" in
      ZONE_LIVE.txt) maxage=0 ;;
      AI_NEWS.txt) maxage=1800 ;;
      AI_TV_*.txt) maxage=7200 ;;
      AI_TC_*.txt|AI_TC_DETAIL_*.txt) maxage=43200 ;;
    esac
    [ \"\$maxage\" -gt 0 ] && [ \"\$age\" -gt \"\$maxage\" ] && status=ANCIEN
    echo \"\$val\" | grep -qi 'freshness=old\|freshness=stale' && status=PUBLICATION_ANCIENNE
    printf '<tr><td>%s</td><td class=\"num\">%ss</td><td>%s</td><td>%s</td></tr>\n' \"\$f\" \"\$age\" \"\$status\" \"\$val\"
  else
    if [ \"\$f\" = ZONE_LIVE.txt ]; then
      printf '<tr><td>%s</td><td class=\"num\">-</td><td>SHADOW SUR</td><td>absent = aucun ordre</td></tr>\n' \"\$f\"
    else
      printf '<tr><td>%s</td><td class=\"num\">-</td><td>MANQUANT</td><td>-</td></tr>\n' \"\$f\"
    fi
  fi
done
" 2>/dev/null)
[ -z "$HEALTH_ROWS" ] && HEALTH_ROWS="<tr><td colspan='4'>Sante fichiers indisponible</td></tr>"

CRON_ROWS=""
if [ -s "$EVENT_LOG" ]; then
  while IFS=$'\t' read -r ts utc label status rc dur cmd tail; do
    [ -z "$label" ] && continue
    [ "$ts" -lt $((NOW-24*3600)) ] 2>/dev/null && continue
    role="$(role_of "$label" | esc)"
    CRON_ROWS="${CRON_ROWS}<tr><td>${utc}</td><td>$(printf '%s' "$label" | esc)</td><td>${role}</td><td>${status}</td><td class='num'>${dur}s</td></tr>"
  done < <(tail -n 40 "$EVENT_LOG" 2>/dev/null)
fi
[ -z "$CRON_ROWS" ] && CRON_ROWS="<tr><td colspan='5'>Aucune execution de script enregistree sur 24h.</td></tr>"

HTML="<!doctype html>
<html><head><meta charset='UTF-8'>
<style>
body{margin:0;background:#eef2f5;font-family:Segoe UI,Arial,sans-serif;color:#26323f}
.wrap{max-width:920px;margin:0 auto;padding:28px 14px}
.hero{background:#11324d;color:#fff;padding:28px 30px;border-radius:14px 14px 0 0}
.hero small{color:#b9d0df;text-transform:uppercase;letter-spacing:1.5px}
.hero h1{margin:6px 0 0;font-size:28px}
.panel{background:#fff;padding:24px 30px;border:1px solid #dde6ee;border-top:0}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:0 0 22px}
.card{background:#f7fafc;border:1px solid #e4ebf2;border-radius:10px;padding:15px}
.card b{display:block;font-size:26px;margin-top:4px;color:#12324e}
.ok b{color:#16834a}.warn b{color:#b16a00}.bad b{color:#c33a32}
h2{font-size:18px;margin:24px 0 10px;color:#12324e}
h3{font-size:14px;margin:16px 0 8px;color:#12324e}
table{width:100%;border-collapse:collapse;border:1px solid #e2e9f0;border-radius:8px;overflow:hidden;font-size:13px}
th{background:#12324e;color:#dcebf4;text-align:left;padding:10px}
td{padding:9px 10px;border-top:1px solid #e8eef4;vertical-align:top}
.num{text-align:right;font-variant-numeric:tabular-nums}
.context td{background:#f8fafc;color:#607080;font-size:12px}
.foot{background:#f7fafc;color:#748493;font-size:12px;padding:18px 30px;border:1px solid #dde6ee;border-top:0;border-radius:0 0 14px 14px}
@media(max-width:720px){.grid{grid-template-columns:repeat(2,1fr)}.wrap{padding:10px}.panel,.hero,.foot{padding:18px}}
</style></head>
<body><div class='wrap'>
<div class='hero'><small>OMNI shadow</small><h1>Rapport ${TITLE}</h1><div>Genere le ${DATE}. Lecture seule: aucun ordre n'est active par ce rapport.</div></div>
<div class='panel'>
<h2>Moteur Zone actuel</h2>
<div style='color:#607080;font-size:12px;margin:0 0 10px'>Chaque scenario est rejoue sur les bougies du broker. Une annulation interdit tout remplissage posterieur; un trade deja rempli continue jusqu'a son resultat.</div>
<div class='grid'>
<div class='card'>Scenarios crees<b>${ZTOTAL}</b></div>
<div class='card warn'>En attente<b>${ZPENDING}</b></div>
<div class='card'>Non remplis<b>${ZCANCEL}</b></div>
<div class='card ok'>Resultats connus<b>${ZRESOLVED}</b></div>
<div class='card ok'>Gagnants<b>${ZWINS}</b></div>
<div class='card bad'>Stops touches<b>${ZSL}</b></div>
<div class='card'>Somme en R<b>${ZSUM}</b></div>
<div class='card'>PF theorique<b>${ZPF}</b></div>
</div>
<table><tr><th>Paire</th><th>Moteur</th><th class='num'>Crees</th><th class='num'>Resolus</th><th class='num'>Gagnants</th><th class='num'>Non remplis</th><th class='num'>Attente</th><th class='num'>Moy. R</th><th class='num'>Somme R</th><th class='num'>PF</th></tr>${ZONE_PAIR_ROWS}</table>
<h3>Trades reels par session de remplissage</h3>
<div style='color:#607080;font-size:12px;margin:0 0 10px'>Mesure descriptive. Le dosage des lots ne change qu'apres assez de trades dans la meme strategie, le meme horizon et la meme session.</div>
<table><tr><th>Session</th><th class='num'>Trades</th><th class='num'>Gagnants</th><th class='num'>Reussite %</th><th class='num'>Moy. R</th><th class='num'>Somme R</th><th class='num'>PF</th><th class='num'>P&amp;L</th><th class='num'>Risque moy. %</th></tr>${ZONE_LIVE_SESSION_ROWS}</table>
<h3>Disponibilite des briques lors des scenarios Zone</h3>
<table><tr><th>Source</th><th>Etat enregistre</th><th class='num'>Scenarios</th><th class='num'>Resolus</th><th class='num'>Moy. R</th></tr>${ZONE_SOURCE_ROWS}</table>
<h3>Comparaison des plans sur les memes signaux</h3>
<table><tr><th>Plan</th><th>Origine</th><th class='num'>Observes</th><th class='num'>Finis</th><th class='num'>Gagnants</th><th class='num'>Moy. R</th><th class='num'>Somme R</th><th class='num'>PF</th><th class='num'>R ouvert</th></tr>${ZONE_VARIANT_ROWS}</table>
<h3>Avis DeepSeek en Shadow</h3>
<table><tr><th>Verdict</th><th>Qualite des donnees</th><th class='num'>Scenarios</th><th class='num'>Note</th><th class='num'>Poids propose</th><th class='num'>Renfort admissible</th></tr>${ZONE_AI_ROWS}</table>
<h3>Les avis IA ont-ils eu raison ?</h3>
<table><tr><th>Verdict</th><th>Action proposee</th><th class='num'>Resolus</th><th class='num'>Gagnants</th><th class='num'>Reussite %</th><th class='num'>Moy. R</th><th class='num'>Somme R</th><th class='num'>PF</th></tr>${ZONE_AI_RESULT_ROWS}</table>

<h2>Ancien moteur instrumente</h2>
<div class='grid'>
<div class='card ok'>Signaux observes<b>${OBS}</b></div>
<div class='card'>Bougies sans signal<b>${NOSIG}</b></div>
<div class='card warn'>Signaux bloques<b>${BLOCKS}</b></div>
<div class='card bad'>Alertes donnees<b>${ERRORS}</b></div>
<div class='card'>Plans calcules<b>${DIAG}</b></div>
<div class='card'>Erreurs observation<b>${OBSERR}</b></div>
<div class='card'>Note IA moyenne<b>${AINOTE}/10</b></div>
<div class='card'>News proches<b>${NEWSN}</b></div>
</div>

<h2>Valeur theorique des signaux</h2>
<div class='grid'>
<div class='card ok'>Signaux resolus<b>${RESOLVED}</b></div>
<div class='card'>Signaux positifs<b>${POSITIVE}</b></div>
<div class='card warn'>Somme en R<b>${SUM_R}</b></div>
<div class='card'>PF theorique<b>${PF_R}</b></div>
</div>
<table><tr><th>Paire</th><th class='num'>Resolus</th><th class='num'>Positifs</th><th class='num'>Moyenne R</th><th class='num'>Somme R</th><th class='num'>PF</th></tr>${OUTCOME_PAIR_ROWS}</table>

<h2>Horizons et qualite du mouvement</h2>
<table><tr><th>Horizon</th><th class='num'>Signaux</th><th class='num'>Positifs</th><th class='num'>Moyenne R</th><th class='num'>Somme R</th><th class='num'>PF</th><th class='num'>Meilleur passage</th><th class='num'>Pire passage</th></tr>${OUTCOME_HORIZON_ROWS}</table>

<h2>Conditions qui aident ou degradent</h2>
<table><tr><th>Famille</th><th>Condition</th><th class='num'>Resolus</th><th class='num'>Positifs</th><th class='num'>Moyenne R</th><th class='num'>Somme R</th><th class='num'>PF</th></tr>${OUTCOME_CONTEXT_ROWS}</table>

<h2>Mesure SMC / whiplash (signaux instrumentes)</h2>
<div style='color:#607080;font-size:12px;margin:0 0 10px'>Les lignes UNKNOWN_LEGACY correspondent aux signaux d'avant l'instrumentation du 06/07 ; les groupes se rempliront au fil de la semaine 2.</div>
<h3>Whiplash</h3>
<table><tr><th>Whiplash</th><th class='num'>Resolus</th><th class='num'>Positifs</th><th class='num'>Moyenne R</th><th class='num'>Somme R</th><th class='num'>PF</th></tr>${SMC_WHIPLASH_ROWS}</table>
<h3>OB / OTE</h3>
<table><tr><th>OB / OTE</th><th class='num'>Resolus</th><th class='num'>Positifs</th><th class='num'>Moyenne R</th><th class='num'>Somme R</th><th class='num'>PF</th></tr>${SMC_OBOTE_ROWS}</table>
<h3>FVG</h3>
<table><tr><th>FVG</th><th class='num'>Resolus</th><th class='num'>Positifs</th><th class='num'>Moyenne R</th><th class='num'>Somme R</th><th class='num'>PF</th></tr>${SMC_FVG_ROWS}</table>
<h3>Phase AMD</h3>
<table><tr><th>AMD</th><th class='num'>Resolus</th><th class='num'>Positifs</th><th class='num'>Moyenne R</th><th class='num'>Somme R</th><th class='num'>PF</th></tr>${SMC_AMD_ROWS}</table>
<h3>Regime x Setup</h3>
<table><tr><th>Regime</th><th>Setup</th><th class='num'>Resolus</th><th class='num'>Positifs</th><th class='num'>Moyenne R</th><th class='num'>Somme R</th><th class='num'>PF</th></tr>${SMC_REGIME_SETUP_ROWS}</table>

<h2>Winrate et ratio risque/recompense</h2>
<table><tr><th>Famille</th><th>Condition</th><th class='num'>Resolus</th><th class='num'>Gagnants</th><th class='num'>Winrate</th><th class='num'>RR moyen</th><th class='num'>RR requis</th><th class='num'>Esperance R</th><th>Verdict</th></tr>${RR_ROWS}</table>

<h2>Ce qui s'est passe</h2>
<table><tr><th>Evenement</th><th class='num'>Nombre</th></tr>${REASON_ROWS}</table>

<h2>Activite par paire</h2>
<table><tr><th>EA</th><th>Paire</th><th class='num'>Evenements</th><th class='num'>Signaux</th><th class='num'>Bloques</th><th class='num'>Note IA</th></tr>${PAIR_ROWS}</table>

<h2>Derniers evenements</h2>
<table><tr><th>Heure</th><th>EA</th><th>Paire</th><th>Sens</th><th>Decision</th><th class='num'>Risque %</th><th>Avis IA</th><th class='num'>Note</th></tr>${LATEST_ROWS}</table>

<h2>Sante des donnees IA et TC</h2>
<table><tr><th>Fichier</th><th class='num'>Age</th><th>Etat</th><th>Valeur courte</th></tr>${HEALTH_ROWS}</table>

<h2>Scripts et cron</h2>
<table><tr><th>Heure</th><th>Script</th><th>Role simple</th><th>Etat</th><th class='num'>Duree</th></tr>${CRON_ROWS}</table>
</div>
<div class='foot'>OBS_SIGNAL = signal observe sans ordre. NO_SIGNAL = OMNI n'a rien trouve sur la bougie. BLOCK = garde de securite ou filtre. Le plan TC est utilise seulement si ses donnees sont fraiches, proches du prix et coherentes.</div>
</div></body></html>"

MAIL="/tmp/digest_shadow_${PERIOD}.eml"
{
  printf 'From: Rapport OMNI <%s>\r\n' "$SMTP_USER"
  printf 'To: %s\r\n' "$SMTP_TO"
  printf 'Subject: [OMNI SHADOW] Rapport %s - %s\r\n' "$LABEL" "$DATE"
  printf 'MIME-Version: 1.0\r\n'
  printf 'Content-Type: text/html; charset=UTF-8\r\n\r\n'
  printf '%s\r\n' "$HTML"
} > "$MAIL"

curl -fsS --max-time 30 --url "smtps://$SMTP_HOST:$SMTP_PORT" --ssl-reqd \
  --mail-from "$SMTP_USER" --mail-rcpt "$SMTP_TO" \
  --user "$SMTP_USER:$SMTP_PASS" -T "$MAIL"
RC=$?
echo "digest_shadow($PERIOD) exit=$RC"
rm -f "$MAIL"
exit "$RC"
