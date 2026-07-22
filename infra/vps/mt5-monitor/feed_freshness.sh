#!/usr/bin/env bash
# feed_freshness.sh - Les flux qui nourrissent le cerveau sont-ils FRAIS ?
#
# Constat du 20/07 : 5 symboles etaient en bougies H4 perimees le matin, et RIEN ne l'a dit.
# Le cerveau travaillait donc sur des prix morts sans que personne le sache. Cette garde
# regarde, toutes les 10 min et marche ouverte :
#   - BARS_<SYM>_<TF>.csv par symbole et par unite de temps (M15 / H1 / H4 / D1) ;
#   - ZONE_LIVE.txt (le feu vert d'execution) ;
#   - SIGNALS_INDEX.json (la photo des zones armees lue par le bot) ;
#   - NEWS_CAL.csv (le calendrier economique du kill-switch).
# Elle tente d'abord une REPARATION DOUCE quand elle est sure et idempotente (recuperation du
# calendrier), puis n'alerte qu'UNE fois par probleme (alert_lib), avec retour a la normale.
#
# LECTURE DES SEUILS (corrige le 20/07) : ces fichiers sont ecrits a la CLOTURE des bougies, pas
# en continu. Un age inferieur a une periode est donc le fonctionnement NORMAL (« la bougie n'est
# pas encore close »), et seul un age superieur a periode + marge signifie qu'une cloture a ete
# MANQUEE (« le flux est mort »). Les messages disent explicitement de quel cas il s'agit.
# Surcharge possible dans monitor.env : FEED_MAX_AGE_M15 / _H1 / _H4 / _D1 (secondes).
#
# Marche ferme : seules les cryptos sont controlees (les bougies FX/indices n'ont aucune raison
# de bouger le week-end ; alerter dessus serait du bruit garanti).
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=/dev/null
[ -f "$DIR/monitor.env" ] && . "$DIR/monitor.env" || true
# shellcheck source=/dev/null
[ -f "$DIR/market_guard.sh" ] && . "$DIR/market_guard.sh" || true
# shellcheck source=/dev/null
. "$DIR/alert_lib.sh"

COMMON="${MT5_COMMON_DIR_HOST:-/var/lib/docker/volumes/metatrader-5-umed_mt5-config/_data/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files}"
NEWS_REFRESH_CMD="${NEWS_REFRESH_CMD:-/opt/orderflow/refresh_news_cal.sh}"

# Seuils de peremption, en secondes (surchargeables dans monitor.env).
#
# POURQUOI CES CHIFFRES (correction du 20/07) : l'EA n'ecrit un fichier BARS_* qu'a la CLOTURE
# d'une bougie. L'age d'un fichier oscille donc naturellement entre 0 et une periode complete :
# un H4 ecrit il y a 3 h 50 est parfaitement sain, la bougie en cours n'est simplement pas
# encore close. Le seuil doit donc valoir UNE periode (le cycle normal) PLUS une marge de
# tolerance (retard d'ecriture, redemarrage du terminal, decalage du serveur du broker).
# L'ancien seuil H4 de 5 h ne laissait que 1 h de marge : trop juste, une simple lenteur au
# demarrage suffisait a le declencher. On alerte quand AU MOINS UNE CLOTURE a ete manquee,
# franchement — pas au premier retard.
#   M15 : 15 min de cycle + 45 min de marge  = 1 h
#   H1  :  1 h  de cycle +  1 h  de marge    = 2 h
#   H4  :  4 h  de cycle +  2 h  de marge    = 6 h
#   D1  : 24 h  de cycle +  6 h  de marge    = 30 h
AGE_M15="${FEED_MAX_AGE_M15:-3600}"        # 1 h
AGE_H1="${FEED_MAX_AGE_H1:-7200}"          # 2 h
AGE_H4="${FEED_MAX_AGE_H4:-21600}"         # 6 h
AGE_D1="${FEED_MAX_AGE_D1:-108000}"        # 30 h
AGE_SIGNALS="${FEED_MAX_AGE_SIGNALS:-5400}"    # 1 h 30
AGE_NEWS="${FEED_MAX_AGE_NEWS:-43200}"         # 12 h (cron toutes les 6 h)
NEWS_REPAIR_COOLDOWN_S="${NEWS_REPAIR_COOLDOWN_S:-7200}"

FOREX_OPEN=1
if type forex_market_open >/dev/null 2>&1; then
  forex_market_open || FOREX_OPEN=0
fi

problems=0
checked=0

if [ ! -d "$COMMON" ]; then
  alert_once "feed_common_missing" "⚠️ <b>OMNI — dossier d'échange introuvable</b>
Le dossier partagé MT5 n'est pas accessible : <code>$COMMON</code>
Aucun flux ne peut être vérifié tant que ce point n'est pas réglé." || true
  echo "[feed_freshness] CRIT dossier commun absent: $COMMON"
  exit 0
fi
alert_clear "feed_common_missing" ""

max_age_for_tf() {
  case "$1" in
    M15) printf '%s' "$AGE_M15" ;;
    H1)  printf '%s' "$AGE_H1" ;;
    H4)  printf '%s' "$AGE_H4" ;;
    D1)  printf '%s' "$AGE_D1" ;;
    *)   printf '%s' "$AGE_H4" ;;
  esac
}

# Duree d'une bougie, en secondes : sert a expliquer le constat en clair dans l'alerte
# (« bougie en cours, normal » contre « cloture(s) manquee(s), le flux est mort »).
period_for_tf() {
  case "$1" in
    M15) printf '%s' 900 ;;
    H1)  printf '%s' 3600 ;;
    H4)  printf '%s' 14400 ;;
    D1)  printf '%s' 86400 ;;
    *)   printf '%s' 14400 ;;
  esac
}

# fmt_dur SECONDES -> "3 h 20 min" / "2 h" / "45 min"
fmt_dur() {
  local s="$1" h m
  h=$((s / 3600)); m=$(((s % 3600) / 60))
  if [ "$h" -gt 0 ] && [ "$m" -gt 0 ]; then printf '%s h %s min' "$h" "$m"
  elif [ "$h" -gt 0 ]; then printf '%s h' "$h"
  else printf '%s min' "$m"; fi
}

stale_list=""
for f in "$COMMON"/BARS_*.csv; do
  [ -e "$f" ] || continue
  base="$(basename "$f")"
  body="${base#BARS_}"; body="${body%.csv}"
  tf="${body##*_}"
  sym="${body%_*}"
  case "$tf" in M15|H1|H4|D1) ;; *) continue ;; esac
  # INSTRUMENT RETIRÉ DU SUIVI (leçon du 20/07, USDSGD remplacé par USOIL) : ses vieux fichiers
  # restent sur le disque et vieillissent pour toujours → alerte à vie sur un flux qu'on ne suit
  # même plus. L'univers qui fait foi est celui que le cerveau publie (SIGNALS_INDEX/BIAS) ;
  # à défaut, on retombe sur « tous les fichiers » (comportement d'avant, prudent).
  if [ -f "$COMMON/BIAS_${sym}.txt" ] || [ -f "$COMMON/POI_${sym}.txt" ]; then
    :
  elif ls "$COMMON"/BIAS_*.txt >/dev/null 2>&1; then
    continue                       # le cerveau publie bien un univers, et ce symbole n'y est plus
  fi
  # Marche ferme : on ne juge que les cryptos (le reste dort legitimement).
  if [ "$FOREX_OPEN" -eq 0 ]; then
    if type market_is_crypto_symbol >/dev/null 2>&1; then
      market_is_crypto_symbol "$sym" || continue
    else
      continue
    fi
  fi
  checked=$((checked + 1))
  age="$(file_age_s "$f")"
  limit="$(max_age_for_tf "$tf")"
  period="$(period_for_tf "$tf")"
  key="feed_bars_${sym}_${tf}"
  if [ "$age" -lt 0 ] || [ "$age" -gt "$limit" ]; then
    problems=$((problems + 1))
    stale_list="${stale_list}${stale_list:+, }${sym} ${tf} ($((age / 60)) min)"
    if [ "$age" -lt 0 ]; then
      constat="Le fichier de bougies n'existe pas du tout."
    else
      constat="Dernière écriture : il y a $(fmt_dur "$age") (limite $(fmt_dur "$limit"))
Une bougie ${tf} n'est écrite qu'à sa CLÔTURE : jusqu'à $(fmt_dur "$period") sans écriture est normal (bougie en cours).
Ici c'est au-delà : au moins $((age / period)) clôture(s) ${tf} sont passées sans une seule écriture — ce n'est plus une bougie en attente, c'est un flux mort."
    fi
    alert_once "$key" "🕰️ <b>OMNI — bougies périmées</b>
Instrument : <b>${sym}</b> en <b>${tf}</b>
${constat}
Le cerveau travaille sur des prix morts pour cet instrument. Vérifie que le graphique ${sym} est bien ouvert dans MT5." || true
  else
    alert_clear "$key" "✅ <b>OMNI</b> — bougies ${sym} ${tf} de nouveau à jour."
  fi
done

# ZONE_LIVE.txt : le feu vert d'execution. Son absence n'est pas une panne, mais on veut le savoir.
zl="$COMMON/ZONE_LIVE.txt"
if [ ! -f "$zl" ]; then
  problems=$((problems + 1))
  alert_once "feed_zone_live" "🚦 <b>OMNI — ZONE_LIVE.txt absent</b>
Le fichier qui porte le feu vert d'exécution n'existe plus dans le dossier partagé.
Tant qu'il manque, l'exécution automatique n'a plus de référence." || true
else
  alert_clear "feed_zone_live" "✅ <b>OMNI</b> — ZONE_LIVE.txt de nouveau présent."
fi

# SIGNALS_INDEX.json : la photo des zones armees, ecrite par le cerveau, lue par le bot.
si="$COMMON/SIGNALS_INDEX.json"
si_age="$(file_age_s "$si")"
if [ "$si_age" -lt 0 ] || [ "$si_age" -gt "$AGE_SIGNALS" ]; then
  problems=$((problems + 1))
  # Pas de redemarrage ici : c'est le role d'omni_containers.sh (une seule main sur les conteneurs).
  alert_once "feed_signals_index" "🧭 <b>OMNI — index des signaux figé</b>
SIGNALS_INDEX.json n'a pas bougé depuis $([ "$si_age" -lt 0 ] && echo 'toujours (fichier absent)' || echo "$((si_age / 60)) min").
Le cerveau n'écrit plus la photo des zones armées : le bot Telegram montre donc un état ancien." || true
else
  alert_clear "feed_signals_index" "✅ <b>OMNI</b> — index des signaux de nouveau à jour."
fi

# NEWS_CAL.csv : reparation douce possible (relancer la recuperation du calendrier).
nc="$COMMON/NEWS_CAL.csv"
nc_age="$(file_age_s "$nc")"
if [ "$nc_age" -lt 0 ] || [ "$nc_age" -gt "$AGE_NEWS" ]; then
  if [ -x "$NEWS_REFRESH_CMD" ] && cooldown_ok "news_repair" "$NEWS_REPAIR_COOLDOWN_S"; then
    cooldown_stamp "news_repair"
    echo "[feed_freshness] calendrier périmé -> tentative de réparation douce ($NEWS_REFRESH_CMD)"
    "$NEWS_REFRESH_CMD" >/dev/null 2>&1 || true
    sleep 5
    nc_age="$(file_age_s "$nc")"
  fi
fi
if [ "$nc_age" -lt 0 ] || [ "$nc_age" -gt "$AGE_NEWS" ]; then
  problems=$((problems + 1))
  alert_once "feed_news_cal" "📅 <b>OMNI — calendrier économique périmé</b>
NEWS_CAL.csv date de $([ "$nc_age" -lt 0 ] && echo 'jamais (fichier absent)' || echo "$((nc_age / 3600)) h").
La réparation automatique n'a pas suffi. Le kill-switch news travaille à l'aveugle : par sécurité le cerveau bloque les entrées (BLOCK_NEWS_STALE)." || true
else
  alert_clear "feed_news_cal" "✅ <b>OMNI</b> — calendrier économique de nouveau à jour."
fi

if [ "$problems" -eq 0 ]; then
  echo "[feed_freshness] OK ${checked} flux bougies contrôlés, index + calendrier frais (forex_open=${FOREX_OPEN})"
else
  echo "[feed_freshness] ${problems} problème(s) : ${stale_list:-flux annexes}"
fi
exit 0
