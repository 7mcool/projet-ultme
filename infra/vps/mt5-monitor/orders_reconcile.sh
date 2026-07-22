#!/usr/bin/env bash
# orders_reconcile.sh - Ce qui est POSE chez le broker correspond-il a ce qui a ETE DECIDE ?
#
# Constat du 20/07 : aucune reconciliation ordres <-> signaux. Personne ne verifiait qu'un
# ordre en attente correspond encore a un plan vivant, ni qu'une zone armee a bien donne un
# ordre, ni que le SL/TP pose est toujours celui du plan. Trois derives possibles, toutes
# silencieuses, toutes couteuses.
#
# Sources (toutes en lecture seule) :
#   TG_POS.txt        ordres et positions REELS (photo EA, ~15 s)
#   SIGNALS_INDEX.json photo des signaux armes (cerveau)
#   POI_<SYM>.txt     zones armees avec leur raison de blocage eventuelle
#
# Trois anomalies signalees : ordre orphelin, zone armee sans ordre, SL/TP hors plan.
# Une alerte par anomalie (alert_lib), retour a la normale quand c'est rentre dans l'ordre.
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=/dev/null
[ -f "$DIR/monitor.env" ] && . "$DIR/monitor.env" || true
# shellcheck source=/dev/null
[ -f "$DIR/market_guard.sh" ] && . "$DIR/market_guard.sh" || true
# shellcheck source=/dev/null
. "$DIR/alert_lib.sh"

COMMON="${MT5_COMMON_DIR_HOST:-/var/lib/docker/volumes/metatrader-5-umed_mt5-config/_data/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files}"
POS_MAX_AGE_S="${RECONCILE_POS_MAX_AGE_S:-300}"
GRACE_S="${RECONCILE_GRACE_S:-600}"          # une zone toute fraiche a le droit de n'avoir pas encore d'ordre
PRICE_TOL="${RECONCILE_PRICE_TOL:-0.0005}"   # tolerance relative sur le prix d'entree
LEVEL_TOL="${RECONCILE_LEVEL_TOL:-0.0010}"   # tolerance relative sur SL/TP (arrondis broker)

if type market_guard_should_run_global >/dev/null 2>&1; then
  if ! forex_market_open 2>/dev/null; then
    echo "[orders_reconcile] marché fermé -> contrôle reporté"
    exit 0
  fi
fi

if [ ! -d "$COMMON" ]; then
  echo "[orders_reconcile] dossier commun absent: $COMMON"
  exit 0
fi

FINDINGS="$(mktemp /tmp/orders_reconcile.XXXXXX)"
trap 'rm -f "$FINDINGS"' EXIT

COMMON="$COMMON" POS_MAX_AGE_S="$POS_MAX_AGE_S" GRACE_S="$GRACE_S" \
PRICE_TOL="$PRICE_TOL" LEVEL_TOL="$LEVEL_TOL" \
python3 - > "$FINDINGS" <<'PY'
# Sortie : une ligne par constat -> "CLE<TAB>MESSAGE" ; "OK<TAB>resume" si tout concorde.
import json, os, sys, time

try:                      # cron n'a pas de locale : on force l'UTF-8 (accents et emojis)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

COMMON = os.environ["COMMON"]
POS_MAX_AGE_S = float(os.environ.get("POS_MAX_AGE_S", "300"))
GRACE_S = float(os.environ.get("GRACE_S", "600"))
PRICE_TOL = float(os.environ.get("PRICE_TOL", "0.0005"))
LEVEL_TOL = float(os.environ.get("LEVEL_TOL", "0.0010"))
now = time.time()


def read(path, limit=2_000_000):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read(limit)
    except OSError:
        return ""


def fnum(v):
    try:
        return float(str(v).strip().replace(",", "."))
    except (TypeError, ValueError):
        return None


def close(a, b, tol):
    if a is None or b is None:
        return False
    scale = max(abs(a), abs(b), 1e-9)
    return abs(a - b) <= tol * scale


def emit(key, msg):
    # Une seule ligne par constat : les retours a la ligne partent en \n litteral, que le
    # shell restaure avec printf '%b' (sinon la boucle de lecture prendrait chaque ligne
    # du message pour une nouvelle anomalie).
    key = "".join(c if (c.isalnum() or c in "_.-") else "_" for c in key)[:80]
    print(f"{key}\t" + msg.replace("\\", "\\\\").replace("\n", "\\n"))


# --- ordres et positions REELS -------------------------------------------------------------
pos_ts, positions, pendings = None, [], []
for line in read(os.path.join(COMMON, "TG_POS.txt")).splitlines():
    p = line.strip().split(";")
    if not p or not p[0]:
        continue
    try:
        if p[0] == "T" and len(p) >= 2:
            pos_ts = float(p[1])
        elif p[0] == "P" and len(p) >= 9:
            positions.append({"ticket": p[1], "symbol": p[2], "dir": p[3], "lot": p[4],
                              "entry": fnum(p[5]), "sl": fnum(p[6]), "tp": fnum(p[7]),
                              "origin": p[9] if len(p) > 9 else "?"})
        elif p[0] == "O" and len(p) >= 8:
            pendings.append({"ticket": p[1], "symbol": p[2], "type": p[3], "lot": p[4],
                             "price": fnum(p[5]), "sl": fnum(p[6]), "tp": fnum(p[7]),
                             "origin": p[8] if len(p) > 8 else "?",
                             # commentaire "ZL:<UT>:<hash>" = IDENTITE de la zone (ajout EA 21/07)
                             "cmt": p[9] if len(p) > 9 else ""})
    except (IndexError, ValueError):
        continue

if pos_ts is None:
    emit("reconcile_no_pos", "🔌 <b>OMNI — photo des ordres illisible</b>\n"
                             "TG_POS.txt ne donne aucun horodatage : impossible de comparer le réel au plan.")
    sys.exit(0)
age = now - pos_ts
if age > POS_MAX_AGE_S:
    emit("reconcile_pos_stale",
         "🕰️ <b>OMNI — photo des ordres périmée</b>\n"
         f"TG_POS.txt date de {age/60:.0f} min (l'EA l'écrit toutes les ~15 s).\n"
         "Le rapprochement ordres/signaux est suspendu tant que la photo n'est pas fraîche.")
    sys.exit(0)

# --- plans DECIDES : POI_<SYM>.txt (fait foi, il porte le blocage) + SIGNALS_INDEX.json ------
plans = []
try:
    poi_names = sorted(os.listdir(COMMON))
except OSError:
    poi_names = []
for name in poi_names:
    if not (name.startswith("POI_") and name.endswith(".txt")):
        continue
    sym = name[4:-4]
    for line in read(os.path.join(COMMON, name)).splitlines():
        if not line.strip():
            continue
        d = {}
        for chunk in line.split("|"):
            if "=" in chunk:
                k, _, v = chunk.partition("=")
                d[k.strip()] = v.strip()
        if not d:
            continue
        gen = fnum(d.get("generated"))
        plans.append({"src": "POI", "symbol": sym, "id": d.get("setup_id", ""),
                      "entry": fnum(d.get("entry")), "sl": fnum(d.get("sl")),
                      "tp": fnum(d.get("tp")), "armed": d.get("armed", "0") == "1",
                      "block": (d.get("block") or "").strip(),
                      "tf": d.get("tf", ""), "dir": d.get("dir", ""),
                      "ts": (gen / 1000.0) if gen and gen > 1e11 else gen})

idx = {}
try:
    idx = json.loads(read(os.path.join(COMMON, "SIGNALS_INDEX.json")) or "{}")
except ValueError:
    idx = {}
index_signals = (idx.get("signals") or {}) if isinstance(idx, dict) else {}
for sid, s in (index_signals.items() if isinstance(index_signals, dict) else []):
    if not isinstance(s, dict):
        continue
    # LECON 20/07 : le registre garde les signaux 48 h, y compris ceux qui ne sont PLUS armes.
    # Les comparer aux ordres vivants produisait 16 fausses alertes « zone sans ordre ». Le feed
    # POI fait seule foi pour EXIGER un ordre ; le registre ne sert qu'a nommer/annoter.
    plans.append({"src": "INDEX", "symbol": s.get("symbol", "?"), "id": s.get("zone_id", sid),
                  "entry": fnum(s.get("entry")), "sl": fnum(s.get("sl")), "tp": fnum(s.get("tp")),
                  "armed": False, "block": "REGISTRE", "tf": s.get("tf", ""),
                  "dir": s.get("dir", ""), "ts": fnum(s.get("created_ts"))})


def djb2(sid):
    """Empreinte d'un setup_id, IDENTIQUE a ZX_HashOf de l'EA (djb2 sur 32 bits, hexa majuscule).
    C'est ce qui permet de relier un ordre (commentaire « ZL:<UT>:<HASH> ») a SON plan exact."""
    h = 5381
    for ch in str(sid or ""):
        h = ((h << 5) + h + ord(ch)) & 0xFFFFFFFFFFFFFFFF
    return "%08X" % (h & 0xFFFFFFFF)


def zone_hash(txt):
    """Empreinte de la zone : « ZL:<UT>:<HASH> » cote ordre, ou l'identifiant complet cote plan.
    C'est la SEULE identite fiable : apparier par proximite de prix confondait deux horizons
    (21/07 : ordre USOIL M15 a 79.265 compare au plan H4 a 79.230, 3,5 cents d'ecart)."""
    t = str(txt or "")
    if t.startswith("ZL:"):
        bits = t.split(":")
        return bits[-1].strip().upper() if bits else ""
    return ""


def matching_plan(symbol, price, cmt=""):
    h = zone_hash(cmt)
    if h:
        for pl in plans:
            if pl["symbol"] == symbol and djb2(pl.get("id", "")) == h:
                return pl
        # L'ordre porte une zone identifiee mais AUCUN plan ne la revendique : c'est une vraie
        # divergence (zone retiree du feed), pas un probleme d'appariement. On ne retombe donc
        # PAS sur le prix, qui pourrait accrocher le plan d'un autre horizon.
        return None
    for pl in plans:                       # ordre sans commentaire (ancien EA) : secours par prix
        if pl["symbol"] == symbol and close(pl["entry"], price, PRICE_TOL):
            return pl
    return None


def matching_order(symbol, entry):
    for o in pendings:
        if o["symbol"] == symbol and close(o["price"], entry, PRICE_TOL):
            return o
    return None


def matching_position(symbol, entry):
    for p in positions:
        if p["symbol"] == symbol and close(p["entry"], entry, PRICE_TOL * 4):
            return p
    return None


# Contexte compte : une zone armee sans ordre s'explique tres souvent par le plafond de risque
# deja atteint. On le dit dans le message, sinon l'alerte laisse l'utilisateur devant une enigme.
acct = {}
for chunk in read(os.path.join(COMMON, "ACCT.txt"), 8192).strip().split("|"):
    if "=" in chunk:
        k, _, v = chunk.partition("=")
        acct[k.strip()] = v.strip()
risk_txt = ""
_ar, _zr = fnum(acct.get("acct_risk")), fnum(acct.get("zrisk"))
if _ar is not None or _zr is not None:
    risk_txt = ("Risque déjà engagé sur le compte : "
                f"{'%.2f' % (100 * _ar) if _ar is not None else '?'} % au total, "
                f"{'%.2f' % (100 * _zr) if _zr is not None else '?'} % côté moteur Zone.\n")

findings = 0

# 1) ORDRE ORPHELIN : pose automatiquement, plus aucun plan vivant derriere.
for o in pendings:
    if (o.get("origin") or "").upper() not in ("AUTO", "?", ""):
        continue          # ordre manuel de l'utilisateur : ce n'est pas au robot de le juger
    if matching_plan(o["symbol"], o["price"], o.get("cmt", "")) is None:
        findings += 1
        emit(f"reconcile_orphan_{o['ticket']}",
             "🧩 <b>OMNI — ordre orphelin</b>\n"
             f"Ordre <b>{o['symbol']}</b> {o['type']} {o['lot']} lot au prix {o['price']} "
             f"(ticket {o['ticket']}).\n"
             "Plus aucune zone armée ne correspond à ce prix : le plan qui l'a produit a disparu "
             "(zone expirée, invalidée ou cerveau redémarré).\n"
             "À décider : le laisser vivre ou l'annuler depuis Telegram.")

# 2) ZONE ARMEE SANS ORDRE : decidee, non bloquee, mais rien chez le broker.
seen_zone = set()
for pl in plans:
    if not pl["armed"] or pl["block"] or pl["entry"] is None:
        continue
    key = (pl["symbol"], round(pl["entry"], 8))
    if key in seen_zone:
        continue
    seen_zone.add(key)
    if pl["ts"] and (now - pl["ts"]) < GRACE_S:
        continue          # zone toute fraiche : l'EA n'a pas encore eu le temps de poser
    if matching_order(pl["symbol"], pl["entry"]) or matching_position(pl["symbol"], pl["entry"]):
        continue
    findings += 1
    emit(f"reconcile_noorder_{pl['symbol']}_{round(pl['entry'], 5)}",
         "📭 <b>OMNI — zone armée sans ordre</b>\n"
         f"Zone <b>{pl['symbol']}</b> {pl['tf']} {pl['dir']} — entrée prévue {pl['entry']}, "
         f"SL {pl['sl']}, TP {pl['tp']}.\n"
         "Elle est armée et sans raison de blocage, mais aucun ordre ne l'attend chez le broker.\n"
         + risk_txt
         + "Causes habituelles : plafond de risque du compte atteint, marge insuffisante, "
           "volume refusé par le broker, ou ordre annulé.")

# 3) SL/TP HORS PLAN : l'ordre existe mais ne protege plus ce qui avait ete decide.
for o in pendings:
    pl = matching_plan(o["symbol"], o["price"], o.get("cmt", ""))
    if pl is None:
        continue
    bad = []
    if pl["sl"] is not None and not close(pl["sl"], o["sl"], LEVEL_TOL):
        bad.append(f"SL posé {o['sl']} au lieu de {pl['sl']}")
    if pl["tp"] is not None and not close(pl["tp"], o["tp"], LEVEL_TOL):
        bad.append(f"TP posé {o['tp']} au lieu de {pl['tp']}")
    if bad:
        findings += 1
        emit(f"reconcile_levels_{o['ticket']}",
             "🎯 <b>OMNI — SL/TP différent du plan</b>\n"
             f"Ordre <b>{o['symbol']}</b> {o['type']} (ticket {o['ticket']}) au prix {o['price']}.\n"
             + "\n".join("• " + b for b in bad) + "\n"
             "Le risque réellement porté n'est plus celui qui a été calculé et mesuré.")

# 4) POSITION AUTOMATIQUE SANS STOP : le seul cas ou le risque est illimite.
for p in positions:
    if (p.get("origin") or "").upper() != "AUTO":
        continue
    if not p["sl"]:
        findings += 1
        emit(f"reconcile_nosl_{p['ticket']}",
             "🚨 <b>OMNI — position automatique sans stop</b>\n"
             f"Position <b>{p['symbol']}</b> {p['dir']} {p['lot']} lot (ticket {p['ticket']}) "
             "n'a AUCUN stop de protection.\n"
             "Le risque de cette ligne n'est plus borné : à corriger tout de suite.")

if findings == 0:
    print(f"OK\t{len(pendings)} ordre(s) et {len(positions)} position(s) conformes aux "
          f"{len(seen_zone)} zone(s) armée(s) (photo de {age:.0f} s)")
PY

problems=0
summary=""
while IFS=$'\t' read -r key msg; do
  [ -z "${key:-}" ] && continue
  if [ "$key" = "OK" ]; then
    summary="$msg"
    continue
  fi
  problems=$((problems + 1))
  summary="${summary}${summary:+ | }${key}"
  alert_once "$key" "$(printf '%b' "$msg")" || true
done < "$FINDINGS"

# Retour a la normale : toute anomalie qui n'est plus signalee est consideree resolue.
# Comparaison en pur bash (pas de pipe) : avec `pipefail`, un `cut | grep -q` qui sort tot
# renvoie un code d'echec trompeur et effacerait des alertes encore valables.
STATE_DIR="$(alert_state_dir)"
FOUND_KEYS="$(cut -f1 "$FINDINGS" 2>/dev/null || true)"
FOUND_KEYS=$'\n'"$FOUND_KEYS"$'\n'
for f in "$STATE_DIR"/reconcile_*.state; do
  [ -e "$f" ] || continue
  k="$(basename "$f" .state)"
  case "$FOUND_KEYS" in
    *$'\n'"$k"$'\n'*) ;;
    *) alert_clear "$k" "✅ <b>OMNI</b> — anomalie de rapprochement résolue (<code>${k}</code>)." ;;
  esac
done

if [ "$problems" -eq 0 ]; then
  echo "[orders_reconcile] OK ${summary:-rien à comparer}"
else
  echo "[orders_reconcile] ${problems} anomalie(s) : ${summary}"
fi
exit 0
