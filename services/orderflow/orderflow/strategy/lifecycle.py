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


def is_new(state: dict, setup) -> bool:
    return setup.zone_id not in state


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


def refresh_seen(state: dict, now_ts: float) -> None:
    """Au DÉMARRAGE : remet last_seen=now pour tous → évite une clôture en masse au redémarrage."""
    for st in state.values():
        st["last_seen_ts"] = now_ts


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
            del state[zid]
    return closed
