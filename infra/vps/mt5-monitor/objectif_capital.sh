#!/usr/bin/env bash
# objectif_capital.sh — LA BUTÉE D'OBJECTIF. Demande utilisateur du 2026-08-19 :
# « lance le bot et la boucle, on s'arrête quand on fera x100 ».
#
# CE QU'IL FAIT, et rien d'autre :
#   1. lit l'équité réelle du compte dans ACCT.txt (écrit par l'EA) ;
#   2. dit où on en est par rapport à l'objectif (jalons ×2, ×5, ×10, ×25, ×50, ×100) ;
#   3. quand l'objectif est ATTEINT : SÉCURISE — ferme tout et désarme l'exécution — puis prévient.
#
# POURQUOI UNE BUTÉE AUTOMATIQUE. Un objectif atteint et pas encaissé n'est pas un résultat,
# c'est une position ouverte. Le 19/08 le compte est passé de 468 $ à 1 766 $ puis 1 502 $ en cinq
# minutes SANS qu'un seul ordre change : seul le prix bougeait. Ce script existe pour que le
# franchissement de l'objectif produise un ACTE, pas une capture d'écran.
#
# CE QU'IL NE FAIT PAS : il n'ouvre rien, ne modifie aucun seuil de trading, ne relance rien.
# Il ne peut que STOPPER. C'est volontaire : une garde qui peut aussi démarrer n'est plus une garde.
#
# Réversible à la main : remettre ZONE_LIVE.txt à "1" et CLOSE_ALL.txt à "0".
set -u

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[ -f /opt/mt5-monitor/monitor.env ] && . /opt/mt5-monitor/monitor.env
TELEGRAM_BOT_TOKEN="${TELEGRAM_BOT_TOKEN:-${TELEGRAM_TOKEN:-}}"
TELEGRAM_CHAT_ID="${TELEGRAM_CHAT_ID:-${TELEGRAM_CHAT:-}}"
export TELEGRAM_BOT_TOKEN TELEGRAM_CHAT_ID
# shellcheck source=/dev/null
[ -f "$DIR/alert_lib.sh" ] && . "$DIR/alert_lib.sh"

COMMON="${COMMON_FILES:-/var/lib/docker/volumes/metatrader-5-umed_mt5-config/_data/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files}"
ETAT="${OBJECTIF_STATE:-/var/lib/mt5-monitor/objectif_capital.state}"

# Référence et objectif. DÉPART = solde au moment où la boucle a été lancée (2026-08-19, après la
# fermeture du panier). MULT = le multiple visé.
DEPART="${OBJECTIF_DEPART:-1524.10}"
MULT="${OBJECTIF_MULT:-100}"

mkdir -p "$(dirname "$ETAT")" 2>/dev/null || ETAT="/tmp/objectif_capital.state"

lire_equite() {
  # ACCT.txt : equity=...|balance=...|... — on prend l'équité (positions ouvertes comprises),
  # parce que c'est elle qui dit ce que le compte VAUT, pas ce qu'il a encaissé.
  [ -r "$COMMON/ACCT.txt" ] || return 1
  tr '|' '\n' < "$COMMON/ACCT.txt" | awk -F= '$1=="equity"{print $2; exit}'
}

eq="$(lire_equite)" || { echo "ACCT.txt illisible — rien fait (fail-safe)"; exit 0; }
case "$eq" in ''|*[!0-9.]*) echo "équité illisible ('$eq') — rien fait"; exit 0;; esac

cible=$(awk -v d="$DEPART" -v m="$MULT" 'BEGIN{printf "%.2f", d*m}')
mult_actuel=$(awk -v e="$eq" -v d="$DEPART" 'BEGIN{printf "%.3f", (d>0)? e/d : 0}')
pct=$(awk -v e="$eq" -v c="$cible" 'BEGIN{printf "%.4f", (c>0)? 100*e/c : 0}')

# ── Jalons : on ne crie qu'au FRANCHISSEMENT, jamais en boucle ────────────────────────────────
dernier_jalon=0
[ -r "$ETAT" ] && dernier_jalon="$(awk -F= '$1=="jalon"{print $2}' "$ETAT" 2>/dev/null)"
[ -z "$dernier_jalon" ] && dernier_jalon=0

jalon_atteint=0
for j in 2 5 10 25 50; do
  if awk -v a="$mult_actuel" -v j="$j" 'BEGIN{exit !(a>=j)}'; then jalon_atteint="$j"; fi
done

if awk -v a="$jalon_atteint" -v d="$dernier_jalon" 'BEGIN{exit !(a>d)}'; then
  printf 'jalon=%s\n' "$jalon_atteint" > "$ETAT"
  if command -v tg >/dev/null 2>&1; then
    tg "🎯 <b>JALON ×${jalon_atteint} ATTEINT</b>
Équité : <b>${eq} \$</b> (départ ${DEPART} \$)
Objectif ×${MULT} = ${cible} \$ — <b>${pct} %</b> du chemin.
Le bot continue. La butée automatique ne se déclenche qu'à l'objectif."
  fi
  echo "JALON x${jalon_atteint} franchi (équité $eq)"
fi

# ── L'OBJECTIF ────────────────────────────────────────────────────────────────────────────────
if awk -v e="$eq" -v c="$cible" 'BEGIN{exit !(e>=c)}'; then
  # 1) FERMER : l'arrêt d'urgence de l'EA (positions + ordres en attente).
  printf '1' > "$COMMON/CLOSE_ALL.txt"
  # 2) DÉSARMER : plus aucune nouvelle pose, même si l'arrêt d'urgence est levé ensuite.
  printf '0' > "$COMMON/ZONE_LIVE.txt"
  # 3) Le panier reste neutralisé quoi qu'il arrive.
  printf '1' > "$COMMON/BASKET_OFF.txt"
  chown 911:911 "$COMMON/CLOSE_ALL.txt" "$COMMON/ZONE_LIVE.txt" "$COMMON/BASKET_OFF.txt" 2>/dev/null || true
  printf 'jalon=%s\natteint=%s\nequite=%s\n' "$MULT" "$(date -u +%FT%TZ)" "$eq" > "$ETAT"
  if command -v tg >/dev/null 2>&1; then
    tg "🏁 <b>OBJECTIF ×${MULT} ATTEINT — TOUT EST FERMÉ</b>
Équité : <b>${eq} \$</b> (départ ${DEPART} \$, soit ×${mult_actuel})
Positions fermées, ordres annulés, exécution désarmée.
Rien ne repartira sans ta décision : remets <code>ZONE_LIVE.txt</code> à 1 et <code>CLOSE_ALL.txt</code> à 0."
  fi
  echo "OBJECTIF ATTEINT (équité $eq >= $cible) — compte sécurisé et exécution désarmée"
  exit 0
fi

echo "équité=$eq  ×${mult_actuel}  objectif=${cible}\$ (${pct} % du chemin)"
exit 0
