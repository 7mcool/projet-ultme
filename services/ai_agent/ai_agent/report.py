"""Rapport de l'agent — l'espérance MESURÉE sur ses vrais trades démo, sans édulcorer."""
from __future__ import annotations

import json
import math

from .memory import Memory, utc_iso

MIN_TRADES = 30


def stats(trades: list[dict]) -> dict:
    rs = [t["r_multiple"] for t in trades if t.get("status") == "closed" and t.get("r_multiple") is not None]
    n = len(rs)
    if n == 0:
        return {"n": 0}
    mean = sum(rs) / n
    sd = math.sqrt(sum((r - mean) ** 2 for r in rs) / (n - 1)) if n > 1 else float("nan")
    half = 1.96 * sd / math.sqrt(n) if n > 1 else float("nan")
    gains = sum(r for r in rs if r > 0)
    losses = -sum(r for r in rs if r <= 0)
    peak = cum = dd = 0.0
    for r in rs:
        cum += r
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    pnl = sum(t.get("pnl_usd", 0.0) for t in trades if t.get("status") == "closed")
    return {"n": n, "wins": sum(1 for r in rs if r > 0), "mean_r": mean, "ci95": (mean - half, mean + half),
            "pf": gains / losses if losses > 0 else float("inf"), "total_r": cum, "max_dd_r": dd, "pnl_usd": pnl}


def verdict(st: dict) -> str:
    n = st.get("n", 0)
    if n < MIN_TRADES:
        return f"⏳ EDGE NON PROUVÉ — {n}/{MIN_TRADES} trades clôturés minimum avant de conclure quoi que ce soit."
    lo, hi = st["ci95"]
    if lo > 0:
        return f"✅ Espérance positive mesurée : {st['mean_r']:+.3f} R/trade (IC95 > 0 sur {n} trades)."
    if hi < 0:
        return f"❌ PERDANT mesuré : {st['mean_r']:+.3f} R/trade (IC95 < 0 sur {n} trades)."
    return f"⚖️ EDGE NON PROUVÉ : {st['mean_r']:+.3f} R/trade, l'IC95 contient 0 ({n} trades)."


def build(mem: Memory) -> str:
    trades = sorted(mem.trades().values(), key=lambda t: t.get("placed_at", ""))
    st = stats(trades)
    state = mem.state()
    lines = [f"# OMNI-AGENT — rapport ({utc_iso()} UTC)", "", verdict(st), ""]
    if st.get("n"):
        lo, hi = st["ci95"]
        pf = "∞" if math.isinf(st["pf"]) else f"{st['pf']:.2f}"
        lines += [f"- Trades clôturés : {st['n']} · gagnants {st['wins']} ({st['wins'] / st['n']:.0%})",
                  f"- R moyen : {st['mean_r']:+.3f} [IC95 {lo:+.3f} ; {hi:+.3f}] · PF {pf}",
                  f"- R total : {st['total_r']:+.2f} · drawdown max {st['max_dd_r']:.2f} R · P&L {st['pnl_usd']:+.2f} $"]
    open_ = [t for t in trades if t.get("status") in ("placed", "open")]
    lines += ["", f"- Positions/ordres de l'agent en cours : {len(open_)}",
              f"- Equity de début de jour : {state.get('day_start_equity', '?')} $ ({state.get('day', '?')})", "",
              "## Derniers trades", ""]
    for t in trades[-15:]:
        lines.append(f"- {t.get('placed_at', '?')} {t.get('symbol', '?')} {t.get('side', '')} {t.get('order_type', '')}"
                     f" → {t.get('status')} {t.get('r_multiple', '')} R {t.get('pnl_usd', '')} $ — "
                     f"{str(t.get('thesis', ''))[:120]}")
    cycles = []
    try:
        for line in mem.journal_path.read_text(encoding="utf-8", errors="replace").splitlines()[-400:]:
            try:
                rec = json.loads(line)
            except ValueError:                 # ligne tronquée (processus tué en pleine écriture) : ignorée
                continue
            if rec.get("kind") == "cycle":
                cycles.append(rec)
    except OSError:
        pass
    if cycles:
        last = cycles[-1]
        lines += ["", "## Dernier cycle", "", f"{last['at']} UTC · {last.get('cycle_kind')} · fin : {last.get('stop')} · "
                  f"{last.get('seconds', '?')} s · modèle {last.get('model', '?')}", "", last.get("summary") or "(vide)"]
    return "\n".join(lines) + "\n"
