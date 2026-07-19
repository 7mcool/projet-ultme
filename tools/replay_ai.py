#!/usr/bin/env python3
# replay_ai.py - Rejoue des signaux historiques (journal backtest) a travers l'IA DeepSeek
# et mesure si l'IA ajoute de la valeur : win% et net P&L des signaux ACCEPTE vs REFUSE vs ATTENDRE.
# But : repondre en ~minutes a "le filtre IA aide-t-il ?" SANS attendre des mois de live.
# Usage : DEEPSEEK_KEY=sk-... python3 replay_ai.py /chemin/journal.csv [limite]
import sys, os, json, time, urllib.request, codecs

JOURNAL = sys.argv[1]
LIMIT   = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
KEY     = os.environ.get("DEEPSEEK_KEY", "")
API     = "https://api.deepseek.com/chat/completions"

# 1) Lire le journal (UTF-16LE) et apparier ENTER -> CLOSE (une position a la fois).
def read_rows(path):
    raw = open(path, "rb").read()
    for bom, enc in ((codecs.BOM_UTF16_LE, "utf-16-le"), (codecs.BOM_UTF8, "utf-8-sig")):
        if raw.startswith(bom):
            return raw.decode(enc).replace("\r", "").split("\n")
    return raw.decode("utf-8", "ignore").replace("\r", "").split("\n")

signals, pending = [], None
for line in read_rows(JOURNAL):
    c = line.split(";")
    if len(c) < 15: continue
    reason = c[12]
    if reason.startswith("ENTER"):
        pending = {"dt": c[0], "sym": c[1], "dir": ("ACHAT" if "BUY" in reason else "VENTE"),
                   "entry": c[5], "sl": c[6], "tp": c[7], "atr": c[11],
                   "ctx": (c[16] if len(c) > 16 else "")}
    elif reason == "CLOSE" and pending is not None:
        try: profit = float(c[14])
        except: profit = 0.0
        pending["profit"] = profit
        pending["win"] = profit > 0
        signals.append(pending); pending = None

signals = signals[:LIMIT]
print(f"Signaux apparies: {len(signals)}  (journal: {os.path.basename(JOURNAL)})", flush=True)
if not signals: sys.exit("Aucun signal exploitable.")

# 2) Demander a l'IA un verdict par signal (format strict pour parsing fiable).
SYS = ("Tu es un analyste trading prudent. On te donne un signal technique deja genere par une strategie. "
       "Reponds UNIQUEMENT par une ligne: VERDICT|NOTE  ou VERDICT est ACCEPTE, REFUSE ou ATTENDRE, "
       "et NOTE un entier 0-10 (confiance). Aucune autre explication.")

def ask(sig):
    u = (f"Signal {sig['dir']} sur {sig['sym']}. Entree {sig['entry']}, stop {sig['sl']}, objectif {sig['tp']}, "
         f"ATR {sig['atr']}. Contexte: {sig['ctx'] or 'n/d'}. Faut-il prendre ce trade ?")
    body = json.dumps({"model": "deepseek-chat", "temperature": 0,
        "messages": [{"role": "system", "content": SYS}, {"role": "user", "content": u}]}).encode()
    req = urllib.request.Request(API, data=body,
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    try:
        r = json.loads(urllib.request.urlopen(req, timeout=40).read())
        txt = r["choices"][0]["message"]["content"].strip().upper()
        v = "ACCEPTE" if "ACCEPTE" in txt else ("REFUSE" if "REFUSE" in txt else "ATTENDRE")
        note = "".join(ch for ch in txt.split("|")[-1] if ch.isdigit())[:2] or "0"
        return v, int(note)
    except Exception as e:
        return "ERR", 0

# 3) Tabuler win% et net par verdict.
buckets = {"ACCEPTE": [], "REFUSE": [], "ATTENDRE": [], "ERR": []}
for i, s in enumerate(signals):
    v, note = ask(s)
    buckets[v].append(s)
    if (i+1) % 20 == 0: print(f"  ...{i+1}/{len(signals)}", flush=True)
    time.sleep(0.2)

def stat(name, rows):
    if not rows: return f"{name:9s} n=0"
    n = len(rows); w = sum(1 for x in rows if x["win"]); net = sum(x["profit"] for x in rows)
    return f"{name:9s} n={n:<4d} win%={100*w/n:5.1f}  net={net:+8.2f}"

allrows = [s for k in ("ACCEPTE","REFUSE","ATTENDRE") for s in buckets[k]]
print("\n===== RESULTAT REJEU IA =====")
print(stat("GLOBAL", allrows))
for k in ("ACCEPTE","REFUSE","ATTENDRE","ERR"): print(stat(k, buckets[k]))
acc, ref = buckets["ACCEPTE"], buckets["REFUSE"]
if acc and ref:
    aw = 100*sum(1 for x in acc if x["win"])/len(acc)
    rw = 100*sum(1 for x in ref if x["win"])/len(ref)
    print(f"\nVERDICT: ACCEPTE win% ({aw:.1f}) {'>' if aw>rw else '<='} REFUSE win% ({rw:.1f}) "
          f"-> l'IA {'AJOUTE de la valeur' if aw>rw+3 else 'NaJOUTE PAS de valeur nette'}")
