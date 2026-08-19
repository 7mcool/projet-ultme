"""Boucle du cerveau stratégie (service omni-strategy).

Deux cadences :
- refresh (≈ clôture H4/D1) : relit les bougies MT5 exportées, recartographie biais+zones, réécrit les feeds.
- fast (≈ 5 s) : pour le crypto, relit l'état order-flow (crypto_of_state) et ré-arme/désarme les zones.

Ne touche jamais le broker : il PUBLIE des feeds ; c'est l'EA qui exécute sur la démo. Persiste POI/setups
pour la mesure shadow (omni_poi/omni_setups). Notifie Telegram (secondaire) sur nouveau setup armé.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import hashlib
import json
import logging
import time
from dataclasses import asdict

import os

from ..config import settings
from ..storage import Storage
from . import bars as bars_mod
from . import bias as bias_mod
from . import dxy_synth as dxy_synth_mod
from . import omni_setups_resolve as setups_resolve_mod
from . import feeds as feeds_mod
from . import human_decisions as human_mod
from . import lifecycle as lifecycle_mod
from . import notify as notify_mod
from . import ai as ai_mod
from . import news as news_mod
from . import pivots as pivots_mod
from . import range_cours as range_cours_mod
from . import range_engine as range_engine_mod
from . import risk_guards as risk_guards_mod
from . import signals_index as signals_index_mod
from . import sl_audit as sl_audit_mod
from . import sources_index as sources_index_mod
from . import v1_engine as v1_engine_mod
from . import synergy as synergy_mod
from . import gate as gate_mod
from . import gate_state as gate_state_mod
from . import regime_report as regime_report_mod
from .instruments import INSTRUMENTS, get, is_open, of_key_for
from .types import Setup
from .zone_registry import _tp_scenarios, horizon_key, horizon_label, make_zone_id, map_symbol

log = logging.getLogger("orderflow.strategy")

_pivots_cache: dict[str, dict] = {}   # derniers pivots par symbole (pour enrichir le message trade exécuté)
_price_cache: dict[str, float] = {}   # dernier prix par symbole (pour évaluer TP/SL/expiration à la clôture)
_news_held: set[str] = set()          # symboles dont un trade est actuellement RETENU par le kill-switch news
_setup_cache: dict[str, dict] = {}    # symbole → {zone_id: Setup} : STABILISE le POI (ordres non re-posés à chaque clignotement)
_placed_notified: set[str] = set()    # zone_ids déjà notifiés « ORDRE PLACÉ » (PERSISTÉ → pas de doublon au redémarrage)
_lot_warned: set[str] = set()         # zone_ids déjà notifiés « ordre non dimensionné » (LOT_OR_MARGIN, 1×/setup)
_signals_index: dict[str, dict] = {}  # token → plan exact (SIGNALS_INDEX.json) : ce que le bot relit sur clic bouton
_sources_obs: dict[str, dict] = {}    # symbole → {synergy, bars} : matière de SOURCES_STATUS.json (contrat K1)
_bias_obs: dict[str, dict] = {}       # symbole → {d1,h4,veto} : dit POURQUOI les autres symboles sont muets
_news_hold: dict[str, tuple[float, str]] = {}   # symbole → (fin de fenêtre news, raison) : HYSTÉRÉSIS (LOT 2)
_news_hold_logged: set[str] = set()   # symboles dont le maintien news est déjà journalisé (1 ligne/fenêtre)
_feed_hold_logged: dict[str, str] = {}   # symbole → dernière issue de maintien journalisée (1 ligne/changement)
_drop_logged: dict[str, str] = {}         # zone_id → dernière raison de retrait journalisée (1 ligne/changement)
# PLANS MORTS DÉFINITIVEMENT (31/07). `plan_already_dead` est recalculé à CHAQUE cycle depuis le prix
# courant : le prix touche le stop → le plan est écarté ; le prix revient → il se RÉARME et l'EA repose
# l'ordre. Or le cycle de vie, lui, a déjà CLÔTURÉ le signal (« invalidé ») — définitivement. Résultat
# mesuré : 749 setups clôturés « invalidated » alors que leur zone continuait de poser des ordres, et
# des trades qui se remplissent des heures plus tard sur un plan officiellement mort, hors de toute
# mesure (US500m 30/07 : clôturé 04h41, reposé 05h16 et 07h18, REMPLI 09h14).
# Les cours tranchent dans le même sens : si le prix a traversé le stop structurel, la structure est
# invalidée — on ne rejoue pas la même idée. La mort devient donc DÉFINITIVE et persistante.
_plans_morts: dict[str, float] = {}   # zone_id → instant de la mort (purge à l'expiration de zone)
# MÉMOIRE PAR INSTRUMENT (anti revenge-trade) : symbole → {"last_loss_ts", "streak", "last_event"}.
# Jusqu'ici le système n'avait AUCUNE mémoire par actif — seul un compteur global (zstreak, côté EA)
# existait — donc un actif stoppé pouvait être rejoué dans la minute (USDCHFm, 21/07).
_loss_pause: dict[str, dict] = {}
_loss_pause_logged: set[str] = set()  # symboles dont la retenue est déjà journalisée (1 ligne/pause)

# ───────────────────── SIGNAUX D'ÉTUDE : RENDEZ-VOUS FIXES (décision utilisateur 20/07) ─────────────────────
# Un setup NOUVEAU est enregistré et mesuré tout de suite, mais il n'est ENVOYÉ qu'à la prochaine
# fenêtre — d'où cette file d'attente. Elle est persistée : un redémarrage entre la détection et le
# rendez-vous ne doit pas faire disparaître une opportunité.
_pending_signals: dict[str, dict] = {}   # zone_id → {symbol, score, stars, row_id, ts} en attente d'envoi
# La fenêtre en cours : on ne tient le rendez-vous QU'UNE fois par occurrence (le cerveau boucle
# toutes les 5 s ; sans ce garde-fou, la « fenêtre » redeviendrait un robinet).
_window_state: dict = {"wid": "", "sent": 0, "summary_done": False}
# Ce que le résumé de fenêtre aura à dire. Ces compteurs sont EXACTS (incrémentés d'un fait réel) et
# ne sont remis à zéro que lorsque le résumé est effectivement LIVRÉ — jamais d'invention, jamais de
# perte silencieuse.
_window_counts: dict[str, int] = {"minor": 0, "invalidated": 0, "expired": 0, "terminated": 0}
# DURÉE D'UNE FENÊTRE : 6 minutes. Choisie STRICTEMENT plus longue que la recartographie
# (strategy_refresh_seconds = 300 s par défaut) : sinon un rendez-vous pourrait tomber entre deux
# passes et être manqué. Assez courte, en revanche, pour rester un rendez-vous et non une plage.
SIGNAL_WINDOW_MIN = 6


def _parse_signal_windows(raw: str) -> list[tuple[int, int]]:
    """« 00:05,04:05 » → [(0,5),(4,5)], en UTC, trié et dédoublonné. Une entrée illisible est
    ignorée sans lever : un réglage mal tapé ne doit jamais rendre le cerveau muet."""
    out: list[tuple[int, int]] = []
    for part in (raw or "").replace(";", ",").split(","):
        p = part.strip()
        if not p:
            continue
        h, _, m = p.partition(":")
        try:
            hh, mm = int(h), int(m or 0)
        except (TypeError, ValueError):
            continue
        if 0 <= hh < 24 and 0 <= mm < 60 and (hh, mm) not in out:
            out.append((hh, mm))
    return sorted(out)


def current_window(now_ts: float, raw_windows: str, duration_min: int = SIGNAL_WINDOW_MIN) -> str:
    """Identifiant de la fenêtre EN COURS (« 2026-07-20T08:05 », UTC) ou "" hors fenêtre.
    L'identifiant porte la date : deux rendez-vous du même horaire, à deux jours différents, sont
    deux occurrences distinctes (le plafond et le résumé se réarment)."""
    u = dt.datetime.fromtimestamp(float(now_ts), dt.timezone.utc)
    span = max(1, int(duration_min)) * 60
    for hh, mm in _parse_signal_windows(raw_windows):
        base = u.replace(hour=hh, minute=mm, second=0, microsecond=0)
        # …et la même fenêtre ouverte la VEILLE : une fenêtre de 23:58 déborde sur le lendemain.
        for start in (base, base - dt.timedelta(days=1)):
            delta = (u - start).total_seconds()
            if 0 <= delta < span:
                return start.strftime("%Y-%m-%dT%H:%M")
    return ""


def _index_setups(setups: list, feed_ids: set[str], now_ts: float) -> None:
    """Met à jour le registre des signaux (mémoire) : un plan par token, `auto` = présent dans le feed
    POI (l'EA travaille alors la même zone). `created_ts` est celui de la PREMIÈRE vue : c'est lui qui
    pilote la purge 48 h — un signal actif ne doit pas se réinventer une jeunesse à chaque tour."""
    for s in setups:
        token, entry = signals_index_mod.entry_from_setup(
            s, auto=s.zone_id in feed_ids, created_ts=int(now_ts))
        prev = _signals_index.get(token)
        if prev and prev.get("created_ts"):
            entry["created_ts"] = prev["created_ts"]
        _signals_index[token] = entry


def _load_placed(path: str) -> set[str]:
    try:
        with open(path, "r", encoding="utf-8") as f:
            d = json.load(f)
            return set(d) if isinstance(d, list) else set()
    except (OSError, ValueError):
        return set()


def _load_morts(path: str) -> dict[str, float]:
    try:
        with open(path, "r", encoding="utf-8") as f:
            d = json.load(f)
            return {str(k): float(v) for k, v in d.items()} if isinstance(d, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def _save_morts(path: str, morts: dict[str, float]) -> None:
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(morts, f)
        os.replace(tmp, path)
    except OSError:
        pass


def _save_placed(path: str, placed: set[str]) -> None:
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(sorted(placed), f)
        os.replace(tmp, path)
    except OSError:
        pass


def _load_loss_pause(path: str) -> dict:
    """Recharge la mémoire « pause après perte » (symbole → {last_loss_ts, streak, last_event}).

    POURQUOI persister : une pause qui s'évapore au premier redémarrage du cerveau ne protège de
    rien — c'est justement après un incident qu'on redémarre. Fichier absent/cassé → {} (fail-safe :
    on ne retient jamais un ordre à cause d'un fichier illisible, on redevient simplement l'ancien
    comportement)."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return {}
    out: dict[str, dict] = {}
    for sym, rec in (raw or {}).items():
        if not isinstance(rec, dict):
            continue
        try:
            out[str(sym)] = {"last_loss_ts": float(rec.get("last_loss_ts") or 0.0),
                             "streak": max(0, int(rec.get("streak") or 0)),
                             "last_event": str(rec.get("last_event") or "")}
        except (TypeError, ValueError):
            continue
    return out


def _save_loss_pause(path: str, data: dict) -> None:
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(tmp, path)
    except (OSError, TypeError):
        pass


def _loss_pause_settings() -> dict:
    """Durées de pause, override du panneau ⚙️ PRIORITAIRE sur le défaut config (relu à chaud).

    Volontairement calculées à la volée (et non figées au moment de la perte) : mettre le réglage à
    0 doit lever la retenue TOUT DE SUITE, sans attendre l'expiration d'une pause déjà décidée."""
    ov = _brain_overrides()
    return {"first": int(ov.get("strategy_loss_pause_min", settings.strategy_loss_pause_min)),
            "repeat": int(ov.get("strategy_loss_pause_repeat_min",
                                 settings.strategy_loss_pause_repeat_min))}


def _loss_pause_remaining(symbol: str, now_ts: float) -> float:
    """Secondes de pause restantes sur CET instrument (0 = libre). Les autres actifs ne sont
    jamais concernés : la mémoire est strictement par symbole."""
    rec = _loss_pause.get(symbol)
    if not rec:
        return 0.0
    streak = int(rec.get("streak") or 0)
    if streak <= 0:
        return 0.0
    cfg = _loss_pause_settings()
    minutes = cfg["repeat"] if streak >= 2 else cfg["first"]
    if minutes <= 0:                       # 0 = pause désactivée → comportement d'avant, aucune retenue
        return 0.0
    return max(0.0, float(rec.get("last_loss_ts") or 0.0) + minutes * 60.0 - float(now_ts))


def _note_trade_exit(symbol: str, reason: str, profit_raw, now_ts: float, event_id: str = "") -> None:
    """Enregistre la sortie d'un trade dans la mémoire par instrument.

    - stop touché (EXIT_SL) → l'actif entre en pause ; 2e perte CONSÉCUTIVE = pause longue.
    - trade GAGNANT (profit > 0, quelle que soit la raison) → le compteur de cet actif repart à zéro :
      les cours interdisent de re-rentrer sous le coup d'une perte, pas de retrader un actif qui va
      bien (DEEP_STRATEGIE_RENTABLE.md:208).
    - le reste (EXIT_OTHER à 0, clôture manuelle à l'équilibre) ne compte ni comme perte ni comme
      gain : on ne pénalise que ce qu'on a vraiment mesuré comme une perte.
    `event_id` rend l'opération IDEMPOTENTE : un même événement rejoué après un redémarrage ne doit
    pas doubler le compteur de pertes."""
    rec = _loss_pause.setdefault(symbol, {"last_loss_ts": 0.0, "streak": 0, "last_event": ""})
    if event_id and rec.get("last_event") == event_id:
        return                              # déjà comptabilisé (rejeu du journal) → on ne double rien
    try:
        profit = float(profit_raw)
    except (TypeError, ValueError):
        profit = 0.0
    if str(reason).startswith("EXIT_SL"):
        rec["streak"] = int(rec.get("streak") or 0) + 1
        rec["last_loss_ts"] = float(now_ts)
        _loss_pause_logged.discard(symbol)   # nouvelle pause → nouvelle ligne de journal autorisée
        log.info("PAUSE APRÈS PERTE %s : stop touché (perte consécutive n°%d) → %.0f min sans nouvel ordre",
                 symbol, rec["streak"], _loss_pause_remaining(symbol, now_ts) / 60.0)
    elif profit > 0:
        if int(rec.get("streak") or 0) > 0:
            log.info("PAUSE APRÈS PERTE %s : levée (trade gagnant) — compteur remis à zéro", symbol)
        rec["streak"] = 0
        rec["last_loss_ts"] = 0.0
        _loss_pause_logged.discard(symbol)
    rec["last_event"] = event_id or rec.get("last_event") or ""


def _apply_loss_pause(symbol: str, candidates: list, now_ts: float) -> list:
    """ANNOTE (et n'empêche plus rien) les setups posés peu après une perte sur le même instrument.

    HISTOIRE, parce qu'elle compte : j'avais transformé cette observation en PORTE (60 min, 4 h après
    2 pertes) à la suite de l'incident USDCHF du 21/07. C'était une invention : l'utilisateur ne l'a
    jamais demandée, et AUCUN cours ne la prescrit — zéro occurrence de « par actif / par paire »
    dans tout formations/. Les cours raisonnent par SÉANCE et par COMPTE, et encouragent au contraire
    à revenir chercher la prochaine opportunité après une perte.

    Ce qui subsiste est l'ANNOTATION seule : combien de minutes depuis la dernière perte sur cet
    instrument, et combien de pertes d'affilée. Coût nul, aucune décision touchée, et ça garde la
    question MESURABLE — « re-rentrer juste après une perte coûte-t-il quelque chose ? ». C'est la
    règle d'or de la charte : observation d'abord, porte dure seulement après un apport mesuré.

    Rend TOUS les candidats, toujours."""
    left = _loss_pause_remaining(symbol, now_ts)
    if left <= 0:
        _loss_pause_logged.discard(symbol)
        return list(candidates)
    rec = _loss_pause.get(symbol) or {}
    for s in candidates:
        if getattr(s, "meta", None) is None:
            s.meta = {}
        # OBSERVATION seule : ce champ n'est PAS lu par guard_reason (cf. commentaire plus bas).
        s.meta["loss_pause"] = ""
        s.meta["apres_perte_obs"] = "RECENTE"
        s.meta["apres_perte_min"] = round(left / 60.0, 1)
        s.meta["apres_perte_streak"] = int(rec.get("streak") or 0)
    if candidates and symbol not in _loss_pause_logged:
        _loss_pause_logged.add(symbol)       # une ligne par fenêtre, pas par cycle (boucle en 5 s)
        log.info("observation : %d setup(s) sur %s posés dans les %.0f min suivant une perte "
                 "(pertes consécutives=%d) — ANNOTÉ, rien n'est retenu.",
                 len(candidates), symbol, left / 60.0, int(rec.get("streak") or 0))
    return list(candidates)


def _load_cache(path: str) -> dict:
    """Recharge _setup_cache (symbole → {zone_id: Setup}) : l'anti-churn DOIT survivre au redémarrage, sinon un
    flicker de confirmation au 1er tour post-restart fait annuler des ordres LIVE (finding revue #1)."""
    from dataclasses import fields
    valid = {f.name for f in fields(Setup)}
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return {}
    out: dict[str, dict] = {}
    for sym, zd in (raw or {}).items():
        out[sym] = {}
        for zid, sd in (zd or {}).items():
            try:
                out[sym][zid] = Setup(**{k: v for k, v in sd.items() if k in valid})
            except (TypeError, ValueError):
                continue
    return out


def _save_cache(path: str, cache: dict) -> None:
    try:
        raw = {sym: {zid: asdict(s) for zid, s in zd.items()} for sym, zd in cache.items()}
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(raw, f, ensure_ascii=False)
        os.replace(tmp, path)
    except (OSError, TypeError):
        pass


def _load_int(path: str, default: int) -> int:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return int(json.load(f))
    except (OSError, ValueError, TypeError):
        return default


def _save_int(path: str, n: int) -> None:
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(int(n), f)
        os.replace(tmp, path)
    except OSError:
        pass


def _scenario_of(setup) -> str:
    """« A » (repli, ordre limite) ou « B » (cassure confirmée, ordre stop) — contrat L2.
    Repli sur le suffixe du zone_id si la meta n'a pas été renseignée (état persisté ancien)."""
    scenario = str(((getattr(setup, "meta", None) or {}).get("scenario") or "")).upper()
    if scenario in ("A", "B"):
        return scenario
    return "B" if str(getattr(setup, "zone_id", "")).endswith(":B") else "A"


_gate_cache: dict = {"ts": 0.0, "data": {}}


def _verdicts() -> dict:
    """Verdicts de mesure relus depuis GATE_VERDICTS.json (au plus 1×/60 s : le juge n'écrit
    qu'une fois par jour). {} = aucun verdict connu = TOUT RESTE ACTIF (règle d'or : on ne retire
    rien sur une information manquante)."""
    now = time.time()
    if now - _gate_cache["ts"] < 60:
        return _gate_cache["data"]
    _gate_cache["ts"] = now
    data = gate_state_mod.load_verdicts(settings.crypto_bridge_dir)
    if data != _gate_cache["data"]:
        off = [k for k, v in data.items() if not (v or {}).get("enabled", True)]
        log.info("verdicts de mesure relus : %d brique(s) jugée(s), rétrogradée(s) = %s",
                 len(data), ", ".join(off) or "aucune")
    _gate_cache["data"] = data
    return data


def _gate_armable(candidates: list[Setup], verdicts: dict, min_n: int = 30,
                  require_proof: bool = False) -> list[Setup]:
    """EFFET du juge à l'ARMEMENT (T3) : une brique RÉTROGRADÉE ne produit plus d'ordre.

    Ce n'est PAS une suppression — c'est la doctrine shadow de la charte : le setup reste
    cartographié, persisté en base, indexé pour le bot et compté dans la mesure ; seul son accès au
    feed POI (donc à l'EA) est retiré. Chaque candidat repart annoté (`gate_enabled`, `gate_note`)
    pour que le message d'étude puisse le dire en une ligne, sans rien cacher.
    """
    armable: list[Setup] = []
    for s in candidates:
        if not isinstance(s.meta, dict):
            s.meta = {}                                 # setup relu d'un cache abîmé : on annote quand même
        scenario = _scenario_of(s)
        engine = str(s.meta.get("engine") or "main")
        s.meta["gate_note"] = gate_state_mod.brick_note(
            verdicts, s.kind, scenario, s.tf, min_n, engine=engine,
            require_proof=require_proof)
        if gate_state_mod.brick_enabled(
                verdicts, s.kind, scenario, s.tf, engine=engine,
                require_proof=require_proof, min_n=min_n):
            s.meta["gate_enabled"] = True
            armable.append(s)
            continue
        s.meta["gate_enabled"] = False
        s.meta["feed_selected"] = False
        s.meta["feed_selection"] = (
            "gate_unproven" if require_proof else "gate_disabled")
    return armable


def _select_feed_setups(candidates: list[Setup], state: dict, now_ts: float) -> list[Setup]:
    """Expose au plus une zone active par sens sans supprimer les mesures Shadow.

    Une zone deja annoncee garde la priorite jusqu'a sa fermeture. Cela evite
    qu'un nouveau POI du meme sens ajoute un deuxieme ordre pendant que le
    premier est encore valide. Tous les candidats restent persistes et leur
    statut de selection est inscrit dans ``meta``.
    """
    unique: list[Setup] = []
    seen: set[str] = set()
    for setup in candidates:
        if setup.zone_id not in seen:
            unique.append(setup)
            seen.add(setup.zone_id)

    # Un triplet (sens, HORIZON, SCÉNARIO) — et non le sens seul : les trois flux exécutés (swing H4 /
    # day H1 / intraday M15) sont des opportunités distinctes sur la même paire, et depuis le LOT 4
    # chaque flux porte DEUX plans de la même idée (A = repli/limite, B = cassure/stop, contrat L2).
    # Sans ces dimensions, le premier servi écraserait les autres : plafond de fait 2 par flux, 6 par
    # symbole (3 horizons × 2 scénarios), exactement les plafonds que l'EA applique de son côté.
    selected: list[tuple[int, Setup]] = []
    pairs = []
    for setup in unique:
        key = (setup.direction, str(setup.tf).upper(), _scenario_of(setup))
        if key not in pairs:
            pairs.append(key)
    for direction, tf, scenario in pairs:
        group = [(index, setup) for index, setup in enumerate(unique)
                 if setup.direction == direction and str(setup.tf).upper() == tf
                 and _scenario_of(setup) == scenario]
        if not group:
            continue

        def priority(item: tuple[int, Setup]) -> tuple[float, int]:
            index, setup = item
            raw = (state.get(setup.zone_id) or {}).get("announced_ts", now_ts)
            try:
                announced = float(raw)
            except (TypeError, ValueError):
                announced = now_ts
            return announced, index

        winner_index, winner = min(group, key=priority)
        for _, setup in group:
            setup.meta["feed_selected"] = setup.zone_id == winner.zone_id
            setup.meta["active_same_direction"] = len(group)
            setup.meta["feed_selection"] = (
                "only_candidate" if len(group) == 1
                else ("oldest_active" if setup.zone_id == winner.zone_id else "shadow_overlap")
            )
        selected.append((winner_index, winner))

    return [setup for _, setup in sorted(selected, key=lambda item: item[0])]


DAILY_LOSS_STOP = 2.0      # −2 %/jour (Alti)
DAILY_TARGET_HALT = 1.0    # +1 %/jour → halt (Alti). Miroir de l'EA StopWinDailyPct : complète la double-garde
                           # côté Python (la donnée zday_profit est déjà écrite par l'EA dans ACCT.txt).
LOSS_STREAK_MAX = 3        # 3 pertes consécutives (Alti)

_ai_tasks: set = set()     # réf. FORTES des tâches IA fire-and-forget (sinon GC possible avant fin — cf. asyncio)


def _read_kv(bridge_dir: str, name: str) -> dict:
    """Lit un feed pipe-délimité key=val (ACCT.txt). {} si absent."""
    try:
        with open(os.path.join(bridge_dir, name), "r", encoding="utf-8", errors="ignore") as f:
            txt = f.read()
    except OSError:
        return {}
    out = {}
    for part in txt.replace("\n", "|").split("|"):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
    return out


_brain_ov_cache: dict = {"ts": 0.0, "data": {}}


def _brain_overrides() -> dict:
    """Réglages posés depuis le panneau ⚙️ du bot (tg_bridge/BRAIN_OVERRIDES.json) — relus au
    plus 1×/5 s, BORNES STRICTES ; fichier absent/cassé/hors borne => défauts config (fail-safe)."""
    now = time.time()
    if now - _brain_ov_cache["ts"] < 5:
        return _brain_ov_cache["data"]
    _brain_ov_cache["ts"] = now
    data: dict = {}
    try:
        with open(os.path.join(settings.crypto_bridge_dir, "tg_bridge", "BRAIN_OVERRIDES.json"),
                  "r", encoding="utf-8") as f:
            raw = json.load(f)
        v = raw.get("strategy_cluster_max_positions")
        if isinstance(v, (int, float)) and 1 <= int(v) <= 10:
            data["strategy_cluster_max_positions"] = int(v)
        v = raw.get("strategy_max_aggregate_r")
        if isinstance(v, (int, float)) and 1.0 <= float(v) <= 10.0:
            data["strategy_max_aggregate_r"] = float(v)
        # RENDEZ-VOUS DES SIGNAUX D'ÉTUDE (contrat partagé avec le bot : mêmes clés, mêmes bornes).
        # Une valeur hors borne est IGNORÉE : on retombe sur le défaut config, jamais sur un réglage
        # absurde qui rendrait le canal muet ou l'ouvrirait en grand par accident.
        v = raw.get("strategy_signal_windows")
        if isinstance(v, str) and 1 <= len(_parse_signal_windows(v)) <= 24:
            data["strategy_signal_windows"] = v
        v = raw.get("strategy_signal_max_per_window")
        if isinstance(v, (int, float)) and not isinstance(v, bool) and 1 <= int(v) <= 20:
            data["strategy_signal_max_per_window"] = int(v)
        v = raw.get("strategy_signal_min_score")
        if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= int(v) <= 100:
            data["strategy_signal_min_score"] = int(v)
        v = raw.get("strategy_signal_quiet")
        if isinstance(v, bool):
            data["strategy_signal_quiet"] = int(v)
        elif isinstance(v, (int, float)) and int(v) in (0, 1):
            data["strategy_signal_quiet"] = int(v)
        # JUGE DE MESURE (contrat G3) : mêmes clés et MÊMES BORNES que côté bot. Hors borne =
        # ignoré → on retombe sur le défaut config, jamais sur un réglage qui éteindrait le juge
        # par accident (min_n=1 promouvrait n'importe quoi, min_n=10000 ne conclurait jamais).
        # OBJECTIF JOURNALIER (halt sur gain du jour). DÉFAUT 1 % — règle des cours (anti-
        # overtrading Alti). ⚠️ DÉFAUT RÉEL CORRIGÉ LE 19/08 : `daily_target_pct` était lu ici
        # via _brain_overrides() alors que cette clé n'était JAMAIS validée ni chargée — le
        # réglage annoncé comme « pilotable à chaud » retombait donc TOUJOURS sur 1 %, en
        # silence. Il est désormais réellement chargé, borné 0.5-100 %.
        # Ce que ça coûte de le monter : le halt existe précisément pour ne pas rendre une
        # bonne journée. Le monter transforme la garde en simple garde-fou d'emballement.
        v = raw.get("strategy_daily_target_pct")
        if isinstance(v, (int, float)) and not isinstance(v, bool) and 0.5 <= float(v) <= 100.0:
            data["strategy_daily_target_pct"] = float(v)
        # RISQUE PAR TRADE, pilotable à chaud (19/08). C'est le SEUL levier qui change réellement
        # ce qu'une journée peut produire : l'objectif journalier, lui, ne fait qu'ARRÊTER.
        # Borné 0.1-10 % — au-delà, une série de pertes normale devient une ruine :
        #   10 pertes d'affilée à 2 % = -18 % · à 5 % = -40 % · à 10 % = -65 %.
        # L'EA garde son propre plafond (ZoneRiskPercentMax) : double garde, la plus basse gagne.
        v = raw.get("strategy_risk_pct_base")
        if isinstance(v, (int, float)) and not isinstance(v, bool) and 0.1 <= float(v) <= 10.0:
            data["strategy_risk_pct_base"] = float(v)
        # PERTE DU JOUR, pilotable à chaud (19/08). Elle était en DUR à 2 % (DAILY_LOSS_STOP) :
        # avec 2 % de risque par trade, UNE SEULE perte atteignait le plafond et fermait la
        # journée — le symétrique exact du défaut d'objectif corrigé plus haut. La charte dit
        # « 3 pertes → pause » : le plafond cohérent vaut donc 3 × le risque par trade, ce que
        # l'échelle journalière écrit ici. Borné 1-30 % ; l'EA garde son propre plafond et le
        # garde-fou de drawdown (12 % depuis le pic) reste, lui, intact.
        v = raw.get("strategy_daily_stop_pct")
        if isinstance(v, (int, float)) and not isinstance(v, bool) and 1.0 <= float(v) <= 30.0:
            data["strategy_daily_stop_pct"] = float(v)
        v = raw.get("strategy_gate_hour_utc")
        if isinstance(v, (int, float)) and not isinstance(v, bool) and -1 <= int(v) <= 23:
            data["strategy_gate_hour_utc"] = int(v)
        v = raw.get("strategy_gate_min_n")
        if isinstance(v, (int, float)) and not isinstance(v, bool) and 10 <= int(v) <= 200:
            data["strategy_gate_min_n"] = int(v)
        # FENÊTRE D'OBSERVATION « juste après une perte » (par instrument), en minutes. Ce n'est
        # PLUS une pause : depuis le 21/07 elle ne retient rien, elle ANNOTE seulement, pour qu'on
        # puisse un jour chiffrer si re-rentrer aussitôt coûte quelque chose. Bornes 0-1440.
        for key in ("strategy_loss_pause_min", "strategy_loss_pause_repeat_min"):
            v = raw.get(key)
            if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= int(v) <= 1440:
                data[key] = int(v)
    except (OSError, ValueError, TypeError):
        pass
    if data != _brain_ov_cache["data"]:
        log.info("overrides cerveau appliqués (panneau ⚙️) : %s", data or "aucun (défauts)")
    _brain_ov_cache["data"] = data
    return data


def _signal_settings() -> dict:
    """Réglages du rendez-vous, override du bot PRIORITAIRE sur le défaut config (relu à chaud)."""
    ov = _brain_overrides()
    return {
        "windows": str(ov.get("strategy_signal_windows", settings.strategy_signal_windows)),
        "max_per_window": int(ov.get("strategy_signal_max_per_window",
                                     settings.strategy_signal_max_per_window)),
        "min_score": int(ov.get("strategy_signal_min_score", settings.strategy_signal_min_score)),
        "quiet": int(ov.get("strategy_signal_quiet", settings.strategy_signal_quiet)),
    }


def _gate_settings() -> dict:
    """Réglages du juge, override du bot PRIORITAIRE sur le défaut config (relu à chaud)."""
    ov = _brain_overrides()
    return {"hour": int(ov.get("strategy_gate_hour_utc", settings.strategy_gate_hour_utc)),
            "min_n": int(ov.get("strategy_gate_min_n", settings.strategy_gate_min_n))}


def _zone_live_enabled(bridge_dir: str) -> bool:
    """True uniquement si l'interrupteur externe demande explicitement l'exécution démo."""
    try:
        with open(os.path.join(bridge_dir, "ZONE_LIVE.txt"), "r", encoding="utf-8-sig",
                  errors="ignore") as f:
            return f.read().strip().split("|", 1)[0] == "1"
    except OSError:
        return False


def _read_zone_events(bridge_dir: str, from_line: int) -> tuple[int, list[dict]]:
    """Lit le journal dédié ZONE_EVENTS.csv (écrit par l'EA, bypass du CSV désactivé). Retourne
    (nouveau_curseur_lignes, events_nouveaux). Format : dt;symbol;reason;dir;entry;sl;tp;lot;setup_id."""
    try:
        with open(os.path.join(bridge_dir, "ZONE_EVENTS.csv"), "r", encoding="utf-8", errors="ignore") as f:
            txt = f.read()
    except OSError:
        return from_line, []
    lines = txt.splitlines()
    # NE PAS consommer une dernière ligne INCOMPLÈTE (l'EA a écrit les octets mais pas encore le '\n') : sinon
    # le curseur avance et la ligne, une fois complète, ne sera JAMAIS relue → event perdu. On la laisse pour le tour suivant.
    end = len(lines) - (1 if (txt and not txt.endswith(("\n", "\r"))) else 0)
    if from_line > end:
        log.warning("ZONE_EVENTS a ete tronque/rotate (curseur=%d, lignes=%d) : reprise au debut.", from_line, end)
        from_line = 0
    events = []
    for off, ln in enumerate(lines[from_line:end]):
        p = ln.split(";")
        if len(p) >= 9:
            # "line" = index fichier RÉEL de l'event (les lignes vides/mal formées sont sautées,
            # donc l'index dans `events` ne suffit pas) → la quarantaine vise la BONNE ligne.
            events.append({"dt": p[0], "symbol": p[1], "reason": p[2], "dir": p[3],
                           "entry": p[4], "sl": p[5], "tp": p[6], "lot": p[7], "setup_id": p[8],
                           "risk_pct": p[9] if len(p) > 9 else "",
                           "zone_key": p[10] if len(p) > 10 else "",
                           "event_ms": p[11] if len(p) > 11 else "",
                           "line": from_line + off})
        elif ln.strip():
            log.error("ZONE_EVENTS ligne mal formee ignoree a la ligne %d: %r", from_line + off + 1, ln[:160])
    return end, events


def _count_lines(bridge_dir: str, name: str) -> int:
    try:
        with open(os.path.join(bridge_dir, name), "r", encoding="utf-8", errors="ignore") as f:
            return len(f.read().splitlines())
    except OSError:
        return 0


def _zone_events_end(bridge_dir: str) -> int:
    """Baseline de curseur ALIGNÉE sur _read_zone_events : exclut une dernière ligne INCOMPLÈTE (l'EA a écrit
    les octets mais pas encore le '\\n'). Sans cet alignement, la baseline la compte alors que `end` ne la
    compte pas → from_line > end au 1er tour → faux warning « ZONE_EVENTS tronqué/rotate » + rejeu inutile
    de tout le fichier depuis le début."""
    try:
        with open(os.path.join(bridge_dir, "ZONE_EVENTS.csv"), "r", encoding="utf-8", errors="ignore") as f:
            txt = f.read()
    except OSError:
        return 0
    lines = txt.splitlines()
    return len(lines) - (1 if (txt and not txt.endswith(("\n", "\r"))) else 0)


# CHIFFRES DE LA DERNIÈRE DÉCISION DE PORTE — pure observation, ne décide RIEN.
# POURQUOI (31/07) : du 26/07 23h au 29/07 01h, BLOCK_CLUSTER a refusé 450 setups d'affilée,
# 100 % de la production pendant ~50 heures, alors que le compte ne portait que 3 trades. Personne
# n'a pu dire si le plafond était réellement atteint ou si un compteur était resté figé : la VALEUR
# de zpos/zpending au moment du refus n'était journalisée NULLE PART. On ne gardait que le verdict,
# jamais ce qui l'avait produit — un blocage devenait indiscernable d'une panne.
# Ces chiffres partent dans meta['guard_ctx'] → colonne `shadow` (jsonb), donc interrogeables après
# coup. Aucune porte ne les lit : les ajouter ne peut RIEN changer au comportement.
_last_block_ctx: dict = {}


def _shadow_skip_reason(s, shadow_syms: set, shadow_horizons: set, shadow_horizons_b: set,
                        enforce_b: bool) -> str:
    """Ce setup part-il au feed, ou reste-t-il en SHADOW (mesuré mais sans ordre) ? Raison, ou "".

    Extrait de process_symbol pour être TESTABLE seul : c'est la porte qui décide si un plan touche
    le compte, et elle s'est déjà trompée une fois (23/07, voir plus bas). Aucune suppression ici —
    un setup en shadow reste bâti, persisté et résolu ; seule la POSE d'un ordre est retenue.

    Le point qui compte : les horizons retirés du live le 23/07 (M15 « intraday », mesuré faible)
    visaient le scénario A. Le filtre s'appliquait aux DEUX, donc il éteignait aussi M15|B — alors
    que A et B sont deux PLANS DIFFÉRENTS sur la même zone. Punir B pour les résultats de A n'a
    aucun sens : d'où deux listes indépendantes (`strategy_shadow_horizons` pour A,
    `strategy_shadow_horizons_b` pour B)."""
    meta = s.meta or {}
    est_b = str(meta.get("scenario") or "").upper() == "B"
    if not enforce_b and est_b:
        return "SHADOW_SCENARIO_B"
    if s.symbol in shadow_syms:
        return "SHADOW_SYMBOL"
    if str(meta.get("horizon") or "").lower() in (shadow_horizons_b if est_b else shadow_horizons):
        return "SHADOW_HORIZON"
    return ""


def _block_reason(bridge_dir: str) -> str:
    """Double-garde côté Python (le feed porte block=<raison>, l'EA annule/skip les pending).
    Source UNIQUE des portes compte (zone) = risk_guards.evaluate_zone : loss/target/streak + cluster/exposition.

    Renseigne au passage `_last_block_ctx` (observation seule) : les compteurs qui ONT servi à
    trancher, pour qu'un refus puisse être expliqué après coup au lieu d'être cru sur parole."""
    # Le feed exigé reste fail-closed même si le seuil est désactivé.
    require_feed = settings.strategy_news_require_feed
    if settings.strategy_news_kill_below > 0 or require_feed:
        path = os.path.join(bridge_dir, "AI_NEWS.txt")
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                raw = f.read().strip()
            if not raw:
                raise ValueError("AI_NEWS vide")
            nv = float(raw.split("|")[0])
            if settings.strategy_news_kill_below > 0 and nv <= settings.strategy_news_kill_below:
                return "BLOCK_NEWS"
            if require_feed:
                try:
                    if (time.time() - os.path.getmtime(path)) / 60.0 > settings.strategy_news_max_age_min:
                        return "BLOCK_NEWS_STALE"
                except OSError:
                    return "BLOCK_NEWS_STALE"
        except (OSError, ValueError):
            if require_feed:
                return "BLOCK_NEWS_STALE"

    # Les limites de performance restent ZONE-ONLY. L'exposition, elle, couvre tout le compte :
    # une ancienne position sans SL ou un risque total excessif ne doit jamais être invisible.
    acct = _read_kv(bridge_dir, "ACCT.txt")

    def _num(key: str):
        v = acct.get(key)
        if v is None or v == "":
            return None
        try:
            return float(v)
        except ValueError:
            return None

    if (_num("acct_unbounded") or 0) > 0:
        return "BLOCK_ACCOUNT_EXPOSURE"
    zstreak = _num("zstreak")
    aggregate_r = _num("acct_committed")
    if aggregate_r is None:
        aggregate_r = _num("acct_risk")
    if aggregate_r is None:
        aggregate_r = _num("zcommitted")
    if aggregate_r is None:
        aggregate_r = _num("zrisk") or 0.0
    cluster_cap = int(_brain_overrides().get(
        "strategy_cluster_max_positions", settings.strategy_cluster_max_positions))
    # Les ordres en attente réservent déjà du risque : ils comptent dans la capacité.
    open_positions = int((_num("zpos") or 0) + (_num("zpending") or 0))
    _last_block_ctx.clear()
    _last_block_ctx.update({
        "zpos": _num("zpos"), "zpending": _num("zpending"), "open_positions": open_positions,
        "cluster_cap": cluster_cap, "aggregate_r": aggregate_r,
        "zday_loss": _num("zday_loss"), "zday_profit": _num("zday_profit"), "zstreak": zstreak,
        "acct_ts": acct.get("ts") or acct.get("generated") or "",
    })
    blocked, reason = risk_guards_mod.evaluate_zone(
        _num("zday_loss"), _num("zday_profit"),
        int(zstreak) if zstreak is not None else None,
        open_positions=open_positions,
        aggregate_r=aggregate_r,
        daily_stop_pct=float(_brain_overrides().get("strategy_daily_stop_pct", DAILY_LOSS_STOP)),
        # OBJECTIF JOURNALIER pilotable à CHAUD (BRAIN_OVERRIDES.json) : permet de le désactiver
        # "juste pour aujourd'hui" (mettre une valeur haute) sans redéploiement, et de le réactiver
        # en retirant la clé. Défaut = DAILY_TARGET_HALT (1%). Mesuré : monter au-dessus de 1% EMPIRE.
        daily_target_pct=float(_brain_overrides().get("strategy_daily_target_pct", DAILY_TARGET_HALT)),
        loss_streak_max=LOSS_STREAK_MAX,
        cluster_max_positions=cluster_cap,
        max_aggregate_r=float(_brain_overrides().get(
            "strategy_max_aggregate_r", settings.strategy_max_aggregate_r)))
    return reason if blocked else ""


_POS_TF_CACHE: tuple[float, dict[str, int]] = (0.0, {})
_ev_fail: dict[int, int] = {}     # curseur → nb d'échecs consécutifs (anti-blocage de la pompe)
_EV_MAX_RETRY = 3                 # au-delà : la ligne est mise en quarantaine et le flux repart


async def _pump_zone_events(storage: Storage, state: dict, ev_cursor: int, now: float) -> int:
    """Pompe le journal dédié ZONE_EVENTS.csv (écrit par l'EA) : ingère chaque event en base,
    confirme la pose (ZONE_PENDING), notifie les trades exécutés/clôturés. Retourne le curseur.

    Extraite de la boucle principale pour être TESTABLE : la quarantaine ciblée (retry sur la
    ligne fichier exacte, alerte, saut d'UNE seule ligne) se prouve maintenant par des tests,
    pas seulement par l'arithmétique d'un dict."""
    try:
        old_cursor = ev_cursor
        fail_at = None               # ligne fichier de l'event en cours : cible EXACTE de la quarantaine
        new_cursor, events = _read_zone_events(settings.crypto_bridge_dir, ev_cursor)
        for e in events:
            fail_at = e["line"]
            r = e["reason"]
            try:
                event_key = hashlib.sha256("\x1f".join(
                    str(e.get(k, "")) for k in
                    ("event_ms", "dt", "symbol", "reason", "dir", "entry", "sl", "tp",
                     "lot", "setup_id", "risk_pct", "zone_key")
                ).encode("utf-8")).hexdigest()
                await storage.insert_execution_event(event_key, e)
                if r.startswith("ENTER"):
                    # FILL réel : ouvre le trade dans le ledger, et notif « ✅ TRADE EXÉCUTÉ » SEULEMENT si c'est
                    # une ouverture NOUVELLE (insert réel) → un replay après redémarrage ne re-notifie pas.
                    direction = 1 if e["dir"] == "1" else -1
                    inserted = True
                    try:
                        inserted = await storage.insert_trade_open(
                            int(e["setup_id"]), e["symbol"], "long" if direction == 1 else "short",
                            float(e["entry"]), float(e["sl"]), float(e["tp"]),
                            lot=float(e["lot"] or 0), risk_pct=float(e["risk_pct"] or 0),
                            zone_key=e["zone_key"] or None, event_ms=int(e["event_ms"] or 0) or None)
                    except (ValueError, TypeError) as ie:
                        # inserted=False : sinon la valeur par défaut True survit à l'échec et on notifie
                        # « TRADE EXÉCUTÉ » pour un trade ABSENT du ledger (contrat : notif ⇔ insert réel).
                        inserted = False
                        log.warning("insert_trade_open %s échoue (%s)", e["symbol"], type(ie).__name__)
                    if inserted:
                        row = {"symbol": e["symbol"], "dir": "BUY" if direction == 1 else "SELL",
                               "entry": e["entry"], "sl": e["sl"], "tp": e["tp"], "lot": e["lot"],
                               "risk_pct": e["risk_pct"] or "non mesure"}
                        pv = _pivots_cache.get(e["symbol"])
                        _ins = get(e["symbol"])
                        try:
                            # Même correction que pour les signaux : les paliers se filtrent sur
                            # le PRIX COURANT, et s'affichent aux décimales de l'instrument.
                            scen = _tp_scenarios(
                                float(e["entry"]), float(e["tp"]), float(e["sl"]), direction, pv,
                                cur_price=_price_cache.get(e["symbol"]),
                                digits=(_ins.digits if _ins else 8))
                        except (ValueError, TypeError):
                            scen = None
                        await notify_mod.send(notify_mod.format_trade(row, pivots=pv, scenarios=scen))
                        log.info("TRADE EXÉCUTÉ %s %s entry=%s", e["symbol"], e["dir"], e["entry"])
                elif r.startswith("EXIT"):
                    # CLOSE réel : clôt le ledger (result_r) — AUTO-GUÉRISON si pas d'ENTER (perdu pendant un arrêt).
                    # L'EA met le PRIX DE SORTIE dans le champ entry et le PROFIT dans le champ lot.
                    # Notif « 🏁 TRADE CLÔTURÉ » SEULEMENT sur une clôture NOUVELLE (res non None) → replay silencieux.
                    res = None
                    try:
                        res = await storage.update_trade_close(
                            int(e["setup_id"]), float(e["entry"]), float(e["lot"]),
                            symbol=e["symbol"], dir_=("long" if e["dir"] == "1" else "short"))
                    except (ValueError, TypeError):
                        res = None
                    if res:
                        await notify_mod.send(notify_mod.format_trade_closed(
                            res["symbol"], res["dir"], res.get("result_r"), e["lot"]))
                        log.info("TRADE CLÔTURÉ %s %s R=%s", e["symbol"], r, res.get("result_r"))
                    # MÉMOIRE PAR INSTRUMENT : un stop touché met CET actif en pause, un gain
                    # remet son compteur à zéro. Volontairement HORS du `if res` : la pause doit
                    # tenir même si la base est indisponible — c'est un garde-fou, pas un rapport.
                    _note_trade_exit(e["symbol"], r, e["lot"], now,
                                     event_id=str(e.get("event_ms") or "") + "|" + str(e.get("setup_id") or ""))
                elif r.startswith("ZONE_PENDING_FAIL"):
                    log.info("pose ordre ÉCHOUÉE %s %s entry=%s", e["symbol"], r, e["entry"])
                elif r == "LOT_OR_MARGIN":
                    # TRANSPARENCE : setup valide mais lot < lot min (risque trop petit pour la distance de SL) →
                    # on ne trade pas, et on le DIT (1× par setup) au lieu d'un silence. dépot du zone_id dans setup_id.
                    zid = e["setup_id"]
                    if zid not in _lot_warned:
                        _lot_warned.add(zid)
                        await notify_mod.send(notify_mod.format_order_unsized(e["symbol"]))
                    log.info("ordre NON DIMENSIONNÉ %s (lot<min) entry=%s", e["symbol"], e["entry"])
                elif r.startswith("ZONE_PENDING_"):
                    # ORDRE PLACÉ (succès) : notif « 📌 ORDRE PLACÉ » 1× par setup (type limit/stop dans la raison).
                    otype = r[len("ZONE_PENDING_"):]
                    zid = e["setup_id"]
                    st = state.get(zid)
                    already = bool((st and st.get("placed_notified")) or (zid in _placed_notified))
                    if not already:
                        _placed_notified.add(zid)
                        if st is not None:
                            st["placed_notified"] = True
                        row = {"symbol": e["symbol"], "entry": e["entry"], "sl": e["sl"], "tp": e["tp"],
                               "lot": e["lot"], "risk_pct": e["risk_pct"]}
                        await notify_mod.send(notify_mod.format_order_placed(row, otype))
                    log.info("pose ordre %s %s entry=%s", e["symbol"], r, e["entry"])
            except Exception as ex:  # noqa: BLE001 — un event en panne ne tue pas la boucle…
                log.warning("event %s %s: %s: %s", e.get("symbol"), r, type(ex).__name__, ex)
                # …mais il ne doit pas non plus être PERDU EN SILENCE. Le `continue` du 19/07
                # jetait l'event à la PREMIÈRE panne transitoire (base indisponible une seconde),
                # sans retry ni alerte : trou muet dans la mesure. On re-lève vers la quarantaine
                # ci-dessous, qui connaît désormais la ligne EXACTE (fail_at) : les lignes déjà
                # traitées sont acquises, la fautive est retentée _EV_MAX_RETRY fois puis mise de
                # côté SEULE, en le disant (le gel-772-fois du 20/07 ne peut pas revenir).
                raise
        ev_cursor = new_cursor
        _ev_fail.clear()             # lot complet traité : plus aucun échec en cours de suivi
    except Exception as e:  # noqa: BLE001
        # QUARANTAINE (leçon du 20/07 14h02, CIBLÉE le 21/07) : une ligne qui échoue faisait
        # reculer le curseur, donc la MÊME ligne était rejouée sans fin (772 fois) et TOUT le
        # flux restait bloqué derrière. Depuis le 21/07 elle vise la ligne fichier EXACTE
        # (fail_at) et non plus la première du lot : plus de ligne innocente mise de côté ni
        # rejouée pendant les retries (le rejeu doublait p.ex. le streak via _note_trade_exit).
        at = fail_at if fail_at is not None else old_cursor
        # un SEUL échec suivi à la fois : sans cette purge, un compteur orphelin survivrait à
        # une rotation du fichier et une ligne NEUVE au même index hériterait de ses échecs.
        for k in list(_ev_fail):
            if k != at:
                _ev_fail.pop(k)
        _ev_fail[at] = _ev_fail.get(at, 0) + 1
        tries = _ev_fail[at]
        if tries >= _EV_MAX_RETRY:
            _ev_fail.pop(at, None)
            ev_cursor = at + 1                               # on saute LA ligne fautive, une seule
            log.error("event ligne %d mise en QUARANTAINE apres %d echecs (%s: %s) — le flux repart",
                      at + 1, tries, type(e).__name__, e)
            try:
                await notify_mod.send(
                    "⚠️ <b>Un événement d'exécution n'a pas pu être enregistré</b>\n\n"
                    f"Ligne {at + 1} du journal ({type(e).__name__}). Elle est mise de côté "
                    "pour que le reste continue d'être traité — les notifications et la mesure "
                    "repartent normalement. Le détail est dans le journal du cerveau.")
            except Exception:                                # noqa: BLE001 — l'alerte ne doit rien casser
                pass
        else:
            ev_cursor = at           # reprise À la ligne fautive : l'acquis n'est pas rejoué
            log.warning("poll zone events: %s: %s (essai %d/%d, reprise ligne %d)",
                        type(e).__name__, e, tries, _EV_MAX_RETRY, at + 1)
    return ev_cursor


def _horizon_open_count(state: dict, tf: str) -> int:
    """Nombre de POSITIONS REMPLIES sur cet horizon (tous symboles).

    LEÇON DU 20/07 09h34 : compter les SIGNAUX SUIVIS saturait le plafond dès le premier cycle et
    faisait annuler les ordres déjà posés (même « chaise musicale » que le cap cluster corrigé le
    19/07). Décision utilisateur : un ordre en attente ne risque RIEN — seules les positions
    remplies comptent. La source est TG_POS.txt, où l'EA écrit le commentaire « ZL:<UT>:<hash> ».
    Fichier absent/illisible → 0 : on ne bloque jamais sur une information manquante."""
    global _POS_TF_CACHE
    want = str(tf).upper()
    now = time.time()
    if now - _POS_TF_CACHE[0] > 10.0:                       # photo EA rafraîchie ~15 s
        counts: dict[str, int] = {}
        try:
            with open(os.path.join(settings.crypto_bridge_dir, "TG_POS.txt"),
                      "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    p = line.strip().split(";")
                    if not p or p[0] != "P" or len(p) < 12:
                        continue
                    cmt = p[11]                              # « ZL:<UT>:<hash> » (EA ≥ 20/07)
                    if not cmt.startswith("ZL:"):
                        continue
                    bits = cmt.split(":")
                    if len(bits) >= 3:
                        counts[bits[1].upper()] = counts.get(bits[1].upper(), 0) + 1
        except OSError:
            counts = {}
        _POS_TF_CACHE = (now, counts)
    return int(_POS_TF_CACHE[1].get(want, 0))


def _risque_ouvert_par_sens(symbol: str) -> dict[str, float]:
    """Risque (% d'équité) déjà porté par les POSITIONS OUVERTES de ce symbole, par sens.

    Lit TG_POS.txt, écrit par l'EA : `P;ticket;symbole;BUY|SELL;lot;entrée;sl;tp;…`. Le risque
    d'une position vaut |entrée−SL| × lot ramené à l'équité — on le reconstruit à partir du P&L
    flottant quand c'est possible, sinon on rend 0 (jamais une valeur inventée).
    Fichier absent/illisible → {} : on n'annote rien plutôt que de mentir."""
    out: dict[str, float] = {"long": 0.0, "short": 0.0}
    try:
        chemin = os.path.join(settings.crypto_bridge_dir, "TG_POS.txt")
        with open(chemin, "r", encoding="utf-8", errors="ignore") as f:
            lignes = f.read().splitlines()
    except OSError:
        return out
    for l in lignes:
        p = l.split(";")
        # `P;ticket;symbole;BUY|SELL;lot;entrée;sl;tp;pnl;origine;heure;commentaire;RISQUE%`
        # La 13e colonne est écrite par l'EA (lui seul connaît la valeur du point du broker). Si
        # elle manque — EA pas encore recompilé — on rend 0 : on n'annote rien plutôt que de deviner.
        if not p or p[0] != "P" or len(p) < 13 or p[2] != symbol:
            continue
        try:
            risque = float(p[12])
        except ValueError:
            continue
        if risque <= 0:
            continue
        out["long" if p[3].upper().startswith("B") else "short"] += risque
    return out


#: Statuts de zone qui tuent le plan : la zone n'est plus tradable, republier serait mentir.
#: L'ABSENCE d'une zone du tour courant n'en fait PAS partie — c'est le rôle de l'anti-churn.
ZONE_STATUTS_MORTS = ("invalidated", "choch_invalidated", "mitigated")


def _zone_morte(statut_zone: dict, zone_id: str) -> bool:
    """La zone de ce setup porte-t-elle un statut DUR sur la carte fraîche ?

    Détail qui compte : le scénario B porte un zone_id suffixé « :B » alors que sa ZONE est la même
    que celle du scénario A. Sans retirer ce suffixe, la jambe B ne serait jamais rapprochée de sa
    zone et survivrait à l'invalidation qui vient de tuer sa jumelle.

    Zone introuvable dans la carte (statut inconnu) → on ne retire RIEN : l'absence n'est pas une
    invalidation, et dans le doute l'ordre déjà posé garde sa place."""
    base = zone_id[:-2] if zone_id.endswith(":B") else zone_id
    return statut_zone.get(base, "") in ZONE_STATUTS_MORTS


def _base_idee(zone_id: str) -> str:
    """Base d'IDÉE d'un setup : le zone_id sans le suffixe ':B'. Le jumeau A (repli) et B (cassure)
    d'une MÊME zone partagent donc la même base → ils comptent pour UNE seule idée, jamais deux."""
    z = str(zone_id or "")
    return z[:-2] if z.endswith(":B") else z


def _annoter_plafond_shadow(symbol: str, setups: list) -> None:
    """CAP « UNE seule idée par ACTIF et par SENS » — décision utilisateur du 22/07 (les cours d'abord).

    POURQUOI : le vrai empilement, ce sont DEUX IDÉES DIFFÉRENTES (zones/horizons distincts) sur le
    même actif dans le même sens, qui se remplissent ensemble et gagnent/perdent ENSEMBLE — un seul
    pari doublé. Mesuré : sur 17 empilements, la 2e jambe a perdu 13 fois / gagné 4 (−9,28 R), et
    10/17 étaient corrélés. Les cours : « jamais deux fois le même pari, préférer la corrélation
    nulle » (DEEP_SMART_MONEY_CONCEPTS.md:540-542) ; « même risque par position » (GESTION:431).

    RÈGLE, appliquée en top-down (l'horizon le PLUS HAUT est servi le premier, jamais l'inverse) :
    on n'ARME qu'UNE idée par (actif, sens). S'il y a déjà une POSITION ouverte sur ce sens, ou une
    AUTRE idée déjà armée ce tour, le setup est retenu (`cap_ss_block`). Le jumeau A/B d'une même
    zone = une seule idée (même base) → il n'est jamais bloqué par lui-même.

    Un seuil de % ne convient PAS ici : un simple setup H4 vaut déjà 1,0 %, il sauterait un cap à
    0,50 %. Le bon critère est un COMPTE d'idées, pas un montant.

    Blocage SOUPLE (via guard_reason → CAP_ACTIF_SENS) : retient une NOUVELLE pose, n'annule JAMAIS
    un ordre déjà posé. Le risque cumulé reste annoté à titre de mesure. `enforce=False` → simple
    observation, rien n'est retenu (les 3 horizons continuent d'armer)."""
    if not setups:
        return
    enforce = bool(getattr(settings, "strategy_cap_symbole_sens_enforce", False))
    deja = _risque_ouvert_par_sens(symbol)                 # risque des POSITIONS ouvertes, par sens
    cumul = dict(deja)
    idees_armees: dict[str, set[str]] = {"long": set(), "short": set()}
    rang = {"H4": 0, "H1": 1, "M15": 2}
    for s in sorted(setups, key=lambda x: (rang.get(str(x.tf).upper(), 9), str(x.zone_id))):
        sens = "long" if str(s.direction) == "long" else "short"
        base = _base_idee(s.zone_id)
        if getattr(s, "meta", None) is None:
            s.meta = {}
        # --- annotation de mesure (risque cumulé), inchangée ---
        risque = float(getattr(s, "risk_pct", 0.0) or 0.0)
        cumul[sens] = cumul.get(sens, 0.0) + risque
        s.meta["cap_ss_deja_ouvert_pct"] = round(deja.get(sens, 0.0), 4)
        s.meta["cap_ss_cumul_pct"] = round(cumul[sens], 4)
        # --- règle « une idée par actif+sens » ---
        deja_position = deja.get(sens, 0.0) > 1e-9         # une position est déjà ouverte sur ce sens
        autre_idee = bool(idees_armees[sens] and base not in idees_armees[sens])
        refuse = deja_position or autre_idee
        s.meta["cap_ss_aurait_refuse"] = bool(refuse)
        s.meta["cap_ss_block"] = bool(enforce and refuse)
        if not refuse:
            idees_armees[sens].add(base)                   # cette idée occupe désormais la place


def _symbols() -> list[str]:
    if settings.strategy_symbols.strip():
        return [s.strip() for s in settings.strategy_symbols.replace(";", ",").split(",") if s.strip()]
    return list(INSTRUMENTS.keys())


async def _of_state_for(storage: Storage, symbol: str) -> dict | None:
    key = of_key_for(symbol)
    if not key:
        return None
    state = await storage.load_of_state(f"{key}USDT")
    if not state:
        return {"_status": "MISSING", "_age_s": None}
    try:
        ts_ms = int(state.get("ts") or 0)
        age_s = max(0.0, time.time() - ts_ms / 1000.0)
    except (TypeError, ValueError):
        age_s = float("inf")
    state["_age_s"] = round(age_s, 1) if age_s != float("inf") else None
    state["_status"] = "OK" if age_s <= settings.strategy_of_max_age_seconds else "STALE"
    return state


async def _ai_followup(storage: Storage, s, row_id: int | None) -> None:
    """Analyse IA structurée, persistée puis notifiée, sans effet d'exécution."""
    try:
        if s.meta is None:
            s.meta = {}
        try:
            s.meta["historical_evidence"] = await storage.ai_evidence(
                s.symbol, s.kind, s.tf, s.direction, days=90)
        except Exception as e:
            log.warning("preuves IA %s indisponibles: %s", s.symbol, type(e).__name__)
            s.meta["historical_evidence"] = {
                "window_days": 90, "scopes": [], "ai_calibration": [],
                "status": "UNAVAILABLE",
            }
        acct = _read_kv(settings.crypto_bridge_dir, "ACCT.txt")
        s.meta["account_snapshot"] = {
            k: acct.get(k) for k in (
                "equity", "balance", "zday_loss", "zday_profit", "zstreak",
                "zpos", "zpending", "zday_committed", "acct_committed",
                "acct_unbounded", "zdd",
            ) if acct.get(k) not in (None, "")
        }
        deep = int((s.meta or {}).get("stars", 0)) >= settings.strategy_ai_pro_stars
        model = ai_mod.model_for(deep)
        if row_id is not None:
            await storage.mark_ai_requested(row_id, model)
        result = await ai_mod.analyze(s, deep=deep)
        if row_id is not None:
            await storage.save_ai_shadow(row_id, result, model)
        if result.get("status") == "OK":
            await notify_mod.send(ai_mod.format_analysis(s, result))
        elif result.get("status") == "ERROR":
            await notify_mod.send(
                f"⚠️ <b>IA SHADOW INDISPONIBLE — {s.symbol}</b>\n"
                "Le signal reste enregistré. Aucun poids IA n'a été appliqué.")
    except Exception as e:  # noqa: BLE001
        log.warning("ai followup %s: %s", s.symbol, type(e).__name__)


def _explain_feed_drops(symbol: str, statut_zone: dict, poi_setups: list, armable: list,
                        dead: list, shadow_off: list, posables: list, feed_setups: list,
                        state: dict) -> None:
    """DIT pourquoi une zone qui PORTE DÉJÀ UN ORDRE quitte le flux. Diagnostic seul, aucune décision.

    Pourquoi (30/07) : côté EA, toutes ces situations produisent le MÊME événement `ZONE_CANCEL_ABSENT`
    — zone retirée de la carte, zone désarmée, porte de mesure fermée, autre zone préférée, flux périmé.
    Indiscernables dans le journal, donc impossible de répondre à « pourquoi mon ordre est parti ? »
    autrement qu'en devinant. Constaté : US500m annulé à 06h29 puis reposé à 07h18 sur la MÊME zone —
    elle n'était pas morte, elle avait juste disparu un moment, et rien ne disait pourquoi.

    On ne journalise QUE les zones qui portaient un ordre réel (le reste est du bruit), et seulement au
    CHANGEMENT de raison (cycle de 5 min : sinon une même cause écrirait une ligne toutes les 5 min).
    """
    try:
        placed = {zid for zid, st in (state or {}).items()
                  if st.get("symbol") == symbol
                  and (st.get("placed_notified") or zid in _placed_notified)}
        if not placed:
            return
        present = {s.zone_id for s in feed_setups}
        par_zid = {s.zone_id: s for s in poi_setups}
        for zid in sorted(placed - present):
            s = par_zid.get(zid)
            if s is None:
                # La zone n'a produit AUCUN setup ce cycle : son statut dit pourquoi (le registre garde
                # toutes les zones, vivantes et mortes). `:B` = scénario jumeau, même zone physique.
                statut = statut_zone.get(zid) or statut_zone.get(zid.removesuffix(":B"))
                raison = f"zone {statut}" if statut else "zone plus cartographiée (aucun setup ce cycle)"
            elif s in dead:
                raison = "plan déjà mort (stop franchi)"
            elif s in shadow_off:
                raison = f"shadow — {(s.meta or {}).get('feed_skip')}"
            elif s not in armable:
                raison = f"porte de mesure — {(s.meta or {}).get('feed_selection')}"
            elif s in posables:
                raison = f"non retenue au flux — {(s.meta or {}).get('feed_selection')}"
            else:
                raison = "écartée (cause non identifiée)"
            if _drop_logged.get(zid) != raison:
                _drop_logged[zid] = raison
                log.info("ORDRE VA ETRE ANNULE %s zone=%s : %s", symbol, zid, raison)
        for zid in list(_drop_logged):          # la zone est revenue : on réarme le journal
            if zid in present:
                _drop_logged.pop(zid, None)
    except Exception as e:                      # noqa: BLE001 — un diagnostic ne casse jamais un cycle
        log.warning("explication des retraits de flux %s : %s", symbol, type(e).__name__)


def _hold_and_log(symbol: str, reason: str, max_hold_s: float | None = feeds_mod._HOLD_MAX_S) -> str:
    """Maintient le feed d'un symbole non recalculé ce cycle, et DIT ce qu'il a fait.

    Le silence était le vrai défaut : une zone retirée par décision (mitigée, biais contraire) et un
    symbole simplement muet (bougies STALE, marché fermé, OSError) produisaient le MÊME événement côté
    EA — `ZONE_CANCEL_ABSENT` — sans rien dans le journal pour les distinguer. On ne journalise qu'au
    CHANGEMENT d'issue (cycle de 5 min : sinon un marché fermé écrirait une ligne toutes les 5 min)."""
    # max_hold_s=None → maintien NON borné (marché fermé) : `expiry=`, laissé intact, reste le garde-fou.
    borne = float("inf") if max_hold_s is None else float(max_hold_s)
    try:
        issue = feeds_mod.hold_feed(settings.crypto_bridge_dir, symbol, reason, max_hold_s=borne)
    except Exception as e:                           # noqa: BLE001 — un maintien ne doit JAMAIS casser le cycle
        log.warning("maintien du feed %s impossible : %s", symbol, type(e).__name__)
        return "erreur"
    marque = f"{issue}:{reason}"
    if _feed_hold_logged.get(symbol) != marque:
        _feed_hold_logged[symbol] = marque
        if issue == "maintenu":
            log.info("feed MAINTENU %s (%s) : ordre(s) en attente préservé(s), rien de recalculé", symbol, reason)
        elif issue == "borne":
            log.warning("feed LÂCHÉ %s (%s) : maintien trop long → l'EA va annuler (aveugle trop longtemps)",
                        symbol, reason)
        elif issue == "vide":
            log.debug("feed %s déjà vide (%s) : rien à maintenir", symbol, reason)
    return issue


async def process_symbol(storage: Storage, symbol: str, state: dict, now_ts: float) -> None:
    ins = get(symbol)
    if ins is None:
        return
    now_utc = dt.datetime.now(dt.timezone.utc)
    if not is_open(symbol, now_utc.weekday(), now_utc.hour):
        # Aucun prix nouveau = aucune nouvelle décision. Les suivis existants ne doivent pas
        # être clôturés artificiellement pendant le week-end.
        for st in state.values():
            if st.get("symbol") == symbol:
                st["last_seen_ts"] = now_ts
        # ... et l'ORDRE déjà posé non plus (30/07). Sans ce maintien, le POI figé se PÉRIMAIT au bout
        # de 15 min (ZoneFeedMaxAgeMinutes) et l'EA annulait le pending dès le premier tick au retour
        # du marché : ZONE_CANCEL_ABSENT sans aucune cause réelle. Maintien NON borné ici — rien ne
        # peut arriver marché fermé, et `expiry=` (intact) reste le vrai garde-fou de péremption.
        _hold_and_log(symbol, "marche ferme", max_hold_s=None)
        return
    bar_health = {
        tf: bars_mod.file_status(
            settings.crypto_bridge_dir, symbol, tf, settings.strategy_bars_max_age_seconds,
            weekend_open=ins.weekend_open)
        # H1 ajouté (contrat K4) : l'EA exporte BARS_<SYM>_H1.csv comme les H4/M15. Son absence ne
        # doit RIEN casser — elle fait simplement sauter l'horizon « day » (fail-safe).
        for tf in ("D1", "H4", "H1", "M15")
    }
    if bar_health["D1"]["status"] != "OK" or bar_health["H4"]["status"] != "OK":
        log.warning("barres coeur indisponibles %s D1=%s H4=%s", symbol,
                    bar_health["D1"]["status"], bar_health["H4"]["status"])
        # Données absentes ≠ signal disparu : sans bougies fraîches on ne peut rien
        # évaluer, donc on n'invalide PAS les suivis (même doctrine que marché fermé).
        for st in state.values():
            if st.get("symbol") == symbol:
                st["last_seen_ts"] = now_ts
        # Même doctrine pour l'ORDRE POSÉ (30/07) : cette sortie précoce n'appelle pas write_feeds,
        # donc le POI se périmait et l'EA annulait. Ici le maintien est BORNÉ : marché ouvert mais
        # nous sommes aveugles — au-delà de la borne, mieux vaut lâcher l'ordre que le tenir sans
        # surveillance. C'est ce chemin qui a annulé STOXX50m/EURJPYm/NZDUSDm dans la nuit du 30/07.
        _hold_and_log(symbol, f"bougies D1={bar_health['D1']['status']} H4={bar_health['H4']['status']}")
        return
    d1 = bars_mod.read_bars(settings.crypto_bridge_dir, symbol, "D1")
    h4 = bars_mod.read_bars(settings.crypto_bridge_dir, symbol, "H4")
    ltf = bars_mod.read_bars(settings.crypto_bridge_dir, symbol, "M15")
    if len(h4) < 10 or len(d1) < 6:
        _hold_and_log(symbol, f"historique court (H4={len(h4)} D1={len(d1)})")
        return
    of_state = await _of_state_for(storage, symbol)

    synergy = synergy_mod.read_synergy(settings.crypto_bridge_dir, symbol)   # TC/TV/macro/news en synergie
    _sources_obs[symbol] = {"synergy": synergy, "bars": bar_health}          # matière du contrat K1
    _pivots_cache[symbol] = pivots_mod.from_prev_day(d1)                      # pour enrichir le message trade

    # TROIS HORIZONS EXÉCUTÉS (contrat K5, décision utilisateur 20/07) : la MÊME séquence des cours
    # est jouée sur trois unités de temps de cartographie — H4 (swing), H1 (day), M15 (intraday).
    # Le biais D1→H4 reste un VETO pour les trois (charte) : on passe donc toujours les vraies H4
    # en `bias_bars`. Correspondance d'UT des cours pour le DÉCLENCHEUR : zones H4 → M15,
    # zones H1 → M15, zones M15 → M1 si l'EA l'exporte, sinon M15 lui-même (repli documenté).
    m1 = bars_mod.read_bars(settings.crypto_bridge_dir, symbol, "M1")
    map_bars = {"H4": h4, "H1": bars_mod.read_bars(settings.crypto_bridge_dir, symbol, "H1"),
                "M15": ltf}
    trigger_bars = {"H4": ltf, "H1": ltf, "M15": (m1 or ltf)}
    caps = settings.horizon_max_positions
    mults = settings.horizon_risk_mult
    bias = None
    zones: list = []
    setups: list[Setup] = []
    # ARMEMENT « suivre le 4h quand le Jour est en range » (décision utilisateur 22/07, DÉMO = Zone 1).
    # compute_bias vétote un actif quand le Jour est en range — mais ÉCARTER pour cette SEULE raison
    # n'est PAS un cours (bias.h4_only_shadow_bias le documente et le mesure en shadow). Si le flag est
    # ON et que le 4h a une direction, on IMPOSE le biais-substitut (sens du 4h) à map_symbol via
    # `bias_override` : les mêmes zones sont ARMÉES dans le sens du 4h au lieu de rester muettes. Le
    # veto « 4h OPPOSÉ au Jour » reste FERMÉ (h4_only_shadow_bias renvoie None → op_override None).
    op_override = None
    if settings.strategy_h4_only_arm:
        base_bias = bias_mod.compute_bias(symbol, d1, h4)
        if base_bias.veto:
            op_override = bias_mod.h4_only_shadow_bias(base_bias)   # None si 4h opposé ou 4h sans direction
            if op_override is not None:
                op_override.note = "Jour en range — on suit le 4h (armé sur démo, mesuré)"
    h4_only_armed = op_override is not None
    for tf in (settings.horizon_list or ["H4"]):
        bars_tf = map_bars.get(tf)
        if bars_tf is None:
            log.info("horizon %s inconnu pour %s — passe ignoree", tf, symbol)
            continue
        if tf != "H4" and bar_health.get(tf, {}).get("status") != "OK":
            # FAIL-SAFE : bougies absentes ou perimees = aucune decision possible sur cet horizon.
            log.info("horizon %s SAUTE pour %s : bougies %s", tf, symbol,
                     bar_health.get(tf, {}).get("status"))
            continue
        if len(bars_tf) < 10:
            log.info("horizon %s SAUTE pour %s : %d bougies (<10)", tf, symbol, len(bars_tf))
            continue
        b, z, st = map_symbol(ins, d1, bars_tf, ltf_bars=trigger_bars.get(tf, ltf), of_state=of_state,
                              tf=tf, bias_bars=h4, bias_override=op_override,
                              pilot_fvg_needs_sweep=settings.strategy_fvg_needs_sweep, synergy=synergy,
                              abnormal_atr_k=settings.strategy_abnormal_atr_k,
                              veto_abnormal=settings.strategy_veto_abnormal,
                              multi_ob=settings.strategy_multi_ob,
                              choch_perime=settings.strategy_choch_perime,
                              pd_dealing_range=settings.strategy_pd_dealing_range,
                              equal_tol_atr=settings.strategy_equal_tol_atr,
                              synergy_veto=settings.strategy_synergy_veto_enabled,
                              of_veto_enabled=settings.strategy_of_veto_enabled,
                              of_arm_min=settings.strategy_of_arm_min,
                              # LOT 3 : le BOS ne s'oublie plus dès qu'un nouveau pivot se forme.
                              bos_lookback_pivots=settings.strategy_bos_lookback_pivots,
                              # LOT 5 : marge anti-mèche du SL structurel (en ATR).
                              sl_buffer_atr=settings.strategy_sl_buffer_atr,
                              # LOT 4 : second plan « cassure confirmée » (ordre STOP) sur la zone.
                              scenario_b=settings.strategy_scenario_b,
                              # Phase B (22/07) — filtres shadow
                              fvg_min_imbalance=settings.strategy_fvg_min_imbalance_restante,
                              fvg_dead_zone_enforce=settings.strategy_fvg_dead_zone_enforce,
                              fvg_min_width_atr=settings.strategy_fvg_min_width_atr,
                              fvg_thin_enforce=settings.strategy_fvg_thin_enforce,
                              near_threshold=settings.strategy_near_bonus_threshold_atr,
                              session_veto_list=settings.strategy_session_veto_list,
                              session_veto_enforce=settings.strategy_session_veto_enforce,
                              # Phase C (22/07) — SL variable + CHoCH intrazone
                              sl_variable_enabled=settings.strategy_sl_variable_enabled,
                              require_choch=settings.strategy_require_choch_intrazone,
                              # 23/07 — seuil minimal de confirmation (n'arme que sur réaction franche, mesuré)
                              confirm_min_score=settings.strategy_confirm_min_score,
                              # 19/08 — INJONCTIONS UTILISATEUR : cassure confirmée → retest →
                              # liquidité balayée → réaction, SL derrière l'invalidation (retest.py).
                              retest_enforce=settings.strategy_retest_enforce,
                              retest_min_body=settings.strategy_retest_min_body,
                              retest_lookback_ltf=settings.strategy_retest_lookback_ltf,
                              retest_exiger_reprise=settings.strategy_retest_exiger_reprise,
                              retest_sl_buffer_atr=settings.strategy_retest_sl_buffer_atr,
                              retest_min_stop_atr=settings.strategy_retest_min_stop_atr,
                              retest_max_stop_atr=settings.strategy_retest_max_stop_atr,
                              retest_rr=settings.strategy_retest_rr,
                              risk_pct_base=float(_brain_overrides().get(
                                  "strategy_risk_pct_base", settings.strategy_risk_pct_base)))
        if bias is None or tf == "H4":
            bias = b                       # le BIAIS publié reste celui du top-down D1→H4
        zones += z
        # GARDE-FOUS PROPORTIONNÉS : risque réduit sur les flux courts, plafond de signaux suivis
        # par horizon. Le plafond ne supprime rien — il retient la pose, la mesure continue.
        h_blocked, h_reason = risk_guards_mod.evaluate_horizon(
            tf, _horizon_open_count(state, tf), caps)
        h_mult = risk_guards_mod.horizon_risk_pct(1.0, tf, mults)     # multiplicateur effectif (borné)
        for s in st:
            s.risk_pct = risk_guards_mod.horizon_risk_pct(s.risk_pct, tf, mults)
            s.meta["horizon_risk_mult"] = h_mult
            s.meta["horizon_cap"] = int(caps.get(tf.upper(), 0) or 0)
            s.meta["horizon_guard"] = h_reason if h_blocked else ""
            if h4_only_armed:
                # Zone 1 (démo) : setup ARMÉ alors que le Jour est en range, direction prise sur le 4h.
                # Marqué pour que la mesure sache d'où il vient (fidèle aux cours : « on suit le 4h »).
                s.meta["engine"] = "h4_only_armed"
                s.meta["bias_d1_real"] = "range"
        setups += st
    if bias is None:
        # Aucun horizon n'a pu tourner (bougies indisponibles) : même doctrine que plus haut —
        # on ne décide rien, et surtout on n'invalide pas les suivis en cours.
        log.warning("aucun horizon exploitable pour %s — aucune décision ce tour", symbol)
        for st_ in state.values():
            if st_.get("symbol") == symbol:
                st_["last_seen_ts"] = now_ts
        _hold_and_log(symbol, "aucun horizon exploitable")   # ne rien décider ≠ annuler (30/07)
        return
    # Photo du biais de CE symbole : elle sert à expliquer, dans le message détaillé d'un AUTRE
    # symbole, pourquoi les instruments muets le sont (D1 en range / H4 contraire = veto).
    _bias_obs[symbol] = {"d1": bias.d1, "h4": bias.h4, "veto": bool(bias.veto),
                         "direction": bias.direction, "ts": now_ts}
    expiry_ts = int(time.time() * 1000) + settings.strategy_zone_expiry_hours * 3600 * 1000

    # ARMEMENT du MOTEUR RANGE fidèle aux cours (décision utilisateur 22/07, DÉMO = Zone 1). Cas visé :
    # le Jour ET le 4h sont en range (US500/AUS200) — le moteur normal se tait ET le suivi-4h (h4_only)
    # ne peut rien suivre. Les cours ne disent PAS « ne rien faire » : ils décrivent la séquence range
    # (borner, renoncer au biais, attendre le prix À UNE BORNE, sweep PUIS cassure, viser l'equilibrium).
    # On n'arme QUE le bras A_bornes (séquence COMPLÈTE, confirmée) ; C_obstacle reste en shadow. La
    # direction vient de l'ÉVÉNEMENT (borne atteinte), jamais d'une prédiction. Risque réduit (mode range).
    range_armed_symbol = False
    if (settings.strategy_range_cours_arm and bias.veto and bias.d1 == "range"
            and bias.h4 not in ("long", "short")):
        try:
            _ltf_r = ltf or trigger_bars.get("M15") or h4
            for rc in range_cours_mod.setups_range_cours(ins, d1, d1, _ltf_r, ltf_tf="M15"):
                if (rc.meta or {}).get("bras") != range_cours_mod.BRAS_BORNES:
                    continue                                   # C_obstacle : reste en shadow (bloc plus bas)
                rc.meta = dict(rc.meta or {})
                rc.meta.update({"engine": "range_cours_armed", "shadow_only": False,
                                "horizon_guard": "", "horizon_cap": 0, "horizon_risk_mult": 1.0})
                rc.risk_pct = round(float(rc.risk_pct or 0.0)
                                    * settings.strategy_range_cours_risk_mult, 4)
                rc.tag = ""                                    # setup EXÉCUTÉ, plus une ligne shadow
                setups.append(rc)
                range_armed_symbol = True
        except Exception as e:  # noqa: BLE001 — l'armement range ne doit jamais tuer la boucle du symbole
            log.warning("range cours arm %s: %s", symbol, type(e).__name__)

    # NEWS avancée PAR DEVISE (calendrier NEWS_CAL.csv) : annotation + kill-switch fenêtré défensif pour CE symbole.
    cal_status = news_mod.calendar_status(settings.crypto_bridge_dir, settings.strategy_calendar_max_age_hours)
    cal = news_mod.load_calendar(settings.crypto_bridge_dir,
                                 max_age_hours=settings.strategy_calendar_max_age_hours)
    news_ctx = news_mod.symbol_news(cal, symbol, now_utc,
                                    window_min=settings.strategy_news_window_min,
                                    warn_min=settings.strategy_news_warn_min)
    news_ctx["source_status"] = cal_status
    for s in setups:
        s.meta["news"] = news_ctx                              # affiché dans le message + persisté (shadow)

    block_reason = _block_reason(settings.crypto_bridge_dir)   # double-garde : news kill-switch + perte jour + streak
    # marché fermé (forex/indices le week-end) : NE PAS tenter d'ordre (l'exécuteur maître spammerait des BuyLimit ratés).
    if not block_reason and not is_open(symbol, now_utc.weekday(), now_utc.hour):
        block_reason = "BLOCK_MARKET_CLOSED"
    if (not block_reason and ins.confirm_mode == "order_flow"
            and settings.strategy_of_require_fresh_for_execution
            and (of_state or {}).get("_status") != "OK"):
        block_reason = f"BLOCK_OF_{(of_state or {}).get('_status', 'MISSING')}"
    if (not block_reason and ins.confirm_mode == "price_action"
            and bar_health["M15"]["status"] != "OK"):
        block_reason = f"BLOCK_LTF_{bar_health['M15']['status']}"
    if not block_reason and news_ctx.get("block"):            # kill-switch news PAR DEVISE prioritaire si event HIGH proche
        block_reason = f"BLOCK_NEWS_{news_ctx.get('ccy') or 'HIGH'}"
    # HYSTÉRÉSIS NEWS (LOT 2) : une fois le symbole écarté pour news, on NE REPOSE RIEN avant la fin
    # de la fenêtre. Sans cela, le blocage clignotait au fil des cycles et l'EA annulait puis
    # reposait l'ordre en boucle (10 annulations news en 6 h le 20/07). On ne prolonge jamais
    # au-delà de la fenêtre : passé l'événement, la porte se rouvre d'elle-même.
    if block_reason.startswith("BLOCK_NEWS"):
        until = news_mod.hold_until(now_ts, news_ctx, settings.strategy_news_window_min)
        prev = _news_hold.get(symbol)
        if prev is None or until > prev[0]:
            _news_hold[symbol] = (until, block_reason)
            _news_hold_logged.discard(symbol)
    else:
        held = _news_hold.get(symbol)
        if held and now_ts < held[0]:
            block_reason = block_reason or held[1]            # fenêtre pas finie → on tient la position
            if symbol not in _news_hold_logged:               # une ligne par fenêtre, pas par cycle
                _news_hold_logged.add(symbol)
                log.info("news %s : refus MAINTENU encore %.0f s (hystérésis, plus d'aller-retour)",
                         symbol, held[0] - now_ts)
        elif held:
            _news_hold.pop(symbol, None)                       # fenêtre passée → reprise normale
            _news_hold_logged.discard(symbol)
    zone_live = _zone_live_enabled(settings.crypto_bridge_dir)
    _apply_loss_pause(symbol, setups, now_ts)

    def _appliquer_gardes(cible: list) -> None:
        """Recalcule la raison de blocage d'un setup et ce qu'elle implique pour l'EA.

        EXTRAIT EN FONCTION le 21/07 après un bug trouvé en production : le POI est écrit depuis
        l'UNION « setups du tour + setups du CACHE » (anti-churn), mais ce calcul ne tournait que
        sur les setups DU TOUR. Un setup passé en cache gardait donc sa raison de blocage GELÉE —
        indéfiniment, puisque le cache est aussi persisté sur disque et rechargé au démarrage.
        Constaté sur POI_USDCADm.txt : `block=PAUSE_APRES_PERTE` réécrit à chaque cycle des heures
        après la suppression de cette porte, et devenu un blocage DUR (donc « annule l'ordre »)
        du seul fait que la raison ne figurait plus parmi les blocages souples.
        Un blocage doit toujours refléter l'instant présent, jamais un état figé."""
        for s in cible:
            # Les portes COMPTE priment ; à défaut, le plafond propre à l'horizon peut retenir la pose.
            # `guard_reason` est le CANAL UNIQUE lu par le feed (feeds.write_feeds y refait le tri
            # dur/souple). La pause après perte doit donc passer par lui — sinon elle reste invisible
            # côté EA et ne retient rien.
            # 21/07 — LA PAUSE PAR ACTIF NE RETIENT PLUS RIEN. Elle n'a JAMAIS été demandée et n'est
            # enseignée NULLE PART : zéro occurrence de « par actif / par paire » dans formations/.
            # Les cours raisonnent par SÉANCE et par COMPTE (« arrêter de trader après 3 trades perdants
            # consécutifs », DEEP_ALTI_SUPPORTS.md:528) et disent l'INVERSE sur la re-entrée (« après une
            # perte, ne pas abandonner : revenir chercher la prochaine opportunité »,
            # DEEP_STRATEGIE_RENTABLE.md:208). Je l'avais inventée après l'incident USDCHF.
            # Elle reste ANNOTÉE (meta['loss_pause']) pour rester MESURABLE — la charte impose
            # l'observation avant toute porte dure — mais elle ne passe plus par `guard_reason`.
            # CAP ACTIF+SENS (22/07) : blocage SOUPLE ajouté au canal unique. Un ordre déjà posé
            # survit (feeds le classe en block_soft) ; seule une NOUVELLE pose corrélée est retenue.
            cap = "CAP_ACTIF_SENS" if (s.meta or {}).get("cap_ss_block") else ""
            s.guard_reason = (block_reason
                              or cap
                              or (s.meta or {}).get("horizon_guard", ""))
            # LOT 2 : on distingue « ce plan est mort » (dur → l'EA annule) de « le compte n'a pas la
            # place d'en ouvrir un de plus » (souple → l'ordre déjà posé SURVIT). La raison reste
            # visible dans les deux cas : rien n'est caché, seule la conséquence change.
            hard, soft = risk_guards_mod.split_block(block_reason, s.guard_reason)
            s.meta["guard_reason"] = s.guard_reason
            # Un refus doit pouvoir s'EXPLIQUER après coup, pas seulement s'affirmer : on joint les
            # compteurs qui ont tranché (cf. _last_block_ctx). Sans ça, les 50 h de BLOCK_CLUSTER du
            # 26-29/07 sont restées indécidables — plafond réellement atteint, ou compteur figé ?
            if s.guard_reason and _last_block_ctx:
                s.meta["guard_ctx"] = dict(_last_block_ctx)
            s.meta["block_hard"] = hard
            s.meta["block_soft"] = soft
            s.meta["bar_health"] = bar_health
            s.meta["zone_live"] = zone_live
            s.meta["execution_mode"] = (
                "blocked" if hard else
                ("capacity_hold" if soft else ("demo_requested" if zone_live else "shadow_only"))
            )

    _appliquer_gardes(setups)
    # STABILITÉ DES ORDRES (anti-churn) : on met en cache chaque setup armé, et on écrit le POI depuis l'UNION
    # = setups du tour + setups cachés encore ACTIFS dans le cycle de vie (dans `state`) mais absents ce tour
    # (confirmation order-flow qui clignote). Ainsi l'ordre reste posé tant que le signal vit → plus de re-pose.
    cache = _setup_cache.setdefault(symbol, {})
    for s in setups:
        validity_h = min(float((s.meta or {}).get("validity_h", 96) or 96),
                         float(settings.strategy_zone_expiry_hours))
        # EXPIRATION : on garde celle du suivi en cours (elle ne doit pas glisser à chaque passe,
        # sinon un plan ne mourrait jamais), mais on la REPLAFONNE à la durée annoncée.
        # BUG MESURÉ LE 21/07 : `prior_expiry` était réutilisé tel quel, sans borne. Cas réel,
        # USTECm:H4:FVG:supply:29361.12 → expiry − announced = 345 600 s = 96,00 h exactement, soit
        # DEUX FOIS le plafond configuré (strategy_zone_expiry_hours = 48), avec un ordre encore
        # vivant et un libellé annonçant toujours « swing (quelques jours) ». Le réglage disait 48,
        # le système vivait 96 : une incohérence interne, pas un choix.
        _st = state.get(s.zone_id) or {}
        prior_expiry = _st.get("expiry_ts")
        annonce = _st.get("announced_ts")
        if prior_expiry and annonce:
            # borne dure : jamais plus loin que « annoncé + validité ». Ne raccourcit que ce qui
            # dépasse ; n'annule aucun ordre — seule l'échéance transmise à l'EA change.
            prior_expiry = min(float(prior_expiry), float(annonce) + validity_h * 3600.0)
        s.meta["expiry_ms"] = int(
            (float(prior_expiry) if prior_expiry else now_ts + validity_h * 3600.0) * 1000)
        # HORIZON HONNÊTE : la durée annoncée est la validité RÉELLE après plafonnement par
        # strategy_zone_expiry_hours — plus de « swing (quelques jours) » sur un signal qui meurt en 48 h.
        s.meta["validity_h"] = validity_h
        s.meta["horizon_label"] = horizon_label(s.tf, validity_h)
        s.meta["horizon"] = horizon_key(s.tf)
        cache[s.zone_id] = s
    momentary_ids = {s.zone_id for s in setups}
    # STATUT ACTUEL DES ZONES, tel que la carte fraîche vient de le recalculer ce tour.
    # (`zones` accumule le `kept` de chaque horizon : chaque zone y est passée par
    # refresh_zone_status et par la péremption CHoCH juste avant d'arriver ici.)
    statut_zone = {make_zone_id(z, ins.digits): z.status for z in zones}
    poi_setups = list(setups) + [
        cache[zid] for zid in list(cache)
        if zid in state and zid not in momentary_ids
        # LE PLAN PUBLIÉ DOIT DÉCRIRE LA CARTE D'AUJOURD'HUI (21/07).
        # Un setup repris du cache repartait au feed avec le statut de zone qu'il avait au moment
        # de sa mise en cache. Cas réel journalisé : USTECm:M15:FVG:supply:29415.9 — ordre 2987460826
        # resté vivant ~30 min sur une zone que la carte avait déjà abandonnée, jusqu'au
        # ZONE_CANCEL_ABSENT. Les cours sont nets : « après un CHoCH, TOUTES les zones du sens
        # précédent deviennent invalides d'un coup » (DEEP_SMART_MONEY_CONCEPTS.md:244) et « comblée
        # entièrement → plus d'imbalance » (:288).
        # VOLONTAIREMENT ÉTROIT : on ne retire que sur un statut DUR. L'ABSENCE du tour ne retire
        # RIEN — c'est précisément ce que l'anti-churn protège (confirmation qui clignote), et un
        # ordre en attente ne doit jamais être annulé sans raison dure.
        and not _zone_morte(statut_zone, zid)]
    # CAP « risque cumulé par actif ET par sens » sur l'ENSEMBLE PUBLIÉ (tour + cache) : c'est ici,
    # sur poi_setups, qu'il faut le calculer — sinon un setup du cache pourrait s'empiler avec un
    # setup du tour sans être vu. Il annote, et pose cap_ss_block quand le flag d'enforce est actif.
    _annoter_plafond_shadow(symbol, poi_setups)
    # Les setups repris du CACHE n'ont pas traversé le calcul ci-dessus : sans cette ligne, ils
    # partent au feed avec la raison de blocage qu'ils portaient au moment de leur mise en cache
    # (potentiellement d'il y a des heures, voire d'avant un redémarrage — le cache est persisté).
    # Le feed doit décrire MAINTENANT. (Vient APRÈS le cap pour lire cap_ss_block.)
    _appliquer_gardes(poi_setups)
    # ARMEMENT : le juge passe AVANT la sélection du feed. Une brique rétrogradée sort des candidats
    # (elle ne pilotera aucun ordre) mais reste dans poi_setups — donc toujours persistée, indexée,
    # affichée et mesurée. Retirer le perdant AVANT la sélection laisse en plus la place à une
    # brique saine du même sens : on ne perd pas l'opportunité, on change seulement de porteur.
    # IMPORTANT : le prix pour la clôture/TP1 doit être à la MÊME ÉCHELLE que entry/sl/tp (barres MT5 démo).
    # Le prix order-flow (of_state, Binance) est une AUTRE échelle → l'utiliser fermait le signal instantanément.
    # Le prix de suivi vient de la bougie la PLUS FINE disponible et fraîche (même échelle broker) :
    # un signal intraday M15 suivi au dernier close H4 réagirait avec jusqu'à 4 h de retard sur son
    # propre stop. On reste sur les barres MT5 — jamais le prix Binance, qui est une autre échelle.
    cur_px = None
    for _tf, _bars in (("M15", ltf), ("H1", map_bars.get("H1")), ("H4", h4)):
        if _bars and bar_health.get(_tf, {}).get("status") == "OK":
            cur_px = _bars[-1].close
            break
    if cur_px is None and h4:
        cur_px = h4[-1].close
    if cur_px is not None:
        _price_cache[symbol] = cur_px          # prix MT5 (échelle du setup) pour l'évaluation de clôture

    armable = _gate_armable(
        poi_setups, _verdicts(), _gate_settings()["min_n"],
        require_proof=settings.strategy_gate_require_proof_for_live)
    # PLAN DÉJÀ MORT : le prix a franchi le stop → l'EA refuse de le poser (à juste titre). Si on
    # continue de le publier, il le repose et l'annule en boucle : constaté sur GBPUSDm le 21/07,
    # 6 poses/annulations en 5 minutes sur la MÊME cassure. Le même test protège déjà les messages
    # (lifecycle.plan_already_dead) ; il manquait ici, à l'autre bout de la chaîne.
    # Le setup n'est PAS supprimé : il reste dans poi_setups, donc cartographié, persisté et mesuré.
    dead = [s for s in armable
            if s.zone_id in _plans_morts or lifecycle_mod.plan_already_dead(s, cur_px)]
    if dead:
        nouveaux = 0
        for s in dead:
            deja = s.zone_id in _plans_morts
            s.meta["feed_skip"] = "PLAN_MORT_DEFINITIF" if deja else "PLAN_DEJA_MORT"
            if not deja:
                _plans_morts[s.zone_id] = now_ts     # la mort est DÉFINITIVE : plus de réarmement
                nouveaux += 1
        if nouveaux:
            log.info("feed : %d plan(s) MORT(S) DÉFINITIVEMENT sur %s (stop franchi, prix=%s) — "
                     "ils ne se réarmeront plus", nouveaux, symbol, cur_px)
    # PAUSE APRÈS PERTE (anti revenge-trade, par instrument) : même endroit, même philosophie que
    # PLAN_DEJA_MORT — on retient la POSE, on ne supprime rien. Les autres actifs ne sont pas touchés.
    # SHADOW = mesuré mais NON publié au feed (aucun ordre live). Deux sources (décisions user 23/07) :
    #  • scénario B (ordre STOP, tagué NON_ENSEIGNÉ) tant que strategy_scenario_b_enforce=False ;
    #  • instruments peu liquides retirés du live (strategy_shadow_symbols : HK50m/XPTUSDm/USDCNHm).
    # Ils restent BÂTIS, persistés et résolus (mesure via omni_setups INTACTE — la boucle `for s in
    # setups` plus bas les insère pareil) ; seule la POSE d'un ordre est retenue. Réversible par config.
    shadow_syms = {x.strip() for x in settings.strategy_shadow_symbols.replace(";", ",").split(",") if x.strip()}
    shadow_horizons = {x.strip().lower() for x in settings.strategy_shadow_horizons.replace(";", ",").split(",") if x.strip()}
    # 31/07 — LISTE SÉPARÉE POUR LE SCÉNARIO B. Le 23/07, retirer M15 du live visait le scénario A
    # (mesuré faible). Mais le filtre s'appliquait aux DEUX scénarios : il éteignait donc aussi
    # M15|B, qui est le PREMIER gisement mesuré du système (+34R sur 211, 57.8 % de réussite, contre
    # -6R sur 365 pour M15|A). Punir B pour les résultats de A n'a aucun sens : ce sont deux plans
    # différents sur la même zone. Les deux listes sont désormais indépendantes.
    shadow_horizons_b = {x.strip().lower() for x in
                         getattr(settings, "strategy_shadow_horizons_b", "").replace(";", ",").split(",") if x.strip()}
    shadow_off = []
    for s in armable:
        why = _shadow_skip_reason(s, shadow_syms, shadow_horizons, shadow_horizons_b,
                                  settings.strategy_scenario_b_enforce)
        if why:
            s.meta["feed_skip"] = why
            shadow_off.append(s)
    posables = [s for s in armable if s not in dead and s not in shadow_off]   # la pause est déjà annotée plus haut
    feed_setups = _select_feed_setups(posables, state, now_ts)
    # LOT 2 : dire au feed si un ordre EXISTE déjà sur cette zone (événement ZONE_PENDING_* reçu).
    # C'est ce qui permet de distinguer « ne pas poser un NOUVEL ordre » (rien à annuler → blocage
    # dur) de « ne pas annuler l'ordre déjà posé » (blocage souple). Source : les poses réellement
    # journalisées par l'EA, persistées dans placed_notified.json + le cycle de vie.
    for s in poi_setups:
        s.meta["order_placed"] = bool(s.zone_id in _placed_notified
                                      or (state.get(s.zone_id) or {}).get("placed_notified"))
    # DIAGNOSTIC (30/07) : avant d'écrire, dire pourquoi une zone qui porte un ordre quitte le flux.
    _explain_feed_drops(symbol, statut_zone, poi_setups, armable, dead, shadow_off,
                        posables, feed_setups, state)
    feeds_mod.write_feeds(settings.crypto_bridge_dir, symbol, bias, feed_setups, expiry_ts,
                          block_reason=block_reason)
    # REGISTRE DES SIGNAUX : le clavier Telegram ne porte qu'un token ; le plan exact vit ici.
    # `auto` = ce setup part AUSSI dans le feed POI → l'EA a un ordre sur cette zone.
    feed_ids = {x.zone_id for x in feed_setups}
    _index_setups(poi_setups, feed_ids, now_ts)
    # Écrit AVANT la notification : si l'utilisateur clique dans la seconde qui suit, le bot doit
    # déjà trouver le plan (sinon « signal inconnu » sur un message qui vient d'arriver).
    signals_index_mod.write_index(settings.crypto_bridge_dir, _signals_index)

    # TRANSPARENCE : si un setup armé est RETENU par le kill-switch news, on AVERTIT dans Telegram (1× par fenêtre)
    # au lieu de laisser l'utilisateur face à un silence. Reprise notifiée quand la fenêtre passe.
    # On teste poi_setups (UNION) et non les setups momentanés : un ordre STABLE (gardé via le cache) qui se fait
    # bloquer par une news doit AUSSI déclencher l'avertissement — sinon le kill-switch cacherait l'info.
    news_blocking = block_reason.startswith("BLOCK_NEWS")
    if news_blocking and feed_setups and symbol not in _news_held:
        _news_held.add(symbol)
        await notify_mod.send(
            notify_mod.format_news_hold(symbol, feed_setups[0].direction, news_ctx.get("label", "")))
    elif not news_blocking and symbol in _news_held:
        _news_held.discard(symbol)
        await notify_mod.send(notify_mod.format_news_resume(symbol))

    for z in zones:
        await storage.upsert_poi({
            "zone_id": f"{z.symbol}:{z.tf}:{z.kind}:{z.side}:{round(z.proximal, ins.digits)}:{round(z.distal, ins.digits)}",
            "symbol": z.symbol, "instrument_class": ins.klass, "tf": z.tf, "kind": z.kind, "side": z.side,
            "proximal": z.proximal, "distal": z.distal, "impulse_hi": z.impulse_hi, "impulse_lo": z.impulse_lo,
            "has_fvg": z.has_fvg, "broke_opposite": z.broke_opposite, "swept": z.swept, "pd_side": z.pd_side,
            "fib_pos": z.fib_pos, "bias_d1": bias.d1, "bias_h4": bias.h4, "mitigations": z.mitigations,
            "armed": z.armed, "confirm_mode": z.confirm_mode, "confirm_score": z.confirm_score,
            "vp_poc": z.vp_poc, "vp_val": z.vp_val, "vp_vah": z.vp_vah, "absorption": z.absorption,
            "status": z.status, "created_ts": z.created_ts, "expiry_ts": expiry_ts,
        })

    for s in setups:
        # CYCLE DE VIE : un setup = UNE opportunité. NOUVEAU → on l'envoie 1× ; sinon silencieux, sauf MISE À JOUR.
        # Un plan dont le stop est DÉJÀ franchi n'est pas une opportunité : ne pas l'annoncer
        # (sinon : annonce → clôture « invalidé » → ré-annonce, la boucle du 20/07 20h).
        if lifecycle_mod.plan_already_dead(s, cur_px):
            continue
        if lifecycle_mod.is_new(state, s, now_ts):
            inserted = await storage.insert_setup({
                "setup_id": s.zone_id, "signal_dt": None, "symbol": s.symbol, "instrument_class": s.instrument_class,
                "zone_id": s.zone_id, "tf": s.tf, "kind": s.kind, "side": s.side, "dir": s.direction,
                "bias_d1": s.bias_d1, "bias_h4": s.bias_h4, "pd_side": s.pd_side, "fib_pos": s.fib_pos,
                "swept": s.swept, "entry": s.entry, "sl": s.sl, "tp": s.tp, "rr": s.rr, "atr": s.atr,
                "risk_pct": s.risk_pct, "confirm_mode": s.confirm_mode, "confirm_score": s.confirm_score,
                "guard_reason": s.guard_reason, "fingerprint": s.fingerprint, "tag": s.tag,
                "shadow": json.dumps(s.meta, ensure_ascii=False),
            })
            # SEUIL IA (contrat L4) : décidé DÈS LA DÉTECTION, pour que le message d'étude puisse le
            # dire en une ligne (« IA non sollicitée : … ») au lieu de laisser un silence.
            s.meta["ai_asked"] = bool(ai_mod.should_ask(
                (s.meta or {}).get("score100"), (s.meta or {}).get("stars"),
                min_score=settings.strategy_ai_min_score, min_stars=settings.strategy_ai_min_stars))
            s.meta["ai_skip_reason"] = ai_mod.skip_reason(
                (s.meta or {}).get("score100"), (s.meta or {}).get("stars"),
                min_score=settings.strategy_ai_min_score, min_stars=settings.strategy_ai_min_stars)
            # RENDEZ-VOUS : le setup est acté et MESURÉ tout de suite (base + cycle de vie), mais il
            # n'est pas envoyé ici. Il entre en file d'attente et partira à la prochaine fenêtre,
            # s'il est encore vivant, assez bon et parmi les meilleurs (cf. _flush_signal_window).
            lifecycle_mod.note_new(state, s, now_ts, cur_px)
            st_new = state.get(s.zone_id)
            if st_new is not None:
                st_new["sent"] = False              # rien n'a encore été dit à l'utilisateur
            _pending_signals[s.zone_id] = {
                "symbol": s.symbol, "score": int((s.meta or {}).get("score100") or 0),
                "stars": int((s.meta or {}).get("stars") or 0), "row_id": inserted, "ts": now_ts,
            }
            log.info("signal EN ATTENTE de fenêtre %s %s entry=%s score=%s stars=%s",
                     s.symbol, s.direction, s.entry, (s.meta or {}).get("score100"),
                     (s.meta or {}).get("stars"))
        else:
            lifecycle_mod.touch(state, s, now_ts)                    # toujours actif → on rafraîchit, silencieux
            # MISE À JOUR : TP1 franchi. On ne la notifie QUE si le signal a réellement été envoyé —
            # commenter le TP1 d'un plan que l'utilisateur n'a jamais vu serait du bruit pur.
            if lifecycle_mod.check_tp1(state, s, cur_px) and (state.get(s.zone_id) or {}).get("sent"):
                await notify_mod.send(notify_mod.format_update(
                    s.symbol, "🎯 Objectif 1 (TP1) franchi — info seulement : le TP de l'ordre reste FIX 1R (partiel/BE/trailing mesurés perdants, on ne touche pas)."))
                log.info("signal MAJ TP1 %s", s.symbol)

    # MOTEUR RANGE en SHADOW SILENCIEUX (mesure trend vs range) : en RANGE, on persiste les contrefactuels de
    # mean-reversion (tag=RANGE_SHADOW) → résolus par le cron existant. JAMAIS de feed POI, JAMAIS de notif Telegram.
    if settings.strategy_regime_shadow:
        try:
            for rs in range_engine_mod.range_setups(ins, d1, h4):
                await storage.insert_setup({
                    "setup_id": rs.zone_id, "signal_dt": None, "symbol": rs.symbol,
                    "instrument_class": rs.instrument_class, "zone_id": rs.zone_id, "tf": rs.tf,
                    "kind": rs.kind, "side": rs.side, "dir": rs.direction, "bias_d1": rs.bias_d1,
                    "bias_h4": rs.bias_h4, "pd_side": rs.pd_side, "fib_pos": rs.fib_pos, "swept": rs.swept,
                    "entry": rs.entry, "sl": rs.sl, "tp": rs.tp, "rr": rs.rr, "atr": rs.atr,
                    "risk_pct": rs.risk_pct, "confirm_mode": rs.confirm_mode, "confirm_score": rs.confirm_score,
                    "guard_reason": rs.guard_reason, "fingerprint": rs.fingerprint, "tag": rs.tag,
                    "shadow": json.dumps(rs.meta, ensure_ascii=False),
                })
        except Exception as e:  # noqa: BLE001 — la mesure shadow ne doit JAMAIS tuer la boucle ni notifier
            log.warning("range shadow %s: %s", symbol, type(e).__name__)

    # MOTEUR RANGE **FIDÈLE AUX COURS** en shadow (21/07) — tag=RANGE_COURS_SHADOW.
    # L'ancien moteur ci-dessus place deux ordres aux bords en permanence, quel que soit l'endroit
    # où se trouve le prix : ce n'est PAS la méthode. Les cours décrivent une séquence — borner le
    # range, RENONCER au biais, attendre le prix À UNE BORNE, DESCENDRE d'unité de temps, constater
    # le sweep PUIS la cassure de structure, viser l'EQUILIBRIUM. Ce moteur-là l'exécute, en
    # observation, avec DEUX bras comparables (séquence complète / « sans biais ») parce que le
    # corpus se contredit sur les bornes (SMC:331 contre DTP:513) et qu'aucune autorité ne tranche.
    # L'ancien est CONSERVÉ : il sert de référence pour mesurer si la fidélité apporte quelque chose.
    if settings.strategy_regime_shadow:
        try:
            _ltf = ltf or trigger_bars.get("M15") or h4
            for rc in range_cours_mod.setups_range_cours(ins, d1, d1, _ltf, ltf_tf="M15"):
                if range_armed_symbol and (rc.meta or {}).get("bras") == range_cours_mod.BRAS_BORNES:
                    continue                                   # A_bornes déjà ARMÉ ce tour : pas de doublon shadow
                await storage.insert_setup({
                    "setup_id": rc.zone_id, "signal_dt": None, "symbol": rc.symbol,
                    "instrument_class": rc.instrument_class, "zone_id": rc.zone_id, "tf": rc.tf,
                    "kind": rc.kind, "side": rc.side, "dir": rc.direction, "bias_d1": rc.bias_d1,
                    "bias_h4": rc.bias_h4, "pd_side": rc.pd_side, "fib_pos": rc.fib_pos,
                    "swept": rc.swept, "entry": rc.entry, "sl": rc.sl, "tp": rc.tp, "rr": rc.rr,
                    "atr": rc.atr, "risk_pct": rc.risk_pct, "confirm_mode": rc.confirm_mode,
                    "confirm_score": rc.confirm_score, "guard_reason": rc.guard_reason,
                    "fingerprint": rc.fingerprint, "tag": rc.tag,
                    "shadow": json.dumps(rc.meta, ensure_ascii=False),
                })
        except Exception as e:  # noqa: BLE001 — observation : jamais fatale, jamais notifiée
            log.warning("range cours shadow %s: %s", symbol, type(e).__name__)

    # ZONES D1 en SHADOW SILENCIEUX (option approuvée 20/07 — top-down étendu vers le HAUT,
    # fidèle aux cours + règle d'or) : cartographie sur bougies D1 (tag=D1_ZONE_SHADOW),
    # JAMAIS armé/notifié/exécuté — résolue par les résolveurs existants, verdict au gate n>=30.
    if settings.strategy_d1_shadow:
        try:
            # `bias_bars=h4` — CORRECTION DU 21/07. Sans lui, le paramètre `h4` de map_symbol
            # recevait `d1`, donc `compute_bias(symbol, d1, d1)` : le VETO D1→H4 n'était JAMAIS
            # évalué pour ce moteur. Mesuré instrument par instrument : XAUUSD 36, XAGUSD 40 et
            # GBPUSD 48 zones cartographiées en shadow alors que la PRODUCTION les veto pour
            # « H4 contredit D1 » — 124 zones fantômes, en contradiction directe avec la charte
            # (« biais structurel D1→H4 = VETO, jamais contre H4 ») et avec SMC:419 (« les
            # timeframes supérieurs ont toujours raison »). Elles ne produisaient aucun setup
            # aujourd'hui : c'était une bombe à retardement, pas un incendie — le jour où l'une
            # s'arme, elle fausse le verdict du gate D1.
            _, _, d1_setups = map_symbol(ins, d1, d1, tf="D1", multi_ob=1, bias_bars=h4)
            for ds in d1_setups:
                ds.meta = dict(ds.meta or {})
                ds.meta.update({"engine": "d1",
                                "note": "shadow pur — zones D1, VETO D1→H4 appliqué (charte)"})
                await storage.insert_setup({
                    "setup_id": ds.zone_id, "signal_dt": None, "symbol": ds.symbol,
                    "instrument_class": ds.instrument_class, "zone_id": ds.zone_id, "tf": ds.tf,
                    "kind": ds.kind, "side": ds.side, "dir": ds.direction, "bias_d1": ds.bias_d1,
                    "bias_h4": ds.bias_h4, "pd_side": ds.pd_side, "fib_pos": ds.fib_pos, "swept": ds.swept,
                    "entry": ds.entry, "sl": ds.sl, "tp": ds.tp, "rr": ds.rr, "atr": ds.atr,
                    "risk_pct": ds.risk_pct, "confirm_mode": ds.confirm_mode, "confirm_score": ds.confirm_score,
                    "guard_reason": ds.guard_reason, "fingerprint": ds.fingerprint, "tag": "D1_ZONE_SHADOW",
                    "shadow": json.dumps(ds.meta, ensure_ascii=False),
                })
        except Exception as e:  # noqa: BLE001
            log.warning("d1 shadow %s: %s", symbol, type(e).__name__)

    # MOTEUR V1 en SHADOW PURE : on continue de mesurer les DEUX briques réellement porteuses de
    # l'ancienne v1 (CHoCH H4 + filtre sweep de liquidité), tag=V1_CHOCH_SHADOW. JAMAIS armé, JAMAIS
    # notifié, JAMAIS dans le feed POI — verdict par le gate à n>=30 comme toute autre brique.
    if settings.strategy_v1_shadow:
        try:
            for vs in v1_engine_mod.v1_setups(ins, d1, h4, equal_tol_atr=settings.strategy_equal_tol_atr):
                await storage.insert_setup({
                    "setup_id": vs.zone_id, "signal_dt": None, "symbol": vs.symbol,
                    "instrument_class": vs.instrument_class, "zone_id": vs.zone_id, "tf": vs.tf,
                    "kind": vs.kind, "side": vs.side, "dir": vs.direction, "bias_d1": vs.bias_d1,
                    "bias_h4": vs.bias_h4, "pd_side": vs.pd_side, "fib_pos": vs.fib_pos, "swept": vs.swept,
                    "entry": vs.entry, "sl": vs.sl, "tp": vs.tp, "rr": vs.rr, "atr": vs.atr,
                    "risk_pct": vs.risk_pct, "confirm_mode": vs.confirm_mode,
                    "confirm_score": vs.confirm_score, "guard_reason": vs.guard_reason,
                    "fingerprint": vs.fingerprint, "tag": vs.tag,
                    "shadow": json.dumps(vs.meta, ensure_ascii=False),
                })
        except Exception as e:  # noqa: BLE001 — la mesure shadow ne doit JAMAIS tuer la boucle ni notifier
            log.warning("v1 shadow %s: %s", symbol, type(e).__name__)

    # MOTEUR « 4h SEUL » en SHADOW SILENCIEUX (tag=H4_ONLY_SHADOW). Ce que l'on mesure exactement :
    # les symboles rendus MUETS par le seul fait que le JOUR est en range (5 sur 16 le jour de la
    # mesure) — un choix de mise en œuvre, PAS une règle des cours. On recartographie donc les mêmes
    # zones avec la direction du 4h, via map_symbol (aucune logique dupliquée), et on les persiste.
    # La règle des cours reste entière : quand le 4h CONTREDIT le Jour, h4_only_shadow_bias renvoie
    # None et rien n'est produit. JAMAIS armé, JAMAIS notifié, JAMAIS dans le feed POI.
    if settings.strategy_h4_only_shadow:
        try:
            shadow_bias = bias_mod.h4_only_shadow_bias(bias)
            if shadow_bias is not None:
                _, _, h4_only = map_symbol(
                    ins, d1, h4, ltf_bars=ltf, of_state=of_state, tf="H4",
                    bias_override=shadow_bias,
                    pilot_fvg_needs_sweep=settings.strategy_fvg_needs_sweep, synergy=synergy,
                    abnormal_atr_k=settings.strategy_abnormal_atr_k,
                    veto_abnormal=settings.strategy_veto_abnormal,
                    multi_ob=settings.strategy_multi_ob,
                    choch_perime=settings.strategy_choch_perime,
                    pd_dealing_range=settings.strategy_pd_dealing_range,
                    equal_tol_atr=settings.strategy_equal_tol_atr,
                    synergy_veto=settings.strategy_synergy_veto_enabled,
                    of_veto_enabled=settings.strategy_of_veto_enabled,
                    of_arm_min=settings.strategy_of_arm_min,
                    bos_lookback_pivots=settings.strategy_bos_lookback_pivots,
                    sl_buffer_atr=settings.strategy_sl_buffer_atr)
                for hs in h4_only:
                    # IDENTITÉ PROPRE : la cartographie est la même qu'en H4 normal, donc le
                    # zone_id le serait aussi. Or omni_setups dédoublonne par (fingerprint, jour) :
                    # si le Jour sortait du range dans la même journée, la ligne SHADOW aurait
                    # empêché l'enregistrement du VRAI setup. On suffixe donc la mesure — panier
                    # distinct, aucune chance de masquer une ligne exécutée.
                    hs.zone_id = f"{hs.zone_id}:H4ONLY"
                    hs.fingerprint = hs.zone_id
                    hs.meta = dict(hs.meta or {})
                    # De quoi COMPRENDRE la ligne des mois plus tard, sans relire le code :
                    # quel biais a servi, quel était le vrai biais du Jour, et que c'est de la mesure.
                    hs.meta.update({
                        "engine": "h4_only",
                        "shadow_only": True,
                        "bias_h4_used": shadow_bias.h4,
                        "bias_d1_real": bias.d1,
                        "note": ("mesure « 4h seul » : le Jour était en range (donc muet dans le "
                                 "moteur normal), direction prise sur le 4h — aucune influence "
                                 "sur l'exécution"),
                    })
                    await storage.insert_setup({
                        "setup_id": hs.zone_id, "signal_dt": None, "symbol": hs.symbol,
                        "instrument_class": hs.instrument_class, "zone_id": hs.zone_id, "tf": hs.tf,
                        "kind": hs.kind, "side": hs.side, "dir": hs.direction, "bias_d1": hs.bias_d1,
                        "bias_h4": hs.bias_h4, "pd_side": hs.pd_side, "fib_pos": hs.fib_pos,
                        "swept": hs.swept, "entry": hs.entry, "sl": hs.sl, "tp": hs.tp, "rr": hs.rr,
                        "atr": hs.atr, "risk_pct": hs.risk_pct, "confirm_mode": hs.confirm_mode,
                        "confirm_score": hs.confirm_score, "guard_reason": hs.guard_reason,
                        "fingerprint": hs.fingerprint, "tag": bias_mod.H4_ONLY_TAG,
                        "shadow": json.dumps(hs.meta, ensure_ascii=False),
                    })
        except Exception as e:  # noqa: BLE001 — la mesure shadow ne doit JAMAIS tuer la boucle ni notifier
            log.warning("h4-only shadow %s: %s", symbol, type(e).__name__)


def close_needs_own_message(closure: dict, placed: set) -> bool:
    """Cette fin de vie mérite-t-elle son PROPRE message, ou part-elle dans le résumé de fenêtre ?

    Règle (décision utilisateur 20/07) : le résumé remplace les clôtures unitaires, SAUF pour un
    signal qui a été ANNONCÉ et dont l'ordre a été réellement PRIS sur la démo — l'utilisateur suit
    ce plan-là, il doit savoir ce qui lui arrive. « Pris » = l'EA a journalisé la pose de l'ordre
    (placed_notified), le seul fait vérifiable côté cerveau."""
    return bool(closure.get("sent")) and bool(
        closure.get("placed_notified") or closure.get("zone_id") in (placed or set()))


async def _announce_signal(storage: Storage, state: dict, zone_id: str, item: dict,
                           setup: Setup, now_ts: float) -> bool:
    """Envoie UN signal d'étude : le court « 1/2 » (qui porte le clavier) PUIS le détail « 2/2 ».
    Les deux partent en UN SEUL LOT (send_many) : rien ne peut s'intercaler entre eux, et ils
    portent le même horodatage. Retourne False si le COURT n'est pas livré — sans lui il n'y a ni
    boutons ni opportunité, donc le signal RESTE en attente (jamais consommé à vide)."""
    court = notify_mod.format_signal_court(setup, when_ts=now_ts)
    detail = notify_mod.format_signal_detail(
        setup, auto_taken=bool((setup.meta or {}).get("feed_selected")),
        when_ts=now_ts, others=_bias_obs)
    results = await notify_mod.send_many([(court, notify_mod.signal_keyboard(setup)), (detail, None)])
    if not results or not results[0]:
        log.warning("signal %s zone=%s NON livre — il reste en attente du prochain rendez-vous",
                    setup.symbol, zone_id)
        return False
    if len(results) < 2 or not results[1]:
        # Le plan est déjà dans SIGNALS_INDEX.json et le court est parti : l'opportunité tient.
        log.warning("detail du signal %s zone=%s non livre (le message court est parti)",
                    setup.symbol, zone_id)
    st = state.get(zone_id)
    if st is not None:
        st["sent"] = True                    # c'est CE drapeau qui autorise plus tard une clôture propre
    row_id = item.get("row_id")
    if row_id is not None and (setup.meta or {}).get("ai_asked"):
        _t = asyncio.create_task(_ai_followup(storage, setup, row_id))   # analyse IA persistée en fond
        _ai_tasks.add(_t); _t.add_done_callback(_ai_tasks.discard)       # réf. forte → pas de GC prématuré
    log.info("signal ENVOYÉ %s %s entry=%s score=%s stars=%s", setup.symbol, setup.direction,
             setup.entry, item.get("score"), item.get("stars"))
    return True


async def _flush_signal_window(storage: Storage, state: dict, now_ts: float) -> None:
    """LE RENDEZ-VOUS. Hors fenêtre : rien ne part (les setups s'accumulent, mesurés en base).
    Dans la fenêtre, UNE fois par occurrence : on envoie les MEILLEURS (score100 décroissant, puis
    étoiles) dans la limite du plafond et au-dessus du seuil de qualité, puis UN résumé pour tout le
    reste. Un envoi raté n'est pas consommé : le signal repart au rendez-vous suivant."""
    cfg = _signal_settings()
    wid = current_window(now_ts, cfg["windows"])
    if not wid:
        return                                    # hors fenêtre : le canal d'étude reste silencieux
    if _window_state.get("wid") != wid:
        _window_state.update({"wid": wid, "sent": 0, "summary_done": False})
    if _window_state.get("summary_done"):
        return                                    # rendez-vous déjà tenu pour cette occurrence

    # 1) Ce qui est encore une opportunité réelle au moment du rendez-vous.
    ready: list[dict] = []
    for zid, item in list(_pending_signals.items()):
        if zid not in state:
            _pending_signals.pop(zid, None)       # déjà clôturé par le cycle de vie : plus rien à dire
            continue
        setup = _setup_cache.get(item.get("symbol") or "", {}).get(zid)
        if setup is None:
            continue                              # zone momentanément absente de la carte : on réessaiera
        if lifecycle_mod.plan_already_dead(setup, _price_cache.get(setup.symbol)):
            continue                              # stop déjà franchi : le cycle de vie va le clôturer
        ready.append({"zid": zid, "setup": setup, "item": item,
                      "score": int(item.get("score") or 0), "stars": int(item.get("stars") or 0),
                      "ts": float(item.get("ts") or now_ts)})
    # LES MEILLEURS D'ABORD : score /100 décroissant, puis étoiles, puis le plus ancien détecté.
    ready.sort(key=lambda r: (-r["score"], -r["stars"], r["ts"]))

    quiet = bool(cfg["quiet"])
    slots = max(0, int(cfg["max_per_window"]) - int(_window_state.get("sent") or 0))
    retenus = [] if quiet else [r for r in ready if r["score"] >= int(cfg["min_score"])][:slots]

    envoyes: set[str] = set()
    rates: set[str] = set()
    for r in retenus:
        if await _announce_signal(storage, state, r["zid"], r["item"], r["setup"], now_ts):
            envoyes.add(r["zid"])
            _window_state["sent"] = int(_window_state.get("sent") or 0) + 1
        else:
            rates.add(r["zid"])

    # 2) Tout le reste : cartographié et mesuré, mais pas envoyé un par un → COMPTÉ, puis relâché.
    for r in ready:
        zid = r["zid"]
        if zid in rates:
            continue                              # échec réseau : on ne le compte pas, on le regarde revenir
        _pending_signals.pop(zid, None)
        if zid not in envoyes:
            _window_counts["minor"] = _window_counts.get("minor", 0) + 1

    _window_state["summary_done"] = True
    if quiet:
        # MODE SILENCIEUX : aucun signal d'étude, aucun résumé — la mesure, elle, n'a pas bougé.
        log.info("fenêtre %s : mode SILENCIEUX — %d setups mesurés sans envoi", wid, len(ready))
        return
    resume = notify_mod.format_window_summary(_window_counts, others=_bias_obs, when_ts=now_ts)
    if not resume:
        return                                    # rien à signaler : on n'envoie pas un message vide
    if await notify_mod.send(resume):
        for k in _window_counts:
            _window_counts[k] = 0                 # remis à zéro SEULEMENT une fois le résumé livré
        log.info("résumé de fenêtre %s envoyé", wid)
    else:
        log.warning("résumé de fenêtre %s non livré — les comptes restent dus au prochain point", wid)


async def _run_gate(storage, bridge_dir: str, min_n: int, on_demand: bool = False) -> None:
    """UN passage complet du JUGE DE MESURE. Hors chemin live, jamais fatal.

    Trois choses qui n'avaient jamais tourné repartent ici ensemble :
      1. le VERDICT par brique/horizon → écrit dans GATE_VERDICTS.json (donc RELU à l'armement),
         avec annonce Telegram à chaque CHANGEMENT d'état seulement (pas de rappel quotidien) ;
      2. l'AUDIT DES STOPS (bruit vs vraie invalidation) publié pour la vue « modules en mesure » ;
      3. le BILAN TREND vs RANGE, qui ne parle que s'il a des setups résolus à montrer.
    Chaque étape a son propre try : une source cassée n'empêche pas les deux autres de rendre compte.
    """
    log.info("JUGE DE MESURE : passage %s (min_n=%d)", "À LA DEMANDE" if on_demand else "quotidien", min_n)
    if not getattr(storage, "pool", None) or not getattr(storage, "schema_ok", True):
        # MESURE IMPOSSIBLE (Postgres absent/dégradé) ≠ mesure vide. On ne réécrit RIEN : réécrire
        # un fichier vide remettrait silencieusement en service une brique jugée perdante, sur la
        # foi d'une panne. Les verdicts déjà persistés restent en vigueur jusqu'à une vraie mesure.
        log.warning("juge : Postgres indisponible/dégradé — verdicts précédents CONSERVÉS, rien réécrit")
        return
    try:
        # Verdict PAR BRIQUE ET PAR HORIZON : une brique peut être porteuse en swing et destructrice
        # en intraday (le coût de spread y pèse bien plus lourd pour un même R). Juger « toutes UT
        # confondues » mélangerait deux populations et laisserait vivre un flux perdant caché.
        by_brick = await storage.resolved_outcomes_by_brick(settings.strategy_gate_days)
        verdicts = gate_mod.gate_map_by_horizon(by_brick, min_n=min_n)
        for k, v in sorted(verdicts.items()):
            log.info("GATE %s n=%d pf=%s exp=%s enabled=%s - %s",
                     k, v.n, v.pf, v.expectancy_r, v.enabled, v.reason)
        previous = gate_state_mod.load_verdicts(bridge_dir)          # état AVANT, pour le diff
        gate_state_mod.write_verdicts(bridge_dir, verdicts, min_n=min_n)
        _gate_cache["ts"] = 0.0                                       # relecture immédiate à l'armement
        changes = gate_state_mod.state_changes(previous, gate_state_mod.load_verdicts(bridge_dir))
        if changes:
            await notify_mod.send(gate_state_mod.format_changes(changes))
        log.info("verdicts persistés : %d brique(s), %d changement(s) d'état",
                 len(verdicts), len(changes))
    except Exception as e:  # noqa: BLE001 — le juge ne doit jamais tuer la boucle
        log.warning("juge mesure->verdict: %s", type(e).__name__)
    try:
        # AUDIT DES STOPS (LOT 5, outil recommandé par les cours) : combien de stops touchés étaient
        # du BRUIT (le prix repartait chercher l'objectif) vs de VRAIES INVALIDATIONS. Aucun chiffre
        # fabriqué : sans mesure post-stop, la ligne compte en « inconnu ».
        rows = await storage.stop_audit_rows(settings.strategy_gate_days)
        audit = sl_audit_mod.build_payload(rows, days=settings.strategy_gate_days, now_ts=time.time())
        sl_audit_mod.write_audit(bridge_dir, audit)
        log.info("AUDIT STOPS %dj : %d stops - bruit=%d invalidation=%d inconnu=%d",
                 settings.strategy_gate_days, audit["n_stops"], audit["bruit"],
                 audit["invalidation"], audit["inconnu"])
    except Exception as e:  # noqa: BLE001 — l'audit ne doit jamais tuer la boucle
        log.warning("audit des stops: %s", type(e).__name__)
    try:
        hours = max(1, int(settings.strategy_regime_report_hours))
        bilan = await storage.regime_shadow_stats(hours)
        # On ne poste PAS un bilan vide tous les matins : sans un seul setup résolu il n'apprend
        # rien et ne ferait que du bruit. Il est journalisé, pas envoyé.
        engines = (bilan or {}).get("engines") or {}
        if bilan is not None and (bilan.get("schema_error") or any(e.get("n") for e in engines.values())):
            await notify_mod.send(regime_report_mod.format_bilan(bilan))
            log.info("bilan régime trend/range émis (%dh)", hours)
        else:
            log.info("bilan régime : aucun setup résolu sur %dh — rien à dire, rien envoyé", hours)
    except Exception as e:  # noqa: BLE001 — le bilan ne doit jamais tuer la boucle
        log.warning("bilan régime: %s", type(e).__name__)


async def main() -> None:
    if not settings.strategy_enabled:
        log.info("strategy_enabled=false — cerveau au repos.")
        return
    storage = Storage()
    await storage.connect()
    symbols = _symbols()
    # Cycle de vie PERSISTANT (survit aux redémarrages) : un setup n'est annoncé qu'UNE fois.
    bd = settings.crypto_bridge_dir
    state_path = os.path.join(bd, "signal_state.json")
    placed_path = os.path.join(bd, "placed_notified.json")
    lot_path = os.path.join(bd, "lot_warned.json")
    cache_path = os.path.join(bd, "setup_cache.json")
    cursor_path = os.path.join(bd, "ev_cursor.json")
    pending_path = os.path.join(bd, "signal_pending.json")
    loss_pause_path = os.path.join(bd, "loss_pause.json")
    morts_path = os.path.join(bd, "plans_morts.json")
    state = lifecycle_mod.load(state_path)
    notify_mod.start_worker()                            # UNE file d'envoi : ordre d'arrivée garanti
    _placed_notified.update(_load_placed(placed_path))   # PERSISTÉ → pas de « ORDRE PLACÉ » en double au redémarrage
    _lot_warned.update(_load_placed(lot_path))           # idem « ordre non dimensionné » (finding #8)
    _setup_cache.update(_load_cache(cache_path))         # anti-churn survit au redémarrage (finding #1)
    # File d'attente des signaux : un redémarrage entre la détection et le rendez-vous ne doit pas
    # faire disparaître une opportunité déjà mesurée.
    _pending_signals.update(lifecycle_mod.load(pending_path))
    # Une pause après perte doit SURVIVRE au redémarrage : c'est justement après un incident qu'on
    # relance le cerveau, et c'est le moment où le revenge-trade coûte le plus cher.
    _loss_pause.update(_load_loss_pause(loss_pause_path))
    _plans_morts.update(_load_morts(morts_path))
    _signals_index.update(signals_index_mod.load_index(bd))  # les boutons envoyés avant un redémarrage restent cliquables
    # DURÉE D'INDISPONIBILITÉ = temps écoulé depuis la dernière sauvegarde de l'état. C'est la seule
    # mesure honnête de « combien de temps le cerveau a été absent ». On la répercute sur les suivis
    # au lieu de leur offrir une fraîcheur neuve : un signal déjà périmé avant l'arrêt le reste.
    try:
        _downtime = max(0.0, time.time() - os.path.getmtime(state_path))
    except OSError:
        _downtime = None                              # 1er lancement : ancien comportement, sans surprise
    lifecycle_mod.refresh_seen(state, time.time(), downtime_s=_downtime)
    if _downtime:
        log.info("redémarrage : %.0f min d'indisponibilité répercutées sur %d suivi(s) "
                 "(la fraîcheur relative des signaux est conservée).", _downtime / 60.0, len(state))
    close_grace_s = settings.strategy_signal_close_grace_min * 60
    # curseur ZONE_EVENTS PERSISTÉ (finding #4) : on rattrape les ENTER/EXIT écrits pendant un arrêt (notifs/ledger
    # idempotents → pas de doublon). 1er lancement (fichier absent) : baseline à l'EOF (events futurs seulement).
    ev_cursor = _load_int(cursor_path, _zone_events_end(bd))   # même règle que _read_zone_events (ligne partielle exclue)
    log.info("Cerveau stratégie zone-based démarré : %s (ZONE_EVENTS baseline=%d, suivis=%d)",
             ", ".join(symbols), ev_cursor, len(state))
    last_refresh = 0.0
    last_digest_day = None
    last_gate_day = None                               # jour UTC du dernier jugement (anti-doublon)
    last_health = 0.0
    while True:
        now = time.time()
        do_refresh = (now - last_refresh) >= settings.strategy_refresh_seconds
        for sym in symbols:
            ins = get(sym)
            # crypto : ré-arme à chaque tour (order flow) ; forex/métaux : seulement au refresh
            if ins and (ins.klass == "crypto" or do_refresh):
                try:
                    await process_symbol(storage, sym, state, now)
                except Exception as e:  # noqa: BLE001 — une erreur symbole ne tue pas la boucle
                    # Le MESSAGE, pas seulement le type (30/07) : le journal ne disait que « OSError »
                    # et cachait « No space left on device » — disque à 97 %, 11 symboles tombés d'un
                    # coup le 29/07 à 19h17. Un type d'exception seul ne permet aucun diagnostic.
                    log.warning("process %s: %s: %s", sym, type(e).__name__, e)
                    # Le symbole a échoué : ne PAS laisser son feed se périmer, sinon l'EA annule les
                    # ordres en attente pour une panne technique (ZONE_CANCEL_ABSENT sans cause réelle).
                    _hold_and_log(sym, f"echec du cycle ({type(e).__name__})")
        # RENDEZ-VOUS DES SIGNAUX D'ÉTUDE : APRÈS la passe de tous les symboles, pour que « les
        # meilleurs d'abord » se juge sur la photo complète du marché, pas symbole par symbole.
        try:
            await _flush_signal_window(storage, state, now)
        except Exception as e:  # noqa: BLE001 — le rendez-vous ne doit jamais tuer la boucle
            log.warning("fenetre d'envoi des signaux: %s", type(e).__name__)
        # REGISTRE DES SIGNAUX (contrat bot) : réécrit ENTIER à chaque cycle, purgé à 48 h.
        # Écriture atomique → le bot ne lit jamais un fichier à moitié écrit.
        try:
            kept = signals_index_mod.purge(dict(_signals_index), now)
            _signals_index.clear()
            _signals_index.update(kept)
        except Exception as e:  # noqa: BLE001 — le registre ne doit jamais tuer la boucle
            log.warning("purge registre signaux: %s", type(e).__name__)
        signals_index_mod.write_index(bd, _signals_index)
        # ÉTAT DES SOURCES (contrat K1) : réécrit ENTIER à chaque cycle, écriture atomique. Le bot le
        # lit en lecture seule pour dire à l'utilisateur ce qui manque AVANT qu'il ne se demande
        # pourquoi un signal arrive sans contexte TC/macro.
        try:
            sources_index_mod.write_status(bd, sources_index_mod.build_payload(
                _sources_obs, dxy_detail=dxy_synth_mod.last_build_detail(), now_ts=now))
        except Exception as e:  # noqa: BLE001 — la transparence ne doit jamais tuer la boucle
            log.warning("etat des sources: %s", type(e).__name__)
        # DÉCISIONS HUMAINES (Telegram) : ingérées en incrémental, jamais fatales (module fail-safe).
        try:
            await human_mod.ingest(storage, bd)
        except Exception as e:  # noqa: BLE001
            log.warning("ingestion decisions humaines: %s", type(e).__name__)
        # Journal zone dédié → confirme la pose (ZONE_PENDING) + notifie les TRADES EXÉCUTÉS (ENTER)
        ev_cursor = await _pump_zone_events(storage, state, ev_cursor, now)
        # CLÔTURE adaptée à la durée réelle : TP atteint (terminé) / stop cassé ou disparu (invalidé) /
        # validité écoulée (expiré). On notifie 1× avec la BONNE raison puis on oublie le setup.
        for c in lifecycle_mod.evaluate_closures(state, now, _price_cache.get, close_grace_s):
            lifecycle_recorded = True
            if storage.pool:
                try:
                    lifecycle_recorded = await storage.mark_setup_lifecycle_closed(
                        c["zone_id"], c.get("reason") or "invalidated", now)
                except Exception as e:  # noqa: BLE001
                    lifecycle_recorded = False
                    log.error("fermeture DB non enregistree %s: %s", c.get("zone_id"), type(e).__name__)
            if not lifecycle_recorded:
                # Ne jamais perdre silencieusement le cutoff scientifique : on remet le signal dans
                # l'état persistant et la boucle retentera avant toute notification de fermeture.
                state[c["zone_id"]] = {
                    k: v for k, v in c.items() if k not in ("zone_id", "reason")
                }
                continue
            # EXCEPTION au résumé (lue AVANT les discard ci-dessous, qui effacent la preuve).
            suivi = close_needs_own_message(c, _placed_notified)
            _setup_cache.get(c["symbol"], {}).pop(c["zone_id"], None)   # anti-churn : le POI ne le reverra plus → l'EA annule
            _placed_notified.discard(c["zone_id"])                      # un même zone_id réapparu pourra re-notifier « ORDRE PLACÉ »
            _lot_warned.discard(c["zone_id"])                          # idem pour l'alerte « ordre non dimensionné »
            _pending_signals.pop(c["zone_id"], None)                   # zone finie → plus d'envoi dû
            try:
                if suivi:
                    await notify_mod.send(notify_mod.format_close(c["symbol"], c))
                else:
                    # Tout le reste part dans le RÉSUMÉ de la prochaine fenêtre : c'est ce flot de
                    # clôtures unitaires, mêlé aux nouveaux signaux, qui rendait le canal illisible.
                    raison = str(c.get("reason") or "invalidated")
                    cle = raison if raison in _window_counts else "invalidated"
                    _window_counts[cle] = _window_counts.get(cle, 0) + 1
                log.info("signal CLÔTURÉ %s raison=%s (message propre=%s)",
                         c["symbol"], c.get("reason"), suivi)
            except Exception as e:  # noqa: BLE001
                log.warning("notify close %s: %s", c.get("symbol"), type(e).__name__)
        lifecycle_mod.save(state_path, state)          # persiste l'état (survit aux redémarrages)
        _save_placed(placed_path, _placed_notified)    # persiste les zone_ids déjà notifiés « ORDRE PLACÉ »
        _save_placed(lot_path, _lot_warned)            # #8 : dédup « ordre non dimensionné » persistée
        _save_cache(cache_path, _setup_cache)          # #1 : anti-churn survit au redémarrage
        _save_int(cursor_path, ev_cursor)              # #4 : curseur ZONE_EVENTS persisté
        lifecycle_mod.save(pending_path, _pending_signals)   # signaux qui attendent leur rendez-vous
        _save_loss_pause(loss_pause_path, _loss_pause)
        # purge des plans morts au-dela de la duree de vie d'une zone (borne la taille du fichier)
        _limite = now - max(1, settings.strategy_zone_expiry_hours) * 3600
        for _z in [z for z, ts in _plans_morts.items() if ts < _limite]:
            _plans_morts.pop(_z, None)
        _save_morts(morts_path, _plans_morts)       # pause par instrument : survit au redémarrage
        if do_refresh:
            last_refresh = now
            try:
                dxy_synth_mod.build(settings.crypto_bridge_dir)   # DXY LIVE : reconstruit BARS_DXY_H4.csv depuis les majors
            except Exception as e:  # noqa: BLE001 — DXY optionnel, ne doit jamais tuer la boucle
                log.warning("dxy_synth: %s", type(e).__name__)
            try:
                # FERME LA BOUCLE DE MESURE : résout les setups en attente sur les bougies H4 exportées
                # (status/result_r/mfe/mae) → c'est CE qui alimente enfin gate.gate_map() plus bas.
                await setups_resolve_mod.run(storage)
            except Exception as e:  # noqa: BLE001 — la mesure ne doit jamais tuer la boucle live
                log.warning("setups_resolve: %s", type(e).__name__)
            try:
                # AUDIT DES STOPS (21/07) — passe SÉPARÉE, obligatoirement après la résolution.
                # Le résolveur ne peut pas mesurer l'après-stop : quand il détecte le stop, aucune
                # bougie ne le suit encore, et la ligne devient finale (donc verrouillée). Résultat
                # constaté : post_sl_mfe_r NULL sur 383 lignes sur 383. Cette passe rouvre la seule
                # colonne concernée, plus tard, quand les bougies existent. C'est la boucle des
                # cours : « ont-ils touché le SL ? sont-ils bien placés ? ».
                await setups_resolve_mod.audit_stops(storage)
            except Exception as e:  # noqa: BLE001
                log.warning("audit_stops: %s", type(e).__name__)
            try:
                # CONTREFACTUEL DES ORDRES JAMAIS REMPLIS (23/07, décision user) : « et si la limite
                # annulée avait été laissée à travailler ? ». Mesure SÉPARÉE (cf_*), n'entre PAS chez
                # le juge R (result_r reste NULL). Répond à « nos limites sont-elles bien placées ou
                # trop gourmandes ? » → vue v_omni_unfilled_cf.
                await setups_resolve_mod.run_counterfactual(storage)
            except Exception as e:  # noqa: BLE001
                log.warning("setups_cf: %s", type(e).__name__)
        # DIGEST v2 quotidien (mesure honnête) émis PAR LE RUNNER : 1×/jour à l'heure UTC choisie, sans cron externe.
        if settings.strategy_digest_hour_utc >= 0:
            _u = dt.datetime.now(dt.timezone.utc)
            if _u.hour == settings.strategy_digest_hour_utc and last_digest_day != _u.date():
                last_digest_day = _u.date()
                try:
                    _st = await storage.digest_stats(settings.strategy_digest_days)
                    if _st is not None:
                        await notify_mod.send(notify_mod.format_digest(_st, settings.strategy_digest_days))
                        log.info("digest quotidien v2 émis (n=%s)", _st.get("n"))
                except Exception as e:  # noqa: BLE001 — le digest ne doit jamais tuer la boucle
                    log.warning("digest quotidien: %s", type(e).__name__)
        # ═══ JUGE DE MESURE (T1) : SA PROPRE HEURE, plus celle du digest ═══════════════════════
        # Constat corrigé : le juge, l'audit des stops ET le bilan des régimes étaient conditionnés
        # à strategy_digest_hour_utc (-1, jamais défini sur le VPS) — ils n'ont donc JAMAIS tourné.
        # Ils repartent ici ensemble, sur strategy_gate_hour_utc (défaut 6 = actif), plus un
        # déclenchement À LA DEMANDE quand le bot pose GATE_NOW.flag (contrat G2).
        _gs = _gate_settings()
        _now_utc = dt.datetime.now(dt.timezone.utc)
        _on_demand = gate_state_mod.consume_flag(bd)        # drapeau lu ET supprimé : joue 1× seulement
        _due = (_gs["hour"] >= 0 and _now_utc.hour == _gs["hour"] and last_gate_day != _now_utc.date())
        if _due or _on_demand:
            if _due:
                last_gate_day = _now_utc.date()
            await _run_gate(storage, bd, _gs["min_n"], on_demand=_on_demand)
        if now - last_health >= 30:
            feeds_mod._atomic_write(
                os.path.join(bd, "STRATEGY_HEALTH.txt"),
                f"ts={int(now)}|symbols={len(symbols)}|tracked={len(state)}|cursor={ev_cursor}"
                f"|zone_live={1 if _zone_live_enabled(bd) else 0}"
                f"|proof_required={1 if settings.strategy_gate_require_proof_for_live else 0}"
                f"|h4_arm={1 if settings.strategy_h4_only_arm else 0}"
                f"|range_arm={1 if settings.strategy_range_cours_arm else 0}"
                f"|scenario_b_arm={1 if settings.strategy_scenario_b_enforce else 0}\n",
            )
            last_health = now
        await asyncio.sleep(settings.strategy_loop_seconds)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    asyncio.run(main())
