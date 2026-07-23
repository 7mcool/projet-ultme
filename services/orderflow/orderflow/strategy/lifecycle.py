"""Cycle de vie des signaux d'ÉTUDE : chaque setup = UNE opportunité unique, jamais répétée.

États : NOUVEAU (jamais envoyé → on l'envoie 1×) → ACTIF (silencieux) → MISE À JOUR (TP1 atteint) →
CLÔTURÉ (setup disparu/invalidé après une période de grâce). Tant qu'aucun NOUVEAU setup n'apparaît,
le canal Telegram reste silencieux. Conçu pour du swing/day-trading : une idée suivie jusqu'à sa fin.

État PERSISTANT (JSON dans le bridge = volume) → survit aux redémarrages. Pur sauf load/save.
Clé = zone_id (fingerprint stable d'un setup). now_ts passé explicitement (testable)."""
from __future__ import annotations

import json
import os


def load(path: str) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            d = json.load(f)
            return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save(path: str, state: dict) -> None:
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False)
        os.replace(tmp, path)
    except OSError:
        pass


def _tp1(setup) -> float | None:
    sc = (setup.meta or {}).get("tp_scenarios") or []
    try:
        return float(sc[0]["price"]) if sc else None
    except (KeyError, ValueError, TypeError):
        return None


_recent_closed: dict[str, float] = {}     # zone_id → ts de clôture (anti ré-annonce immédiate)
REANNOUNCE_COOLDOWN_S = 3600.0            # 1 h : une idée close ne revient pas dans la minute


def plan_already_dead(setup, cur_price, buffer_frac: float = 0.20) -> bool:
    """Le stop du plan est-il DÉJÀ franchi — ou À LA LIMITE de l'être — par le prix courant ? Alors il
    n'y a rien à étudier : l'annoncer produirait un signal mort-né, aussitôt clôturé « invalidé »
    (boucle du 20/07 : 131 messages en une heure sur BTCUSD). Prix inconnu = on n'invente rien.

    MARGE ANTI-FLICKER (23/07) : on ne teste plus un franchissement STRICT du SL, on ajoute une marge
    = buffer_frac × la distance de risque (|entrée−SL|). Sans elle, un plan dont le SL est à quelques
    points du prix MID était publié par le cerveau, mais le prix + le SPREAD franchissait le SL côté
    EA (ZONE_CANCEL_SL_CROSSED) → le cerveau republiait → boucle (UK100m 23/07 : ~12 poses / 11
    annulations en 15 min, un SELL_STOP à SL trop serré). Le buffer approxime le spread/la mèche sans
    avoir besoin du spread live. Le setup n'est PAS supprimé : juste non publié (il reste mesuré)."""
    if cur_price is None or setup.sl is None:
        return False
    buf = 0.0
    entry = getattr(setup, "entry", None)
    if entry is not None:
        buf = max(0.0, float(buffer_frac)) * abs(entry - setup.sl)
    if setup.direction == "long":
        return cur_price <= setup.sl + buf     # SL sous l'entrée : mort si le prix touche le SL (+marge)
    return cur_price >= setup.sl - buf         # short : SL au-dessus : mort si le prix touche le SL (−marge)


def is_new(state: dict, setup, now_ts: float | None = None) -> bool:
    if setup.zone_id in state:
        return False
    if now_ts is not None:
        closed_at = _recent_closed.get(setup.zone_id)
        if closed_at is not None and now_ts - closed_at < REANNOUNCE_COOLDOWN_S:
            return False                  # même idée close il y a peu : on ne la re-sonne pas
    return True


def note_new(state: dict, setup, now_ts: float, cur_price=None) -> None:
    m = setup.meta or {}
    tp1 = _tp1(setup)
    # Si TP1 est DÉJÀ franchi au moment de l'envoi (prix courant vs donnée du setup), on le marque atteint
    # d'emblée → évite une « MAJ TP1 » parasite juste après le NOUVEAU signal.
    already = False
    if tp1 is not None and cur_price is not None:
        already = (cur_price >= tp1) if setup.direction == "long" else (cur_price <= tp1)
    validity_h = float(m.get("validity_h", 96) or 96)         # durée de validité selon le type (intraday/swing/long)
    explicit_expiry = m.get("expiry_ms")
    try:
        expiry_ts = float(explicit_expiry) / 1000.0 if explicit_expiry else now_ts + validity_h * 3600.0
    except (TypeError, ValueError):
        expiry_ts = now_ts + validity_h * 3600.0
    state[setup.zone_id] = {
        "symbol": setup.symbol, "dir": setup.direction, "entry": setup.entry,
        "sl": setup.sl, "tp": setup.tp, "tp1": tp1,
        "announced_ts": now_ts, "last_seen_ts": now_ts, "expiry_ts": expiry_ts,
        # On mémorise le LIBELLÉ humain (« 📅 swing (~2 jours) ») : c'est lui que le message de
        # clôture réaffiche. meta["horizon"] est devenu la clé de contrat ("swing"/"day"/"intraday").
        "horizon": m.get("horizon_label") or m.get("horizon", ""),
        "tp1_hit": bool(already), "stars": int(m.get("stars", 0) or 0),
    }


def touch(state: dict, setup, now_ts: float) -> None:
    st = state.get(setup.zone_id)
    if st:
        st["last_seen_ts"] = now_ts


def check_tp1(state: dict, setup, cur_price) -> bool:
    """True UNE SEULE fois quand le prix franchit TP1 → à notifier en MISE À JOUR."""
    st = state.get(setup.zone_id)
    if not st or st.get("tp1_hit") or st.get("tp1") is None or cur_price is None:
        return False
    tp1 = st["tp1"]
    hit = (cur_price >= tp1) if setup.direction == "long" else (cur_price <= tp1)
    if hit:
        st["tp1_hit"] = True
    return hit


def refresh_seen(state: dict, now_ts: float, downtime_s: float | None = None) -> None:
    """Au DÉMARRAGE : compense l'INDISPONIBILITÉ du cerveau, sans effacer l'ancienneté réelle.

    POURQUOI (corrigé le 21/07) : cette fonction remettait `last_seen_ts = now` pour TOUS les
    suivis. Un redémarrage offrait donc 30 minutes de grâce neuves à chacun — y compris à ceux que
    la carte avait déjà abandonnés. Mesuré ce jour-là : les 5 plans morts avaient un `last_seen_ts`
    exactement égal à l'âge du conteneur. Un redémarrage technique n'est pas un événement de marché.

    Mais la supprimer serait pire : après une coupure d'une heure, TOUS les signaux vivants
    seraient clôturés d'un coup au démarrage — une invalidation en masse causée par notre panne,
    pas par le prix. C'est ce que cette fonction existe pour empêcher.

    La correction juste est donc un DÉCALAGE : on ajoute la durée d'indisponibilité à chaque
    `last_seen_ts`. La fraîcheur RELATIVE est préservée — un signal déjà périmé avant l'arrêt le
    reste, un signal frais le reste aussi. `downtime_s=None` conserve l'ancien comportement pour
    les appelants qui ne savent pas mesurer la coupure (jamais de régression silencieuse).
    """
    for st in state.values():
        if downtime_s is None:
            st["last_seen_ts"] = now_ts
        elif downtime_s > 0:
            ancien = float(st.get("last_seen_ts") or 0.0)
            st["last_seen_ts"] = min(now_ts, ancien + downtime_s)


def evaluate_closures(state: dict, now_ts: float, price_of, grace_s: float) -> list[dict]:
    """Fin de vie d'un signal d'ÉTUDE (ordre LIMITE, pas forcément rempli). Renvoie ceux à clôturer :
      - 'invalidated': le prix a CASSÉ le distal/stop (la zone est morte) — OU setup disparu depuis grace_s
      - 'expired'    : fenêtre de validité écoulée (intraday/swing/long) — l'opportunité n'est plus d'actualité
    IMPORTANT : on ne clôture PAS sur « prix ≥ TP ». Pour un buy-limit en attente de pullback, un prix au-dessus
    du TP est NORMAL (le TP ne compte qu'APRÈS remplissage, non tracké ici) → sinon clôture instantanée = spam.
    price_of(symbol) -> prix courant MT5 (même échelle que sl/tp) ou None. Setups clôturés retirés de l'état."""
    closed = []
    for zid in list(state.keys()):
        st = state[zid]
        px = price_of(st["symbol"])
        long = st.get("dir") == "long"
        reason = None
        sl = st.get("sl")
        # invalidation STRUCTURELLE : le prix a cassé au-delà du distal (stop) → la zone n'est plus valable
        if px is not None and sl is not None and ((long and px <= sl) or (not long and px >= sl)):
            reason = "invalidated"
        if reason is None and st.get("expiry_ts") and now_ts > st["expiry_ts"]:
            reason = "expired"                                    # validité écoulée
        if reason is None and now_ts - st.get("last_seen_ts", now_ts) > grace_s:
            reason = "invalidated"                                # disparu de la détection
        if reason:
            closed.append({"zone_id": zid, "reason": reason, **st})
            _recent_closed[zid] = now_ts          # anti ré-annonce immédiate (cf. is_new)
            del state[zid]
    # purge : on ne garde la mémoire des clôtures que le temps du cooldown
    for zid in [k for k, t in _recent_closed.items() if now_ts - t > REANNOUNCE_COOLDOWN_S * 2]:
        _recent_closed.pop(zid, None)
    return closed
