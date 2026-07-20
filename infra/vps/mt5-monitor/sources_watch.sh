#!/usr/bin/env bash
# sources_watch.sh - Les sources de contexte (TC, TV, news, macro, DXY, IA) sont-elles vivantes ?
#
# Ce que le cerveau appelle « contexte » ne vaut que s'il est FRAIS. Une note Trading Central
# de la veille lue comme si elle datait de ce matin, c'est de la fausse information injectee
# dans la decision. Cette garde horaire lit d'abord SOURCES_STATUS.json (ecrit par le cerveau,
# contrat partage K1) et, s'il manque encore, retombe sur l'age des fichiers eux-memes.
#
# Reparation douce TC (contrat partage K3) : au lieu d'alerter tout de suite, on POSE le drapeau
# <COMMON>/tg_bridge/TC_REFRESH.flag ; le veilleur du PC de l'utilisateur (tools/tc_watchdog.ps1)
# le voit dans les 10 min, lance une recuperation et efface le drapeau. On n'alerte que si la
# source est TOUJOURS morte au tour suivant.
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=/dev/null
[ -f "$DIR/monitor.env" ] && . "$DIR/monitor.env" || true
# shellcheck source=/dev/null
[ -f "$DIR/market_guard.sh" ] && . "$DIR/market_guard.sh" || true
# shellcheck source=/dev/null
. "$DIR/alert_lib.sh"

COMMON="${MT5_COMMON_DIR:-/var/lib/docker/volumes/metatrader-5-umed_mt5-config/_data/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files}"
CMD_DIR="${MT5_CMD_DIR:-$COMMON/tg_bridge}"
TC_MAX_H="${SOURCES_TC_MAX_H:-3}"
TV_MAX_H="${SOURCES_TV_MAX_H:-3}"
NEWS_MAX_H="${SOURCES_NEWS_MAX_H:-12}"
MACRO_MAX_H="${SOURCES_MACRO_MAX_H:-6}"
DXY_MAX_H="${SOURCES_DXY_MAX_H:-6}"
IA_MAX_H="${SOURCES_IA_MAX_H:-26}"
TC_FLAG_COOLDOWN_S="${TC_FLAG_COOLDOWN_S:-3600}"

FOREX_OPEN=1
if type forex_market_open >/dev/null 2>&1; then
  forex_market_open || FOREX_OPEN=0
fi

FINDINGS="$(mktemp /tmp/sources_watch.XXXXXX)"
trap 'rm -f "$FINDINGS"' EXIT

COMMON="$COMMON" FOREX_OPEN="$FOREX_OPEN" TC_MAX_H="$TC_MAX_H" TV_MAX_H="$TV_MAX_H" \
NEWS_MAX_H="$NEWS_MAX_H" MACRO_MAX_H="$MACRO_MAX_H" DXY_MAX_H="$DXY_MAX_H" IA_MAX_H="$IA_MAX_H" \
python3 - > "$FINDINGS" <<'PY'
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

problems=0
summary=""
tc_flag=0
while IFS=$'\t' read -r key msg; do
  [ -z "${key:-}" ] && continue
  case "$key" in
    OK)     summary="$msg" ;;
    TCFLAG) tc_flag=1 ;;
    CLEAR)  alert_clear "$msg" "✅ <b>OMNI</b> — source de contexte de nouveau à jour (<code>${msg#sources_}</code>)." ;;
    *)
      problems=$((problems + 1))
      summary="${summary}${summary:+ | }${key}"
      alert_once "$key" "$(printf '%b' "$msg")" || true
      ;;
  esac
done < "$FINDINGS"

# Reparation douce TC (K3) : demander un fetch au PC de l'utilisateur plutot que de rale
# une heure de plus. Le drapeau est efface par le veilleur une fois la recuperation faite.
if [ "$tc_flag" = "1" ] && [ "$FOREX_OPEN" = "1" ]; then
  if mkdir -p "$CMD_DIR" 2>/dev/null && cooldown_ok "tc_refresh_flag" "$TC_FLAG_COOLDOWN_S"; then
    cooldown_stamp "tc_refresh_flag"
    date +%s > "$CMD_DIR/TC_REFRESH.flag" 2>/dev/null \
      && echo "[sources_watch] drapeau TC_REFRESH.flag posé pour le veilleur du PC" \
      || echo "[sources_watch] impossible d'écrire TC_REFRESH.flag dans $CMD_DIR"
  fi
fi

if [ "$problems" -eq 0 ]; then
  echo "[sources_watch] OK ${summary}"
else
  echo "[sources_watch] ${problems} source(s) périmée(s) : ${summary}"
fi
exit 0
