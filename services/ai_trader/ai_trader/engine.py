"""Boucle PRÉQUENTIELLE : pour chaque bougie close, dans l'ordre du temps, tous instruments mêlés :

1. le juge fait avancer la position paper ouverte sur l'instrument ;
2. les décisions passées dont le résultat devient connu servent à APPRENDRE (et à noter chaque style) ;
3. l'IA voit la bougie, prédit l'espérance nette de chaque (style, sens), enregistre sa prédiction,
   et ouvre éventuellement une position paper (si les garde-fous le permettent).

L'IA apprend de TOUTES les bougies (pas seulement des trades pris) : l'apprentissage n'attend pas
qu'elle ose trader, et aucune sélection ne biaise ce qu'elle voit. Idempotent : une bougie déjà traitée
ne l'est jamais deux fois (last_ts par instrument), donc un run manqué est simplement rattrapé.
"""
from __future__ import annotations

from datetime import datetime, timezone

from .config import (BY_NAME, COST_BPS, EDGE_MIN_R, L2, LR, QUALIFY_N, RISK_PCT, SCORE_ALPHA, STYLES, TF_MS,
                     WARMUP, Style)
from .data import Bar
from .features import N_FEATURES, Series
from .learners import OnlineLogit, Skill, Track, expected_r, label
from .paper import Account, Position, barrier_exit, r_multiple

SIDES = ((0, 1, "L"), (1, -1, "S"))
STATE_VERSION = 1


def iso(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d %H:%M")


def new_state(now_ms: int) -> dict:
    return {
        "version": STATE_VERSION,
        "created_ms": now_ms,
        "live_since_ms": now_ms,
        "last_ts": {},
        "models": {s.name: {k: OnlineLogit(N_FEATURES, LR, L2).to_dict() for _, _, k in SIDES} for s in STYLES},
        "shadow": {s.name: {"all": Track().to_dict(), "live": Track().to_dict()} for s in STYLES},
        "skill": {s.name: {k: Skill().to_dict() for _, _, k in SIDES} for s in STYLES},
        "paper": {"backfill": Track().to_dict(), "live": Track().to_dict()},
        "pending": {},
        "positions": [],
        "account": Account().to_dict(),
        "blocks": {},
        "runs": [],
    }


def cost_r(style: Style, entry: float, atr: float, cost_bps: float) -> float:
    return cost_bps / 1e4 * entry / (style.k_sl * atr)


def style_open(track: Track) -> bool:
    """Exploration libre tant qu'un style n'a pas QUALIFY_N trades shadow ; ensuite il ne reste jouable
    que si son score RÉCENT est positif (il peut revenir dès que le présent lui redonne raison)."""
    return track.n < QUALIFY_N or track.ew > 0


def _levels(style: Style, side: int, entry: float, atr: float) -> tuple[float, float]:
    dist = style.k_sl * atr
    return entry - side * dist, entry + side * style.rr * dist


def run(state: dict, bars_by_sym: dict[str, list[Bar]], now_ms: int, guards: bool = True) -> list[dict]:
    """Traite toutes les bougies closes nouvelles. Modifie `state` en place ; renvoie les trades clôturés."""
    models = {s: {k: OnlineLogit.from_dict(d) for k, d in m.items()} for s, m in state["models"].items()}
    shadow = {s: {k: Track.from_dict(d) for k, d in t.items()} for s, t in state["shadow"].items()}
    skill = {s: {k: Skill.from_dict(d) for k, d in t.items()} for s, t in state["skill"].items()}
    paper = {k: Track.from_dict(d) for k, d in state["paper"].items()}
    acct = Account(**state["account"])
    positions = {p["sym"]: Position(**p) for p in state["positions"]}
    pending: dict[str, list[dict]] = state["pending"]
    blocks: dict[str, int] = state["blocks"]

    series = {sym: Series(sym, bars) for sym, bars in bars_by_sym.items() if bars and sym in BY_NAME}
    events: list[tuple[int, str, int]] = []
    for sym, se in series.items():
        last = state["last_ts"].get(sym)
        for i, b in enumerate(se.bars):
            if (b.ts > last) if last is not None else (i >= WARMUP):
                events.append((b.ts, sym, i))
    events.sort()

    closed: list[dict] = []
    for ts, sym, i in events:
        se = series[sym]
        bar = se.bars[i]
        decision_ms = ts + TF_MS
        acct.roll(decision_ms)
        phase = "live" if decision_ms > state["live_since_ms"] else "backfill"

        # 1) Le juge fait avancer la position paper.
        pos = positions.get(sym)
        if pos is not None:
            out = pos.step(bar)
            if out is not None:
                exit_px, reason = out
                r_gross = r_multiple(pos.side, pos.entry, pos.sl, exit_px)
                r_net = r_gross - pos.cost_r
                pnl = acct.book(r_net, pos.risk_usd)
                paper[pos.phase].add(r_net, SCORE_ALPHA)
                closed.append({
                    "phase": pos.phase, "sym": sym, "style": pos.style, "side": "LONG" if pos.side > 0 else "SHORT",
                    "opened_utc": iso(pos.opened_ts), "closed_utc": iso(decision_ms),
                    "entry": pos.entry, "sl": pos.sl, "tp": pos.tp, "exit": exit_px, "reason": reason,
                    "pred_r": round(pos.pred_r, 4), "cost_r": round(pos.cost_r, 4),
                    "r_gross": round(r_gross, 4), "r_net": round(r_net, 4),
                    "pnl_usd": round(pnl, 2), "equity": round(acct.equity, 2),
                })
                del positions[sym]

        # 2) Les résultats devenus connus → apprentissage + notation des styles.
        cost_bps = COST_BPS[BY_NAME[sym].klass]
        keep = []
        for smp in pending.get(sym, []):
            smp["age"] += 1
            j = se.index.get(smp["ts"])
            x_past = se.features(j) if j is not None else None
            for st in STYLES:
                done = smp["done"][st.name]
                for k, side, key in SIDES:
                    if done[k]:
                        continue
                    sl, tp = _levels(st, side, smp["entry"], smp["atr"])
                    out = barrier_exit(side, sl, tp, bar, smp["age"], st.horizon)
                    if out is None:
                        continue
                    done[k] = 1
                    r = r_multiple(side, smp["entry"], sl, out[0])
                    if x_past is not None:
                        models[st.name][key].update(x_past, label(r, st.rr))
                    skill[st.name][key].add(smp["pred"][st.name][k], r)
                    if smp["sh"][st.name] == side:
                        r_net = r - cost_r(st, smp["entry"], smp["atr"], cost_bps)
                        shadow[st.name]["all"].add(r_net, SCORE_ALPHA)
                        if smp["phase"] == "live":
                            shadow[st.name]["live"].add(r_net, SCORE_ALPHA)
            if not all(all(d) for d in smp["done"].values()):
                keep.append(smp)
        pending[sym] = keep

        # 3) L'IA voit la bougie et décide librement.
        x = se.features(i)
        atr = se.atr[i] if i < len(se.atr) else 0.0
        if x is not None and atr > 0:
            entry = bar.close
            pred: dict[str, list[float]] = {}
            sh: dict[str, int] = {}
            best = None
            for st in STYLES:
                c = cost_r(st, entry, atr, cost_bps)
                e = [expected_r(models[st.name][key].proba(x), st.rr) for _, _, key in SIDES]
                net_l, net_s = e[0] - c, e[1] - c
                side = 1 if (net_l >= net_s and net_l > EDGE_MIN_R) else (-1 if net_s > EDGE_MIN_R else 0)
                pred[st.name] = [round(e[0], 6), round(e[1], 6)]
                sh[st.name] = side
                if side and style_open(shadow[st.name]["all"]):
                    net = net_l if side > 0 else net_s
                    if best is None or net > best[0]:
                        best = (net, st, side, c)
            pending.setdefault(sym, []).append({
                "ts": ts, "entry": entry, "atr": atr, "age": 0, "phase": phase,
                "pred": pred, "sh": sh, "done": {st.name: [0, 0] for st in STYLES},
            })
            if best is not None and sym not in positions:
                reason = acct.blocked(len(positions), guards)
                if reason:
                    blocks[reason] = blocks.get(reason, 0) + 1
                else:
                    net, st, side, c = best
                    sl, tp = _levels(st, side, entry, atr)
                    positions[sym] = Position(
                        sym=sym, style=st.name, side=side, entry=entry, sl=sl, tp=tp,
                        risk_usd=round(acct.equity * RISK_PCT / 100.0, 2), cost_r=c, pred_r=net + c,
                        opened_ts=decision_ms, horizon=st.horizon, phase=phase,
                    )
                    acct.new_this_hour += 1
        state["last_ts"][sym] = ts

    state["models"] = {s: {k: m.to_dict() for k, m in d.items()} for s, d in models.items()}
    state["shadow"] = {s: {k: t.to_dict() for k, t in d.items()} for s, d in shadow.items()}
    state["skill"] = {s: {k: t.to_dict() for k, t in d.items()} for s, d in skill.items()}
    state["paper"] = {k: t.to_dict() for k, t in paper.items()}
    state["account"] = acct.to_dict()
    state["positions"] = [p.to_dict() for p in positions.values()]
    state["runs"] = (state["runs"] + [{
        "at": iso(now_ms), "events": len(events), "closed": len(closed), "open": len(positions),
    }])[-48:]
    return closed
