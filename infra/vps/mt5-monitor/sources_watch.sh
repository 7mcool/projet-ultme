#!/usr/bin/env bash
# sources_watch.sh - Les sources de contexte (TC, TV, news, macro, DXY, IA) sont-elles vivantes ?
#
# Ce que le cerveau appelle « contexte » ne vaut que s'il est FRAIS. Une note Trading Central
# de la veille lue comme si elle datait de ce matin, c'est de la fausse information injectee
# dans la decision. Cette garde horaire lit d'abord SOURCES_STATUS.json (ecrit par le cerveau,
# contrat partage K1) et, s'il manque encore, retombe sur l'age des fichiers eux-memes.
#
# REPARER D'ABORD, ALERTER ENSUITE (20/07, demande utilisateur : « si un truc est perime faut
# corriger en meme temps »). Le deroule est donc : constat -> tentative de reparation ciblee
# selon la source -> nouveau constat -> alerte UNIQUEMENT sur ce qui est toujours perime, en
# disant ce qui a ete tente. Une garde qui se contente de raler laisse le probleme entier.
#   tc    -> drapeau <COMMON>/tg_bridge/TC_REFRESH.flag (contrat partage K3) ; le veilleur du PC
#            de l'utilisateur (tools/tc_watchdog.ps1) le voit dans les 10 min, recupere, efface.
#            Reparation ASYNCHRONE : elle ne peut pas se voir dans le re-constat immediat.
#   tv    -> tv_ratings.sh relance une fois (il ecrit AI_TV_*.txt).
#   news  -> ai_news_window.sh (AI_NEWS.txt) ; macro -> macro_live.sh (AI_MACRO.txt) ;
#   ia    -> ai_regime.sh (AI_RISK.txt).
#   dxy   -> AUCUNE reparation possible ici : les bougies DXY sont ecrites par MT5 lui-meme
#            (c'est feed_freshness.sh / omni_containers.sh qui traitent ce cas).
# Chaque reparation a son propre delai de repetition : on ne relance pas un script toutes les
# heures s'il vient d'echouer, et surtout pas ai_regime.sh (appel DeepSeek payant, 1x/jour).
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=/dev/null
[ -f "$DIR/monitor.env" ] && . "$DIR/monitor.env" || true
# shellcheck source=/dev/null
[ -f "$DIR/market_guard.sh" ] && . "$DIR/market_guard.sh" || true
# shellcheck source=/dev/null
. "$DIR/alert_lib.sh"

COMMON="${MT5_COMMON_DIR_HOST:-/var/lib/docker/volumes/metatrader-5-umed_mt5-config/_data/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files}"
CMD_DIR="${MT5_CMD_DIR:-$COMMON/tg_bridge}"
TC_MAX_H="${SOURCES_TC_MAX_H:-3}"
TV_MAX_H="${SOURCES_TV_MAX_H:-3}"
NEWS_MAX_H="${SOURCES_NEWS_MAX_H:-12}"
MACRO_MAX_H="${SOURCES_MACRO_MAX_H:-6}"
DXY_MAX_H="${SOURCES_DXY_MAX_H:-6}"
IA_MAX_H="${SOURCES_IA_MAX_H:-26}"
TC_FLAG_COOLDOWN_S="${TC_FLAG_COOLDOWN_S:-3600}"

# Delais entre deux tentatives de reparation d'une meme source (secondes).
REPAIR_COOLDOWN_TV_S="${REPAIR_COOLDOWN_TV_S:-3600}"
REPAIR_COOLDOWN_NEWS_S="${REPAIR_COOLDOWN_NEWS_S:-3600}"
REPAIR_COOLDOWN_MACRO_S="${REPAIR_COOLDOWN_MACRO_S:-3600}"
REPAIR_COOLDOWN_IA_S="${REPAIR_COOLDOWN_IA_S:-21600}"   # DeepSeek : 1x/jour en temps normal
REPAIR_TIMEOUT_S="${REPAIR_TIMEOUT_S:-300}"

FOREX_OPEN=1
if type forex_market_open >/dev/null 2>&1; then
  forex_market_open || FOREX_OPEN=0
fi

FINDINGS="$(mktemp /tmp/sources_watch.XXXXXX)"
FINDINGS2="$(mktemp /tmp/sources_watch.XXXXXX)"
trap 'rm -f "$FINDINGS" "$FINDINGS2"' EXIT

# detect FICHIER : ecrit les constats du moment (relu tel quel apres reparation).
detect() {
COMMON="$COMMON" FOREX_OPEN="$FOREX_OPEN" TC_MAX_H="$TC_MAX_H" TV_MAX_H="$TV_MAX_H" \
NEWS_MAX_H="$NEWS_MAX_H" MACRO_MAX_H="$MACRO_MAX_H" DXY_MAX_H="$DXY_MAX_H" IA_MAX_H="$IA_MAX_H" \
python3 - > "$1" <<'PY'
# Sortie : "CLE<TAB>MESSAGE" par source en defaut ; "OK<TAB>resume" si tout est frais.
# Ligne speciale "TCFLAG<TAB>1" quand la source TC merite une demande de rafraichissement.
import glob, json, os, sys, time

try:                      # cron n'a pas de locale : on force l'UTF-8 (accents et emojis)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

COMMON = os.environ["COMMON"]
FOREX_OPEN = os.environ.get("FOREX_OPEN", "1") == "1"
LIMITS = {"tc": float(os.environ["TC_MAX_H"]), "tv": float(os.environ["TV_MAX_H"]),
          "news": float(os.environ["NEWS_MAX_H"]), "macro": float(os.environ["MACRO_MAX_H"]),
          "dxy": float(os.environ["DXY_MAX_H"]), "ia": float(os.environ["IA_MAX_H"])}
LABEL = {"tc": "Trading Central (vues techniques)", "tv": "TradingView (notes techniques)",
         "news": "calendrier économique", "macro": "contexte macro", "dxy": "indice dollar (DXY)",
         "ia": "note IA de dimensionnement"}
now = time.time()


def emit(key, msg):
    # Une ligne par constat : les retours a la ligne partent en \n litteral (le shell les
    # restaure avec printf '%b'), sinon la boucle de lecture verrait plusieurs constats.
    print(f"{key}\t" + msg.replace("\\", "\\\\").replace("\n", "\\n"))


def newest_age_h(pattern):
    best = None
    for p in glob.glob(os.path.join(COMMON, pattern)):
        try:
            m = os.path.getmtime(p)
        except OSError:
            continue
        if best is None or m > best:
            best = m
    return None if best is None else (now - best) / 3600.0


FALLBACK = {"tc": "AI_TC_*.txt", "tv": "AI_TV_*.txt", "news": "NEWS_CAL.csv",
            "macro": "AI_MACRO.txt", "dxy": "BARS_DXY_*.csv", "ia": "AI_RISK.txt"}

state = {}
src_file = os.path.join(COMMON, "SOURCES_STATUS.json")
origin = "âge des fichiers"
try:
    with open(src_file, "r", encoding="utf-8", errors="replace") as f:
        data = json.load(f)
    updated = float(data.get("updated") or 0)
    if isinstance(data.get("sources"), dict) and (now - updated) < 3 * 3600:
        origin = "SOURCES_STATUS.json"
        for name, d in data["sources"].items():
            if not isinstance(d, dict):
                continue
            state[name] = {"status": str(d.get("status") or "MISSING"),
                           "age_h": (float(d["age_h"]) if d.get("age_h") is not None else None),
                           "detail": str(d.get("detail") or "")}
except (OSError, ValueError, TypeError):
    state = {}

for name, pattern in FALLBACK.items():
    if name in state:
        continue
    age = newest_age_h(pattern)
    if age is None:
        state[name] = {"status": "MISSING", "age_h": None, "detail": "aucun fichier"}
    else:
        state[name] = {"status": "OK" if age <= LIMITS[name] else "STALE",
                       "age_h": age, "detail": ""}

problems, fresh, tc_flag = [], [], False
for name in ("tc", "tv", "news", "macro", "dxy", "ia"):
    d = state.get(name)
    if d is None:
        continue
    age, status = d.get("age_h"), d.get("status", "MISSING")
    if age is not None and age > LIMITS[name]:
        status = "STALE"
    # Marche ferme : TC/TV/DXY n'ont aucune raison de bouger, on ne crie pas dans le vide.
    if not FOREX_OPEN and name in ("tc", "tv", "dxy", "macro"):
        fresh.append(f"{name}=marché fermé")
        continue
    if status == "OK":
        fresh.append(f"{name}={age:.1f}h" if age is not None else f"{name}=ok")
        continue
    problems.append(name)
    if name == "tc":
        tc_flag = True
    age_txt = "jamais reçue" if age is None else f"{age:.1f} h"
    detail = (d.get("detail") or "").strip()
    emit(f"sources_{name}",
         "📡 <b>OMNI — source de contexte périmée</b>\n"
         f"Source : <b>{LABEL[name]}</b>\n"
         f"Dernière donnée : {age_txt} (limite {LIMITS[name]:.0f} h)\n"
         + (detail + "\n" if detail else "")
         + "Le cerveau décide sans cette information : ce qu'il en dit dans les messages "
           "n'est plus à jour.")

if tc_flag:
    print("TCFLAG\t1")
for name in ("tc", "tv", "news", "macro", "dxy", "ia"):
    if name not in problems:
        print(f"CLEAR\tsources_{name}")
if not problems:
    print(f"OK\t{origin} — " + ", ".join(fresh))
PY
}

# --- 1er constat -------------------------------------------------------------------------
detect "$FINDINGS"

stale_now() {  # liste des sources en defaut dans un fichier de constats
  awk -F'\t' '$1 ~ /^sources_/ { sub(/^sources_/, "", $1); print $1 }' "$1" | sort -u | tr '\n' ' '
}
STALE1="$(stale_now "$FINDINGS")"

# --- Reparations ciblees -----------------------------------------------------------------
declare -A TRACE=()      # source -> ce qui a ete tente, en clair, pour le message d'alerte

repair_script() {  # repair_script SOURCE CHEMIN COOLDOWN_S ETIQUETTE
  local src="$1" cmd="$2" cd_s="$3" label="$4" rc=0
  if [ ! -x "$cmd" ]; then
    TRACE[$src]="réparation impossible : $label est introuvable ou non exécutable ($cmd)"
    return 1
  fi
  if ! cooldown_ok "repair_$src" "$cd_s"; then
    TRACE[$src]="réparation non relancée (déjà tentée il y a moins de $((cd_s / 60)) min)"
    return 1
  fi
  cooldown_stamp "repair_$src"
  echo "[sources_watch] $src périmé -> relance de $label"
  timeout "$REPAIR_TIMEOUT_S" "$cmd" >/dev/null 2>&1 || rc=$?
  if [ "$rc" -eq 0 ]; then
    TRACE[$src]="$label relancé (terminé sans erreur)"
    return 0
  fi
  TRACE[$src]="$label relancé mais en échec (code $rc)"
  return 1
}

repair_tc() {
  # Contrat partage K3 : on ne recupere pas TC depuis le VPS (403 Cloudflare) ; on demande au
  # veilleur du PC de le faire. Reparation ASYNCHRONE : invisible dans le re-constat immediat.
  if [ "$FOREX_OPEN" != "1" ]; then
    TRACE[tc]="marché fermé : aucune récupération demandée"
    return 1
  fi
  if ! mkdir -p "$CMD_DIR" 2>/dev/null; then
    TRACE[tc]="impossible d'écrire dans $CMD_DIR"
    return 1
  fi
  if ! cooldown_ok "tc_refresh_flag" "$TC_FLAG_COOLDOWN_S"; then
    TRACE[tc]="rafraîchissement déjà demandé il y a moins de $((TC_FLAG_COOLDOWN_S / 60)) min"
    return 1
  fi
  cooldown_stamp "tc_refresh_flag"
  if date +%s > "$CMD_DIR/TC_REFRESH.flag" 2>/dev/null; then
    echo "[sources_watch] drapeau TC_REFRESH.flag posé pour le veilleur du PC"
    TRACE[tc]="drapeau TC_REFRESH.flag posé ; le veilleur du PC a jusqu'à 10 min pour répondre"
    return 0
  fi
  echo "[sources_watch] impossible d'écrire TC_REFRESH.flag dans $CMD_DIR"
  TRACE[tc]="échec d'écriture du drapeau TC_REFRESH.flag"
  return 1
}

for src in $STALE1; do
  case "$src" in
    tc)    repair_tc || true ;;
    tv)    repair_script tv    "$DIR/tv_ratings.sh"     "$REPAIR_COOLDOWN_TV_S"    "tv_ratings.sh"    || true ;;
    news)  repair_script news  "$DIR/ai_news_window.sh" "$REPAIR_COOLDOWN_NEWS_S"  "ai_news_window.sh" || true ;;
    macro) repair_script macro "$DIR/macro_live.sh"     "$REPAIR_COOLDOWN_MACRO_S" "macro_live.sh"    || true ;;
    ia)    repair_script ia    "$DIR/ai_regime.sh"      "$REPAIR_COOLDOWN_IA_S"    "ai_regime.sh"     || true ;;
    dxy)   TRACE[dxy]="aucune réparation automatique n'existe pour ce flux — les bougies DXY sont écrites par MT5 lui-même (voir feed_freshness.sh / omni_containers.sh)" ;;
  esac
done

# --- 2e constat : on n'alerte que sur ce qui resiste a la reparation ----------------------
if [ -n "$STALE1" ]; then
  detect "$FINDINGS2"
else
  cp "$FINDINGS" "$FINDINGS2"
fi

problems=0
summary=""
while IFS=$'\t' read -r key msg; do
  [ -z "${key:-}" ] && continue
  case "$key" in
    OK)     summary="$msg" ;;
    TCFLAG) : ;;   # le drapeau TC est pose plus haut, dans la phase de reparation
    CLEAR)  alert_clear "$msg" "✅ <b>OMNI</b> — source de contexte de nouveau à jour (<code>${msg#sources_}</code>)." ;;
    *)
      problems=$((problems + 1))
      summary="${summary}${summary:+ | }${key}"
      src="${key#sources_}"
      body="$(printf '%b' "$msg")"
      if [ -n "${TRACE[$src]:-}" ]; then
        body="${body}
Réparation tentée : ${TRACE[$src]}."
      fi
      alert_once "$key" "$body" || true
      ;;
  esac
done < "$FINDINGS2"

STALE2="$(stale_now "$FINDINGS2")"
fixed=""
for src in $STALE1; do
  case " $STALE2 " in *" $src "*) ;; *) fixed="${fixed:+$fixed }$src" ;; esac
done

if [ "$problems" -eq 0 ]; then
  echo "[sources_watch] OK ${summary}${fixed:+ (réparé sur ce tour : $fixed)}"
else
  echo "[sources_watch] ${problems} source(s) périmée(s) après réparation : ${summary}${fixed:+ | réparé : $fixed}"
fi
exit 0
