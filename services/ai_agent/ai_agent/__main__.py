"""CLI de l'agent (sur le VPS).

python3 -m ai_agent check            # vérifie MT5 (compte, démo) et Ollama, sans rien trader
python3 -m ai_agent cycle trade      # un cycle de trading (lancé chaque heure par cron)
python3 -m ai_agent cycle reflect    # bilan quotidien
python3 -m ai_agent report           # rapport des résultats réels
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request

from .agent import run_cycle
from .bridge import DockerBridge
from .config import Settings
from .memory import Memory
from .report import build


def cmd_check(s: Settings) -> int:
    ok = True
    r = DockerBridge(s).call("account")
    if not r.get("ok"):
        print("❌ MT5 :", r.get("error"))
        ok = False
    else:
        a = r["account"]
        demo = int(a["trade_mode"]) == 0
        print(f"{'✅' if a['login'] == s.expected_login else '❌'} compte {a['login']} ({a['server']}) — attendu "
              f"{s.expected_login}")
        print(f"{'✅' if demo else '⚠️'} mode {'DÉMO' if demo else 'RÉEL'} · equity {a['equity']} {a['currency']}")
        print(f"   positions de l'agent : {len(r['positions'])} · ordres : {len(r['orders'])} · "
              f"autres positions (EA/humain) : {r['foreign_positions']}")
        ok = ok and a["login"] == s.expected_login and (demo or s.allow_real)
    try:
        with urllib.request.urlopen(f"{s.ollama_url}/api/tags", timeout=10) as resp:
            models = [m["name"] for m in json.loads(resp.read().decode()).get("models", [])]
        has = any(m == s.model or m.split(":")[0] == s.model for m in models)
        print(f"{'✅' if has else '❌'} Ollama {s.ollama_url} · modèle {s.model} "
              f"{'présent' if has else 'ABSENT (ollama pull ' + s.model + ')'} · installés : {models}")
        ok = ok and has
    except OSError as e:
        print("❌ Ollama injoignable :", e)
        ok = False
    print(f"   garde-fous : {'ON' if s.guards else 'OFF'} · risque max/trade {s.max_risk_pct} % · "
          f"arrêt d'urgence {'PRÉSENT' if s.stop_file.exists() else 'absent'} ({s.stop_file})")
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ai_agent", description="Agent IA autonome — démo MT5 via Ollama.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    c = sub.add_parser("cycle")
    c.add_argument("kind", choices=("trade", "reflect"))
    sub.add_parser("report")
    a = ap.parse_args(argv)
    s = Settings()
    if a.cmd == "check":
        return cmd_check(s)
    mem = Memory(s.data_dir)
    if a.cmd == "report":
        text = build(mem)
        (s.data_dir / "REPORT.md").write_text(text, encoding="utf-8")
        print(text)
        return 0
    out = run_cycle(a.kind, s, DockerBridge(s), mem)
    try:
        (s.data_dir / "REPORT.md").write_text(build(mem), encoding="utf-8")
    except Exception as e:                     # le rapport ne doit jamais faire échouer un cycle
        print(f"avertissement : rapport non régénéré ({e})", file=sys.stderr)
    print(json.dumps(out, ensure_ascii=False))
    return 1 if str(out.get("stop", "")).startswith("erreur") else 0


if __name__ == "__main__":
    sys.exit(main())
