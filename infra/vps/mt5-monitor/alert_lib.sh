#!/usr/bin/env bash
# alert_lib.sh - Briques communes aux gardes d'autonomie OMNI (a SOURCER, pas a executer).
#
# Pourquoi : les gardes tournent toutes les 10-15 min. Sans memoire, un probleme qui dure
# une journee = 144 messages Telegram identiques -> l'utilisateur cesse de les lire, donc
# l'alerte ne protege plus rien. Ici : UNE alerte par probleme, un rappel seulement apres
# le delai de repetition, et un message de retour a la normale quand c'est repare.
#
# Fonctions :
#   alert_state_dir              chemin de l'etat (cree si besoin)
#   tg "<message HTML>"          envoi Telegram direct (silencieux si non configure)
#   alert_once KEY "<message>"   alerte si nouveau probleme (ou si le rappel est du)
#   alert_clear KEY ["<msg>"]    marque le probleme resolu (+ message de retour a la normale)
#   cooldown_ok KEY SECONDES     garde de frequence pour les reparations/redemarrages
#   cooldown_stamp KEY           enregistre l'instant d'une reparation
#
# Conventions : aucune sortie inutile, sortie 0 tant que le script lui-meme fonctionne.

ALERT_STATE_ROOT="${ALERT_STATE_ROOT:-/var/lib/mt5-monitor}"
ALERT_REPEAT_S="${ALERT_REPEAT_S:-21600}"        # rappel d'un probleme persistant : 6 h
ALERT_RECOVERY_NOTIFY="${ALERT_RECOVERY_NOTIFY:-1}"

alert_state_dir() {
  local d="$ALERT_STATE_ROOT/alerts"
  mkdir -p "$d" 2>/dev/null || d="/tmp/mt5-monitor-alerts"
  mkdir -p "$d" 2>/dev/null || true
  printf '%s' "$d"
}

alert_key_file() {
  printf '%s/%s.state' "$(alert_state_dir)" "$(printf '%s' "$1" | tr -c '[:alnum:]_.-' '_')"
}

tg() {
  local msg="$1" token chats chat
  token="${TELEGRAM_BOT_TOKEN:-${TELEGRAM_TOKEN:-}}"
  chats="${TELEGRAM_CHAT_ID:-${TELEGRAM_CHAT:-}}"
  { [ -z "$token" ] || [ -z "$chats" ]; } && return 0
  for chat in $(printf '%s' "$chats" | tr ',;' '  '); do
    [ -z "$chat" ] && continue
    curl -sS --max-time 15 --retry 1 "https://api.telegram.org/bot${token}/sendMessage" \
      -d chat_id="$chat" -d parse_mode=HTML --data-urlencode "text=$msg" >/dev/null 2>&1 || true
  done
  return 0
}

# alert_once KEY MESSAGE : n'envoie que si le probleme est nouveau, ou si le rappel est du.
alert_once() {
  local key="$1" msg="$2" f now last
  f="$(alert_key_file "$key")"
  now="$(date +%s)"
  last=0
  [ -f "$f" ] && last="$(cut -d' ' -f1 "$f" 2>/dev/null || echo 0)"
  case "$last" in ''|*[!0-9]*) last=0 ;; esac
  if [ "$last" -eq 0 ] || [ $((now - last)) -ge "$ALERT_REPEAT_S" ]; then
    printf '%s %s\n' "$now" "$key" > "$f" 2>/dev/null || true
    tg "$msg"
    return 0
  fi
  # Probleme deja signale et rappel pas encore du : on garde le silence (anti-spam).
  return 1
}

# alert_clear KEY [MESSAGE] : le probleme a disparu -> on oublie l'etat, on previent une fois.
alert_clear() {
  local key="$1" msg="${2:-}" f
  f="$(alert_key_file "$key")"
  [ -f "$f" ] || return 0
  rm -f "$f" 2>/dev/null || true
  if [ "$ALERT_RECOVERY_NOTIFY" = "1" ] && [ -n "$msg" ]; then
    tg "$msg"
  fi
  return 0
}

# cooldown_ok KEY SECONDES : vrai si la derniere action datee de KEY est plus vieille que SECONDES.
cooldown_ok() {
  local key="$1" secs="$2" f now last
  f="$(alert_state_dir)/cooldown_$(printf '%s' "$key" | tr -c '[:alnum:]_.-' '_')"
  now="$(date +%s)"
  last=0
  [ -f "$f" ] && last="$(cat "$f" 2>/dev/null || echo 0)"
  case "$last" in ''|*[!0-9]*) last=0 ;; esac
  [ $((now - last)) -ge "$secs" ]
}

cooldown_stamp() {
  local key="$1" f
  f="$(alert_state_dir)/cooldown_$(printf '%s' "$key" | tr -c '[:alnum:]_.-' '_')"
  date +%s > "$f" 2>/dev/null || true
}

# file_age_s CHEMIN -> age en secondes, ou -1 si absent.
file_age_s() {
  local p="$1" m
  [ -f "$p" ] || { printf '%s' -1; return 0; }
  m="$(stat -c %Y "$p" 2>/dev/null || echo '')"
  [ -z "$m" ] && { printf '%s' -1; return 0; }
  printf '%s' $(( $(date +%s) - m ))
}
