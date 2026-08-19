#!/usr/bin/env bash
# objectif_journalier.sh — L'ÉCHELLE AUTOMATIQUE. Demande utilisateur du 2026-08-19 :
# « aujourd'hui on fait ×2, demain ×5, etc., si les résultats sont bons, et on pousse les
#   limites — puis convertir la croissance journalière en pourcentage aussi ».
#
# CE QU'IL FAIT, chaque jour, tout seul :
#   - à minuit UTC, il FERME la journée : croissance réalisée vs objectif du jour ;
#   - journée réussie  -> on MONTE d'un palier (objectif ET risque par trade) ;
#   - journée perdante -> on DESCEND d'un palier ;
#   - entre les deux   -> on reste ;
#   - il écrit les deux réglages dans BRAIN_OVERRIDES.json, que le cerveau relit à chaud.
#
# CE QU'IL FAUT AVOIR COMPRIS, ET QUI EST ÉCRIT ICI POUR NE PAS ÊTRE OUBLIÉ :
#   L'OBJECTIF NE FAIT QUE STOPPER. Il n'a jamais fait gagner un dollar : quand la croissance du
#   jour l'atteint, le bot arrête d'ouvrir pour la journée. Le SEUL levier qui change ce qu'une
#   journée peut produire, c'est le RISQUE PAR TRADE — d'où les deux colonnes de l'échelle.
#   Et le risque coupe DANS LES DEUX SENS : 10 pertes d'affilée font -18 % à 2 %, -40 % à 5 %,
#   -65 % à 10 %. Une série de 10 pertes sur un système à ~50 % de réussite n'est pas rare :
#   elle arrive environ une fois sur mille tirages de 10 trades.
#
# CE QU'IL NE FAIT PAS : il ne place aucun ordre, ne touche pas aux garde-fous de PERTE
# (perte du jour, série de pertes, drawdown), et ne peut jamais dépasser le plafond dur de l'EA.
set -u

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[ -f /opt/mt5-monitor/monitor.env ] && . /opt/mt5-monitor/monitor.env
TELEGRAM_BOT_TOKEN="${TELEGRAM_BOT_TOKEN:-${TELEGRAM_TOKEN:-}}"
TELEGRAM_CHAT_ID="${TELEGRAM_CHAT_ID:-${TELEGRAM_CHAT:-}}"
export TELEGRAM_BOT_TOKEN TELEGRAM_CHAT_ID
# shellcheck source=/dev/null
[ -f "$DIR/alert_lib.sh" ] && . "$DIR/alert_lib.sh"

COMMON="${COMMON_FILES:-/var/lib/docker/volumes/metatrader-5-umed_mt5-config/_data/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files}"
ETAT="${OBJECTIF_STATE:-/var/lib/mt5-monitor/objectif_journalier.state}"
OVERRIDES="${BRAIN_OVERRIDES:-$COMMON/tg_bridge/BRAIN_OVERRIDES.json}"

# ── L'ÉCHELLE. Deux colonnes par palier : objectif du jour (%) et risque par trade (%).
# On MONTE d'un palier après une journée réussie, on DESCEND après une journée perdante.
# Le dernier palier vise « ×2 dans la journée » : c'est le haut de ce qui est physiquement
# atteignable avec un stop. Au-delà, il n'y a plus de stratégie, il y a un pari sur une bougie.
# Le dernier risque (8 %) est CALÉ sur le plafond dur de l'EA (min(ZoneRiskPercentMax,
# RiskPercentMax) = 8 %). Mettre 10 ici ne servirait à rien : l'EA raboterait à 8 en silence,
# et l'échelle mentirait sur ce qu'elle applique.
OBJECTIFS=(  2   3   5   8  12  20  30  50 100)
RISQUES=(  1.0 1.5 2.0 3.0 4.0 5.0 6.0 7.0 8.0)
PALIER_MAX=$(( ${#OBJECTIFS[@]} - 1 ))
PALIER_DEPART="${PALIER_DEPART:-2}"          # palier 2 = objectif 5 %/jour, risque 2 % (état du 19/08)

mkdir -p "$(dirname "$ETAT")" 2>/dev/null || ETAT="/tmp/objectif_journalier.state"
mkdir -p "$(dirname "$OVERRIDES")" 2>/dev/null || true

lire_acct() { # $1 = champ
  [ -r "$COMMON/ACCT.txt" ] || return 1
  tr '|' '\n' < "$COMMON/ACCT.txt" | awk -F= -v k="$1" '$1==k{print $2; exit}'
}

etat_get() { awk -F= -v k="$1" '$1==k{print $2; exit}' "$ETAT" 2>/dev/null; }

ecrire_overrides() { # $1 = objectif %, $2 = risque %
  # La PERTE du jour suit le risque : 3 x le risque par trade = « 3 pertes -> pause » (charte).
  # Sans ça, à 2 % de risque, UNE perte atteignait le plafond de 2 % et fermait la journée :
  # l'échelle n'aurait jamais pu redescendre d'un palier, elle serait restée coincée en haut.
  python3 - "$OVERRIDES" "$1" "$2" <<'PYEOF'
import io, json, os, sys, time
p, obj, risque = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
stop = round(min(30.0, max(1.0, 3.0 * risque)), 2)
try:
    d = json.load(io.open(p, encoding="utf-8"))
    if not isinstance(d, dict):
        d = {}
except (OSError, ValueError):
    d = {}
d["strategy_daily_target_pct"] = obj
d["strategy_risk_pct_base"] = risque
d["strategy_daily_stop_pct"] = stop
d["_updated"] = int(time.time())
tmp = p + ".tmp"
with io.open(tmp, "w", encoding="utf-8") as f:      # écriture atomique : le cerveau relit toutes les 5 s
    f.write(json.dumps(d))
    f.flush()
    os.fsync(f.fileno())
os.replace(tmp, p)
try:
    os.chown(p, 911, 911)
except OSError:
    pass
print("overrides: objectif=%.1f%% risque=%.1f%% perte-jour=%.1f%%" % (obj, risque, stop))
PYEOF
}

eq="$(lire_acct equity)" || { echo "ACCT.txt illisible — rien fait (fail-safe)"; exit 0; }
case "$eq" in ''|*[!0-9.]*) echo "équité illisible ('$eq') — rien fait"; exit 0;; esac
bal="$(lire_acct balance)"; case "$bal" in ''|*[!0-9.]*) bal="$eq";; esac

jour="$(date -u +%F)"
jour_etat="$(etat_get jour)"
palier="$(etat_get palier)"; case "$palier" in ''|*[!0-9]*) palier="$PALIER_DEPART";; esac
ref="$(etat_get ref)";       case "$ref"    in ''|*[!0-9.]*) ref="";; esac

# ── PREMIER PASSAGE DU JOUR : on clôture la veille et on fait bouger l'échelle ────────────────
if [ "$jour_etat" != "$jour" ]; then
  message=""
  if [ -n "$ref" ] && [ -n "$jour_etat" ]; then
    croissance=$(awk -v e="$eq" -v r="$ref" 'BEGIN{printf "%.2f", (r>0)? 100*(e-r)/r : 0}')
    objectif="${OBJECTIFS[$palier]}"
    avant="$palier"
    if awk -v c="$croissance" -v o="$objectif" 'BEGIN{exit !(c>=o)}'; then
      [ "$palier" -lt "$PALIER_MAX" ] && palier=$((palier+1))
      verdict="✅ objectif ATTEINT"
    elif awk -v c="$croissance" 'BEGIN{exit !(c<0)}'; then
      [ "$palier" -gt 0 ] && palier=$((palier-1))
      verdict="🔻 journée perdante"
    else
      verdict="➖ journée positive mais sous l'objectif"
    fi
    message="📅 <b>JOURNÉE DU ${jour_etat} — CLÔTURE</b>
Croissance réelle : <b>${croissance} %</b>  (objectif ${objectif} %)
${verdict}
Palier ${avant} → <b>${palier}</b> : objectif <b>${OBJECTIFS[$palier]} %/jour</b>, risque <b>${RISQUES[$palier]} %/trade</b>"
  fi
  ref="$eq"
  printf 'jour=%s\npalier=%s\nref=%s\n' "$jour" "$palier" "$ref" > "$ETAT"
  ecrire_overrides "${OBJECTIFS[$palier]}" "${RISQUES[$palier]}"
  [ -n "$message" ] && command -v tg >/dev/null 2>&1 && tg "$message"
  echo "nouveau jour $jour — palier $palier (objectif ${OBJECTIFS[$palier]} %, risque ${RISQUES[$palier]} %), référence $ref"
  exit 0
fi

# ── EN COURS DE JOURNÉE : on ne fait que RÉ-AFFIRMER les réglages et dire où on en est ────────
# (ré-affirmer sert à quelque chose : si quelqu'un modifie le panneau ⚙️ à la main, l'échelle
#  reprend la main au tour suivant plutôt que de diverger en silence.)
ecrire_overrides "${OBJECTIFS[$palier]}" "${RISQUES[$palier]}" >/dev/null
croissance=$(awk -v e="$eq" -v r="$ref" 'BEGIN{printf "%.2f", (r>0)? 100*(e-r)/r : 0}')
echo "jour=$jour palier=$palier croissance=${croissance}% objectif=${OBJECTIFS[$palier]}% risque=${RISQUES[$palier]}% équité=$eq (solde $bal)"
exit 0
