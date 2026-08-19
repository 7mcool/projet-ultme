#!/usr/bin/env bash
# account_guard.sh - LA garde qui manquait : celle qui regarde le COMPTE.
#
# Constat du 21/07 : 18 surveillants tournaient, et AUCUN ne lisait l'etat du compte. Une serie de
# pertes, une chute d'equite, un risque engage anormal : rien n'aurait prevenu. C'etait le seul trou
# de surveillance qui touche l'ARGENT — les autres ne touchent que la mesure.
#
# Tout ce qu'il faut est deja ecrit par l'EA dans ACCT.txt, toutes les 15 s. Personne ne le lisait.
#
# Les seuils viennent des COURS, pas de mon avis :
#   - 3 pertes consecutives  -> DEEP_ALTI_SUPPORTS.md:528 « arreter de trader apres 3 trades
#     perdants consecutifs » (les cours donnent une plage 3-8 ; 3 est la valeur retenue, cf. charte) ;
#   - -2 % sur la journee    -> LA_METHODE_FORMATIONS.md:295 « arret de session a -2 % » ;
#   - risque engage          -> DEEP_GESTION_DU_RISQUE.md : 0,5-1 % par position, jamais > 3 %.
# Le drawdown (zdd) n'a pas de seuil enseigne : il est ici en INFORMATION, a un niveau volontairement
# haut, pour ne pas fabriquer une regle que les cours ne donnent pas.
#
# Cette garde ALERTE, elle ne decide rien : elle ne touche ni les ordres, ni les positions, ni le
# feed. Les garde-fous qui agissent restent dans l'EA (ancrage honnete : un seul acteur par sujet).
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/maintenance_lib.sh" 2>/dev/null || true
# shellcheck source=/dev/null
[ -f "$DIR/monitor.env" ] && . "$DIR/monitor.env" || true
# shellcheck source=/dev/null
. "$DIR/alert_lib.sh"

MT5_CONTAINER="${MT5_CONTAINER:-metatrader-5-umed-mt5-1}"
COMMON="${COMMON:-/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files}"

# Seuils (surchargeables depuis monitor.env, jamais en dur dans une decision).
STREAK_MAX="${ACCT_STREAK_MAX:-3}"          # pertes consecutives (cours : 3)
DAY_LOSS_MAX="${ACCT_DAY_LOSS_MAX:-2.0}"    # % de perte journaliere (cours : 2)
DAY_COMMITTED_MAX="${ACCT_DAY_COMMITTED_MAX:-7.0}" # pertes realisees + risque encore arme
RISK_MAX="${ACCT_RISK_MAX:-7.0}"            # % de risque total engage simultanement
DD_MAX="${ACCT_DD_MAX:-5.0}"                # % de baisse depuis le sommet (information)
STALE_MAX_S="${ACCT_STALE_MAX_S:-900}"      # ACCT.txt ecrit toutes les 15 s : 15 min = anormal

if type maintenance_active >/dev/null 2>&1 && maintenance_active; then
  echo "[account_guard] maintenance en cours -> surveillance suspendue"; exit 0
fi

raw="$(docker exec "$MT5_CONTAINER" sh -c "cat '$COMMON/ACCT.txt' 2>/dev/null" 2>/dev/null || true)"
if [ -z "$raw" ]; then
  # Pas d'ACCT.txt = on ne sait RIEN du compte. C'est un probleme en soi, pas un silence rassurant.
  alert_once "acct_absent" "🛑 <b>OMNI — l'état du compte n'est plus lisible</b>
Le fichier <code>ACCT.txt</code> est introuvable ou vide : impossible de surveiller les pertes, le risque engagé ou la baisse d'équité.
Tant que ça dure, <b>aucune garde de compte ne protège quoi que ce soit</b>." || true
  exit 0
fi
alert_clear "acct_absent" "✅ <b>OMNI</b> — l'état du compte est de nouveau lisible."

field() { printf '%s' "$raw" | tr '|' '\n' | awk -F= -v k="$1" '$1==k{print $2; exit}'; }
ge() { awk -v a="${1:-0}" -v b="${2:-0}" 'BEGIN{exit !(a+0 >= b+0)}'; }

equity="$(field equity)";       balance="$(field balance)"
day_loss="$(field zday_loss)";  [ -n "$day_loss" ] || day_loss="$(field day_loss_pct)"
day_committed="$(field zday_committed)"
zstreak="$(field zstreak)"
zdd="$(field zdd)"
acct_risk="$(field acct_committed)"; [ -n "$acct_risk" ] || acct_risk="$(field acct_risk)"
zpos="$(field zpos)";           zpending="$(field zpending)"
unbounded="$(field acct_unbounded)"
ea_day_loss_cap="$(field day_loss_cap)"
ea_day_committed_cap="$(field day_committed_cap)"
ea_risk_cap="$(field risk_cap)"
[ -z "$ea_day_loss_cap" ] || DAY_LOSS_MAX="$ea_day_loss_cap"
[ -z "$ea_day_committed_cap" ] || DAY_COMMITTED_MAX="$ea_day_committed_cap"
[ -z "$ea_risk_cap" ] || RISK_MAX="$ea_risk_cap"

# Fraicheur : un ACCT.txt fige donne des chiffres rassurants et FAUX.
age_s="$(docker exec "$MT5_CONTAINER" sh -c \
  "expr \$(date +%s) - \$(stat -c %Y '$COMMON/ACCT.txt' 2>/dev/null || echo 0)" 2>/dev/null || echo 0)"
if [ "${age_s:-0}" -gt "$STALE_MAX_S" ]; then
  alert_once "acct_stale" "🕰️ <b>OMNI — l'état du compte est figé</b>
<code>ACCT.txt</code> n'a pas bougé depuis <b>$((age_s / 60)) min</b> (il est écrit toutes les 15 s).
Les chiffres affichés sont périmés : la surveillance du compte travaille à l'aveugle." || true
else
  alert_clear "acct_stale" ""
fi

problems=0

# 1) Serie de pertes — la regle des cours.
if ge "${zstreak:-0}" "$STREAK_MAX"; then
  problems=$((problems + 1))
  alert_once "acct_streak" "🔴 <b>OMNI — ${zstreak} pertes consécutives</b>
Les cours fixent l'arrêt à <b>${STREAK_MAX}</b> (« arrêter de trader après 3 trades perdants consécutifs »).
Équité <b>${equity} \$</b> · solde ${balance} \$ · ${zpos} position(s), ${zpending} ordre(s) en attente.
La garde de l'EA agit de son côté ; ce message est là pour que tu le SACHES, pas pour décider à ta place." || true
else
  alert_clear "acct_streak" "✅ <b>OMNI</b> — la série de pertes est repartie de zéro."
fi

# 2) Perte journaliere — arret de session des cours.
if ge "${day_loss:-0}" "$DAY_LOSS_MAX"; then
  problems=$((problems + 1))
  alert_once "acct_day_loss" "📉 <b>OMNI — perte journalière de ${day_loss} %</b>
Le seuil des cours est <b>−${DAY_LOSS_MAX} %</b> (arrêt de session).
Équité <b>${equity} \$</b> · solde ${balance} \$." || true
else
  alert_clear "acct_day_loss" ""
fi

# 2 bis) Budget journalier engage : pertes deja realisees + risque au stop encore arme.
if [ -n "${day_committed:-}" ] && ge "$day_committed" "$DAY_COMMITTED_MAX"; then
  problems=$((problems + 1))
  alert_once "acct_day_committed" "🛑 <b>OMNI — budget journalier engagé ${day_committed} %</b>
Ce chiffre additionne les pertes Zone déjà réalisées et la perte maximale des positions/ordres
encore protégés par leur stop. Le plafond est <b>${DAY_COMMITTED_MAX} %</b> : aucun nouvel engagement
ne doit être ajouté tant que ce budget ne repasse pas sous la limite." || true
else
  alert_clear "acct_day_committed" ""
fi

# 3) Risque engage simultanement.
if ge "${acct_risk:-0}" "$RISK_MAX"; then
  problems=$((problems + 1))
  alert_once "acct_risk" "⚖️ <b>OMNI — risque engagé ${acct_risk} %</b>
Somme des pertes possibles si TOUS les stops étaient touchés, sur ${zpos} position(s)
et ${zpending} ordre(s) en attente.
Chaque ordre reste plafonné séparément. Le plafond cumulé explicite de cette démo est
<b>${RISK_MAX} %</b>." || true
else
  alert_clear "acct_risk" ""
fi

# 3 bis) Exposition NON BORNEE : une position sans stop rend le risque incalculable.
if [ "${unbounded:-0}" = "1" ]; then
  problems=$((problems + 1))
  alert_once "acct_unbounded" "🚨 <b>OMNI — une position ouverte n'a pas de stop</b>
Le risque total du compte devient <b>incalculable</b> : une seule position sans invalidation peut effacer le reste.
C'est le seul cas où les cours sont catégoriques : le stop est obligatoire." || true
else
  alert_clear "acct_unbounded" "✅ <b>OMNI</b> — toutes les positions portent de nouveau un stop."
fi

# 4) Baisse depuis le sommet — INFORMATION (aucun seuil enseigne).
if ge "${zdd:-0}" "$DD_MAX"; then
  alert_once "acct_dd" "📊 <b>OMNI — baisse de ${zdd} % depuis le sommet</b>
Information, pas une règle : les cours ne fixent pas de seuil de drawdown.
Équité <b>${equity} \$</b> · solde ${balance} \$." || true
else
  alert_clear "acct_dd" ""
fi

echo "[account_guard] equity=${equity} day_loss=${day_loss}%/${DAY_LOSS_MAX}% day_committed=${day_committed:-NA}%/${DAY_COMMITTED_MAX}% zstreak=${zstreak} risque=${acct_risk}%/${RISK_MAX}% dd=${zdd}% pos=${zpos} pending=${zpending} age=${age_s}s -> ${problems} alerte(s)"
exit 0
