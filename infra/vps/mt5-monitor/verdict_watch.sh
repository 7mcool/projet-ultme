#!/bin/bash
# verdict_watch.sh — Veilleur de verdicts (2026-07-07, demande utilisateur :
# "previens-moi si un verdict tombe").
# Alerte Telegram UNE SEULE FOIS quand un n de jugement PRE-ENREGISTRE est atteint.
# Protocole anti-surajustement : les seuils ci-dessous sont fixes a l'avance et ne
# doivent pas etre modifies en cours de proces. Etat anti-doublon : verdict_state/<id>.
# Cron : 1x/jour a 06:50 UTC (avant le digest de 07:05).
set -u
cd /opt/mt5-monitor
[ -f monitor.env ] && . ./monitor.env
STATE=/opt/mt5-monitor/verdict_state
mkdir -p "$STATE"

PGC() { docker exec trading-pg-db-1 psql -U trading -d trading -X -A -t -c "$1" 2>/dev/null; }
tg() {
  local token="${TELEGRAM_BOT_TOKEN:-${TELEGRAM_TOKEN:-}}" chats="${TELEGRAM_CHAT_ID:-${TELEGRAM_CHAT:-}}" chat
  if [ -z "$token" ] || [ -z "$chats" ]; then echo "[verdict] telegram non configure" >&2; return 0; fi
  for chat in $(printf '%s' "$chats" | tr ',;' '  '); do
    [ -z "$chat" ] && continue
    curl -sS --max-time 15 --retry 2 "https://api.telegram.org/bot$token/sendMessage" \
      -d chat_id="$chat" -d parse_mode=HTML --data-urlencode "text=$1" >/dev/null 2>&1
  done
}

RES="status IN ('TP_HIT','SL_HIT','EXPIRED','BOTH_HIT_SAME_BAR')"

# check <id> <seuil> <n_actuel> <titre> <detail>
check() {
  local id="$1" need="$2" n="$3" titre="$4" detail="$5"
  [ -f "$STATE/$id" ] && return 0
  case "$n" in ''|*[!0-9]*) return 0;; esac
  echo "[verdict] $id : n=$n / seuil=$need"
  if [ "$n" -ge "$need" ]; then
    tg "⚖️ <b>VERDICT PRET : $titre</b>
n = $n (seuil pre-enregistre $need atteint)
$detail
→ Demande le bilan a Claude pour trancher (decision consciente, rien d'automatique)."
    date -u +%Y-%m-%dT%H:%M:%SZ > "$STATE/$id"
    echo "[verdict] ALERTE ENVOYEE : $id"
  fi
}

# 1. TC_ALIGNED : le seul segment positif du flux (PF 1.158 au 07/07, n=52)
row=$(PGC "SELECT * FROM v_shadow_kpi_by_tc_alignment;" | awk -F'|' '$1=="TC_ALIGNED"{print; exit}')
n=$(printf '%s' "$row" | awk -F'|' '{print $2}')
check tc_aligned_100 100 "${n:-0}" "TC ALIGNE (contexte S1 + live)" "Ligne vue (bucket|n|pos|avg|sum|pf) : $row"

# 2. Plans B/C vs A : selection adverse presumee (A dominait au 07/07)
n=$(PGC "SELECT filled FROM v_shadow_kpi_by_entry_plan WHERE entry_plan='PLAN_B';")
det=$(PGC "SELECT entry_plan||' fill='||coalesce(fill_rate_pct,0)||'% avg_fill='||coalesce(avg_r_per_fill,0)||' avg_sig='||coalesce(avg_r_per_signal,0)||' pf='||coalesce(pf_r,0) FROM v_shadow_kpi_by_entry_plan ORDER BY entry_plan;")
check entry_plans_150 150 "${n:-0}" "PLANS A/B/C (marche vs limites pullback)" "$det"

# 2b. Plan D (v2.14, STOP en cassure, PRE-ENREGISTRE le 14/07 AVANT toute donnee) :
#     seuil symetrique du proces B (filled>=150). Question posee : le stop-entry
#     bat-il le marche immediat (A) la ou le limit (B) perdait par selection adverse ?
n=$(PGC "SELECT filled FROM v_shadow_kpi_by_entry_plan WHERE entry_plan='PLAN_D';")
det=$(PGC "SELECT entry_plan||' fill='||coalesce(fill_rate_pct,0)||'% avg_fill='||coalesce(avg_r_per_fill,0)||' avg_sig='||coalesce(avg_r_per_signal,0)||' pf='||coalesce(pf_r,0) FROM v_shadow_kpi_by_entry_plan ORDER BY entry_plan;")
check entry_plan_d_150 150 "${n:-0}" "PLAN D STOP-CASSURE (vs A marche et B limit)" "$det"

# 3. SCALP live : confirmation finale du proces (banc H4 + banc M15 deja negatifs)
n=$(PGC "SELECT count(*) FROM shadow_outcomes WHERE $RES AND ea_context LIKE '%setup_family=SCALP%';")
det=$(PGC "SELECT 'sum_r='||round(sum(result_r),2)||' pf='||coalesce(round(sum(result_r) FILTER (WHERE result_r>0)/nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3),0) FROM shadow_outcomes WHERE $RES AND ea_context LIKE '%setup_family=SCALP%';")
check scalp_live_100 100 "${n:-0}" "SCALP live (3e et dernier proces)" "$det"

# 4. Contre-biais H4 : DOWN+BUY / UP+SELL (toxique au 07/07 : -33.7R sur 45)
n=$(PGC "SELECT count(*) FROM shadow_outcomes WHERE $RES AND ((ea_context LIKE '%htf_bias=DOWN%' AND dir='BUY') OR (ea_context LIKE '%htf_bias=UP%' AND dir='SELL'));")
det=$(PGC "SELECT 'sum_r='||round(sum(result_r),2)||' avg='||round(avg(result_r),3) FROM shadow_outcomes WHERE $RES AND ((ea_context LIKE '%htf_bias=DOWN%' AND dir='BUY') OR (ea_context LIKE '%htf_bias=UP%' AND dir='SELL'));")
check htf_contra_100 100 "${n:-0}" "CONTRE-BIAIS H4 (candidat filtre n.2)" "$det"

# 5. fvg_mit=1 : TENSION banc (poison, -84R n=1011) vs live (+3.2R n=35 au 07/07)
n=$(PGC "SELECT count(*) FROM shadow_outcomes WHERE $RES AND ea_context LIKE '%fvg_mit=1%';")
det=$(PGC "SELECT 'sum_r='||round(sum(result_r),2)||' avg='||round(avg(result_r),3) FROM shadow_outcomes WHERE $RES AND ea_context LIKE '%fvg_mit=1%';")
check fvg_mit1_100 100 "${n:-0}" "FVG_MIT=1 (tension banc vs live)" "$det"

# 6. Whiplash=Y : TENSION banc (a bloquer) vs live (pas pire, n=26 au 07/07)
n=$(PGC "SELECT count(*) FROM shadow_outcomes WHERE $RES AND ea_context LIKE '%whiplash=Y%';")
det=$(PGC "SELECT 'sum_r='||round(sum(result_r),2)||' avg='||round(avg(result_r),3) FROM shadow_outcomes WHERE $RES AND ea_context LIKE '%whiplash=Y%';")
check whiplash_100 100 "${n:-0}" "WHIPLASH=Y (tension banc vs live)" "$det"

# 7. PROCES A/B DES PORTES (etape 3 plan de niveau, PRE-ENREGISTRE 14/07 AVANT les donnees ;
#    fenetre OOS >= 2026.07.15, vue v_shadow_gate_ab). Decision figee : adopter une variante
#    UNIQUEMENT si a n>=250 : avg_r NET > 0 avec t clusterise-jour >= 2 ET PF net >= 1.25.
#    Si aucune ne passe : la porte TC n'etait pas un edge — on le dit et retour Zone 1.
for g in GATE_V213 GATE_ALIGNED GATE_GOOD_FRESH; do
  n=$(PGC "SELECT n_resolved FROM v_shadow_gate_ab WHERE gate='$g';")
  det=$(PGC "SELECT gate||' n='||n_resolved||' avg_net='||coalesce(avg_r_net,0)||' pf_net='||coalesce(pf_net,0)||' jours='||coalesce(days_active,0) FROM v_shadow_gate_ab WHERE gate='$g';")
  check "gate_ab_${g}_250" 250 "${n:-0}" "PORTE $g (proces A/B OOS)" "$det"
done

# 8. ESCALADE REEL (etape 4) — REBRANCHE le 29/07 sur le BON journal.
#
#    CE QUI ETAIT CASSE : ce proces comptait `forward_trades`, le journal de l'ANCIEN EA. Ce journal
#    recoit encore les lignes de garde-fou, mais PLUS AUCUNE entree ni cloture depuis le 19/07 :
#    l'execution est passee au chemin zone, qui ecrit dans `omni_trades`. Le compteur etait donc
#    GELE a n=56 et n'aurait JAMAIS sonne — le palier d'escalade du risque etait en panne sans que
#    personne le sache. (Defaut annexe : `forward_trades.dt` est du TEXTE a formats melanges
#    — « 7.22 13:42 », « 2026.07.29 19:05 », certains avec BOM — donc le filtre dt>='2026.07.14'
#    etait de toute facon non fiable. Il disparait ici.)
#
#    LES PALIERS NE CHANGENT PAS. Ils datent du 14/07 et sont recopies mot pour mot : monter si
#    avg>=+0.10R ET maxDD<=14R ET winrate50>=40-43% ; stop si DD>14R ou WR<35%/50. Rebrancher une
#    source de donnees n'est pas renegocier un critere.
#
#    DECISION UTILISATEUR (29/07) « les deux, bien separes » : (a) une lecture INDICATIVE des trades
#    deja enregistres, affichee mais INTERDITE de justifier une hausse de risque (on les a deja
#    regardes ensemble : s'appuyer dessus serait du surajustement) ; (b) le VRAI proces, sur la
#    fenetre OOS >= 2026-07-30, seul autorise a decider d'une escalade.
ZTRADES="omni_trades WHERE status='CLOSED' AND result_r IS NOT NULL"
echo "[verdict] --- lecture INDICATIVE (in-sample, NE PEUT PAS justifier une hausse de risque) ---"
PGC "SELECT 'trades reels deja enregistres : n='||count(*)||' esperance='||round(avg(result_r)::numeric,3)||'R sum='||round(sum(result_r)::numeric,2)||'R argent='||coalesce(round((SELECT sum(profit) FROM omni_trades WHERE status='CLOSED')::numeric,2),0)||'USD' FROM $ZTRADES;"
n=$(PGC "SELECT count(*) FROM $ZTRADES AND closed_at >= '2026-07-30 00:00+00';")
det=$(PGC "SELECT 'n='||count(*)||' esperance='||coalesce(round(avg(result_r)::numeric,3),0)||'R sum='||coalesce(round(sum(result_r)::numeric,2),0)||'R gagnants='||count(*) FILTER (WHERE result_r>0)||' argent='||coalesce(round(sum(profit)::numeric,2),0)||'USD' FROM $ZTRADES AND closed_at >= '2026-07-30 00:00+00';")
check exec_reel_zone_100 100 "${n:-0}" "100 TRADES REELS DEMO (palier etape 4, journal zone, OOS)" "$det
Paliers du 14/07 INCHANGES : monter si avg>=+0.10R ET maxDD<=14R ET WR50>=40-43%.
Seule cette fenetre OOS peut justifier une hausse de risque — pas les trades anterieurs."

# 9. FILE DE RE-MESURE ONE-SHOT (etape 5, vue v_shadow_remeasure, donnees POST-etude >= 15/07) :
#    un test chacun, seuil ecrit AVANT la mesure, verdict binaire, pas de repechage.
PGC "SELECT candidat||'|'||seuil_n||'|'||n FROM v_shadow_remeasure;" | while IFS='|' read -r cand seuil nn; do
  [ -z "$cand" ] && continue
  det=$(PGC "SELECT candidat||' n='||n||' sum_r='||coalesce(sum_r,0)||' avg='||coalesce(avg_r,0)||' pf='||coalesce(pf,0) FROM v_shadow_remeasure WHERE candidat='$cand';")
  check "remeasure_$cand" "$seuil" "${nn:-0}" "RE-MESURE $cand (one-shot etape 5)" "$det"
done

# 10. EQUIVALENT TC VPS-NATIF (TradingView, PRE-ENREGISTRE 15/07 avant toute donnee) :
#     TV_ALIGNED = signe(rec_h1) concorde ET |rec_h1|>=0.10 ; verdict a n>=300 resolus joints.
n=$(PGC "SELECT count(*) FROM v_shadow_tv WHERE status IN ('TP_HIT','SL_HIT','EXPIRED','BOTH_HIT_SAME_BAR') AND tv_alignment <> 'TV_MISSING';")
det=$(PGC "SELECT tv_alignment||' n='||n||' avg='||coalesce(avg_r,0)||' pf='||coalesce(pf,0) FROM v_shadow_kpi_by_tv;" | paste -sd';' -)
check tv_join_300 300 "${n:-0}" "NOTES TRADINGVIEW (equivalent TC vps-natif)" "$det"

# 11. FLUX D'EXECUTION TV (pre-enregistre 15/07) — PROCES CLOS LE 29/07, SANS OBJET.
#
#     Il comptait les entrees portant `gate_src=TV` dans `forward_trades`. Cette etiquette
#     n'existe QUE dans l'ancien chemin d'execution, arrete depuis le 19/07. En architecture zone,
#     TV est une ANNOTATION qui ne commande aucune execution : il n'y a physiquement plus de « flux
#     d'execution TV » a juger. Le compteur etait gele a n=8 et n'aurait jamais sonne.
#
#     On ne le rebranche PAS sur le journal zone : ce serait inventer un flux qui n'existe pas.
#     La question « TV apporte-t-il quelque chose ? » se juge desormais comme annotation, sur
#     `omni_setups.shadow->>'tv'` — et la mesure du 29/07 dit qu'il est A L'ENVERS (TV- +25.8R
#     contre TV+ +7.0R sur n=628). Aucune alerte n'est due ici : rien a attendre, rien a trancher.
echo "[verdict] tv_exec_50 : PROCES CLOS (sans objet — le flux d'execution TV n'existe plus en architecture zone)"

# ─────────────────────────────────────────────────────────────────────────────────────────────
# PROCES DU MOTEUR ZONE (PRE-INSCRITS le 29/07 AVANT la fenetre OOS).
# Contrat complet, criteres figes : reports/PREREG_PROCES_20260729.md
# Fenetre OOS commune : setups crees a partir du 2026-07-30 00:00 UTC. Les setups anterieurs sont
# IN-SAMPLE et sont volontairement EXCLUS de ces comptages — c'est ce qui rend le verdict opposable.
# ─────────────────────────────────────────────────────────────────────────────────────────────
OOS="created_at >= '2026-07-30 00:00+00'"
VIVANT="tag = 'SHADOW démo — non prouvé'"
ZRES="result_r IS NOT NULL"

# 12. PROCES 1 — FILTRE DE SESSION (fin de seance toxique). Seuil n>=150 setups newyork resolus.
#     Adoption UNIQUEMENT si les 4 conditions du contrat passent : avg_r<=-0.05 ET pf<=0.90 ET le
#     retrait ameliore la somme R ET le phenomene est reparti sur >=5 jours distincts.
n=$(PGC "SELECT count(*) FROM omni_setups WHERE $ZRES AND $VIVANT AND $OOS AND shadow->>'session_utc'='newyork';")
det=$(PGC "SELECT coalesce(shadow->>'session_utc','?')||' n='||count(*)||' avg='||round(avg(result_r)::numeric,3)||' sum='||round(sum(result_r)::numeric,2)||' jours='||count(DISTINCT created_at::date) FROM omni_setups WHERE $ZRES AND $VIVANT AND $OOS GROUP BY 1 ORDER BY count(*) DESC;" | paste -sd' ; ' -)
check proces1_session_150 150 "${n:-0}" "PROCES 1 — FILTRE DE SESSION (newyork)" "$det
Contrat : reports/PREREG_PROCES_20260729.md — 4 conditions, aucune ne se negocie."

# 13. PROCES 2 — SCENARIO B (ordre STOP, NON ENSEIGNE). Seuil n>=250 setups B resolus en OOS.
#     Critere fige : PF >= 1.25 APRES glissement de 10 % du risque (donc PF brut >= ~1.53), et
#     toujours devant A. La ligne de detail donne DEJA le PF ajuste, pour ne pas juger sur le brut.
n=$(PGC "SELECT count(*) FROM omni_setups WHERE $ZRES AND $VIVANT AND $OOS AND shadow->>'scenario'='B';")
det=$(PGC "SELECT coalesce(shadow->>'scenario','?')||' n='||count(*)||' pf_brut='||coalesce(round((sum(result_r) FILTER (WHERE result_r>0)/nullif(abs(sum(result_r) FILTER (WHERE result_r<0)),0))::numeric,3),0)||' pf_slip10='||coalesce(round((0.9*count(*) FILTER (WHERE result_r>0))::numeric/nullif(1.1*count(*) FILTER (WHERE result_r<0),0),3),0)||' sum='||round(sum(result_r)::numeric,2) FROM omni_setups WHERE $ZRES AND $VIVANT AND $OOS GROUP BY 1 ORDER BY 1;" | paste -sd' ; ' -)
check proces2_scenario_b_250 250 "${n:-0}" "PROCES 2 — SCENARIO B (stop cassure)" "$det
Juger sur pf_slip10 (>=1.25), PAS sur le brut : un ordre STOP glisse, une limite non."

# 14. PROCES 3 — HIERARCHIE DU SCORE DE CONFIRMATION. La porte P1 elle-meme n'est PAS en proces
#     (mesuree bonne sur le scenario A : recale PF 0.60 vs admis PF 1.20). Ce qui est juge, c'est la
#     bande >=0.85 (CHoCH intrazone), seule bande NEGATIVE au 29/07. Seuil n>=120 en OOS.
n=$(PGC "SELECT count(*) FROM omni_setups WHERE $ZRES AND $VIVANT AND $OOS AND confirm_mode='price_action' AND confirm_score>=0.85;")
det=$(PGC "SELECT CASE WHEN confirm_score>=0.85 THEN 'CHoCH>=0.85' WHEN confirm_score>=0.5 THEN '0.50-0.84' ELSE '<0.50 (recale)' END||' n='||count(*)||' avg='||round(avg(result_r)::numeric,3)||' pf='||coalesce(round((sum(result_r) FILTER (WHERE result_r>0)/nullif(abs(sum(result_r) FILTER (WHERE result_r<0)),0))::numeric,3),0) FROM omni_setups WHERE $ZRES AND $VIVANT AND $OOS AND confirm_mode='price_action' GROUP BY 1 ORDER BY 1;" | paste -sd' ; ' -)
check proces3_choch_120 120 "${n:-0}" "PROCES 3 — CHoCH intrazone (bande >=0.85)" "$det
Si PF<1.00 a n>=120 : le CHoCH cesse d'etre la confirmation la plus forte (poids ramene a 0.5)."

echo "[verdict_watch] fin $(date -u +%H:%M:%SZ)"
