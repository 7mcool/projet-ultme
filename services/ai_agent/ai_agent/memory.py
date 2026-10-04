"""Mémoire de l'agent (fichiers sous data_dir) — ce qui lui permet d'apprendre du présent d'un cycle à l'autre.

- journal.jsonl : tout ce qu'il fait (cycles, ordres, résumés, coûts), append-only ;
- trades.json   : chaque ordre placé avec sa thèse, puis son résultat réel (rempli depuis l'historique MT5) ;
- playbook.md   : SA stratégie, qu'il réécrit lui-même (versions archivées dans playbook_history/) ;
- lessons.md    : leçons tirées de ses résultats ;
- state.json    : état technique (jour, equity de début de jour, coûts API, dernière synchro).
"""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

SEED_PLAYBOOK = """# Mon playbook (je le réécris moi-même selon mes résultats)

Point de départ — la méthode des cours de l'utilisateur, que je suis libre de garder, modifier ou abandonner :
1. Biais structurel D1→H4 (HH/HL), ne pas trader contre H4.
2. Repérer à l'avance les zones (Order Blocks, FVG) dans le sens du biais, fraîches, du bon côté
   premium/discount (acheter en discount, vendre en premium).
3. Attendre que le prix vienne dans la zone, chercher une réaction (sweep + réintégration, rejet).
4. Entrée limite sur la zone, stop au-delà de la zone, objectif ~1R.
5. Risque égal par trade (0.5 %), rester dehors autour des news à fort impact.

Hypothèses à tester : (aucune pour l'instant)
"""


def utc_iso(ts: float | None = None) -> str:
    return datetime.fromtimestamp(ts if ts is not None else time.time(), tz=timezone.utc).strftime("%Y-%m-%d %H:%M")


def utc_day(ts: float | None = None) -> str:
    return datetime.fromtimestamp(ts if ts is not None else time.time(), tz=timezone.utc).strftime("%Y-%m-%d")


def _write_atomic(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


class Memory:
    def __init__(self, data_dir: Path):
        self.dir = Path(data_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / "playbook_history").mkdir(exist_ok=True)
        if not self.playbook_path.exists():
            _write_atomic(self.playbook_path, SEED_PLAYBOOK)
        if not self.lessons_path.exists():
            _write_atomic(self.lessons_path, "# Mes leçons\n")

    playbook_path = property(lambda self: self.dir / "playbook.md")
    lessons_path = property(lambda self: self.dir / "lessons.md")
    trades_path = property(lambda self: self.dir / "trades.json")
    state_path = property(lambda self: self.dir / "state.json")
    journal_path = property(lambda self: self.dir / "journal.jsonl")

    # --- journal
    def log(self, kind: str, **data) -> None:
        rec = {"at": utc_iso(), "ts": int(time.time()), "kind": kind, **data}
        with self.journal_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")

    # --- état
    def state(self) -> dict:
        if self.state_path.exists():
            return json.loads(self.state_path.read_text(encoding="utf-8"))
        return {}

    def save_state(self, st: dict) -> None:
        _write_atomic(self.state_path, json.dumps(st, ensure_ascii=False, indent=1))

    # --- trades
    def trades(self) -> dict:
        if self.trades_path.exists():
            return json.loads(self.trades_path.read_text(encoding="utf-8"))
        return {}

    def save_trades(self, t: dict) -> None:
        _write_atomic(self.trades_path, json.dumps(t, ensure_ascii=False, indent=1))

    def record_order(self, ticket: int, **info) -> None:
        t = self.trades()
        t[str(ticket)] = {"ticket": ticket, "placed_at": utc_iso(), "placed_ts": int(time.time()),
                          "status": "placed", **info}
        self.save_trades(t)

    def apply_deals(self, deals: list[dict]) -> list[dict]:
        """Rattache les deals MT5 (magic de l'agent) aux ordres journalisés. Renvoie les trades clôturés maintenant."""
        t = self.trades()
        closed_now = []
        by_pos: dict[int, list[dict]] = {}
        for d in deals:
            by_pos.setdefault(int(d["position_id"]), []).append(d)
        for pos_id, ds in by_pos.items():
            rec = t.get(str(pos_id))
            if rec is None:
                rec = t[str(pos_id)] = {"ticket": pos_id, "status": "placed", "symbol": ds[0]["symbol"],
                                        "note": "position inconnue du journal (placée hors agent ?)"}
            ins = [d for d in ds if d["entry"] == 0]
            outs = [d for d in ds if d["entry"] in (1, 2, 3)]
            if ins:
                # coûts d'entrée mémorisés : le deal d'entrée peut sortir de la fenêtre d'historique plus tard
                rec["in_volume"] = sum(d["volume"] for d in ins)
                rec["in_cost"] = round(sum(d["commission"] + d.get("fee", 0.0) for d in ins), 2)
            if ins and rec["status"] == "placed":
                rec["status"] = "open"
                rec["filled_at"] = utc_iso(ins[0]["time"])
                rec["fill_price"] = ins[0]["price"]
            if outs and rec.get("status") != "closed":
                in_vol = rec.get("in_volume")
                out_vol = sum(d["volume"] for d in outs)
                if not in_vol or out_vol + 1e-9 >= in_vol:
                    pnl = sum(d["profit"] + d["commission"] + d["swap"] + d.get("fee", 0.0) for d in outs)
                    pnl += rec.get("in_cost", 0.0)
                    last = max(outs, key=lambda d: d["time"])
                    rec.update(status="closed", closed_at=utc_iso(last["time"]), exit_price=last["price"],
                               pnl_usd=round(pnl, 2),
                               exit_reason={4: "SL", 5: "TP", 6: "STOP_OUT"}.get(last["reason"], "manuel/agent"))
                    risk = rec.get("risk_usd")
                    if risk:
                        rec["r_multiple"] = round(pnl / risk, 3)
                    closed_now.append(rec)
        self.save_trades(t)
        return closed_now

    def open_position_ids(self) -> list[int]:
        return [int(k) for k, t in self.trades().items() if t.get("status") in ("open", "placed")]

    def mark_vanished(self, live_tickets: set[int], min_age_s: int = 600) -> list[int]:
        """Ordres en attente disparus sans aucun deal (annulés à la main / par le broker) → 'vanished'."""
        t = self.trades()
        gone = []
        now = time.time()
        for key, rec in t.items():
            if rec.get("status") == "placed" and int(key) not in live_tickets \
                    and now - float(rec.get("placed_ts", now)) > min_age_s:
                exp = min(float(x) for x in (rec.get("expiry_ts"), rec.get("broker_expiry")) if x) \
                    if (rec.get("expiry_ts") or rec.get("broker_expiry")) else None
                # expiré côté broker (heure serveur = UTC) ≠ annulé à la main
                rec["status"] = "expired" if exp is not None and now >= exp - 120 else "vanished"
                gone.append(int(key))
        if gone:
            self.save_trades(t)
        return gone

    def set_status(self, ticket: int, status: str, **extra) -> None:
        t = self.trades()
        if str(ticket) in t:
            t[str(ticket)].update(status=status, **extra)
            self.save_trades(t)

    # --- playbook & leçons
    def playbook(self) -> str:
        return self.playbook_path.read_text(encoding="utf-8")

    MAX_PLAYBOOK_CHARS = 6000

    def set_playbook(self, content: str, reason: str) -> None:
        content = str(content)[:self.MAX_PLAYBOOK_CHARS]
        stamp = datetime.now(tz=timezone.utc).strftime("%Y%m%dT%H%M%S")
        (self.dir / "playbook_history" / f"{stamp}.md").write_text(self.playbook(), encoding="utf-8")
        _write_atomic(self.playbook_path, content.rstrip() + "\n")
        self.log("playbook_update", reason=reason)

    def lessons(self, max_chars: int = 12000) -> str:
        text = self.lessons_path.read_text(encoding="utf-8")
        return text if len(text) <= max_chars else "…(anciennes leçons tronquées)…\n" + text[-max_chars:]

    def add_lesson(self, lesson: str) -> None:
        with self.lessons_path.open("a", encoding="utf-8") as f:
            f.write(f"\n- [{utc_iso()}] {lesson.strip()}\n")
