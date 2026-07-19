#!/usr/bin/env python3
# replay_ai_oos.py - Valide en OOS le resultat "DeepSeek ajoute de la valeur sur USDJPY".
# Rejoue chaque signal a travers DeepSeek, PUIS scinde DEV (<split) / TEST (>=split) et compare
# ACCEPTE vs REFUSE win% DANS CHAQUE moitie. Reel SEULEMENT si l'ecart tient en DEV ET en TEST.
#   usage: DEEPSEEK_KEY=sk-... python replay_ai_oos.py journal.csv SPLIT(YYYY-MM-DD) [limite]
import sys, os, json, time, urllib.request, codecs, datetime as dt
JOURNAL=sys.argv[1]; SPLIT=dt.datetime.fromisoformat(sys.argv[2]); LIMIT=int(sys.argv[3]) if len(sys.argv)>3 else 1000
KEY=os.environ.get("DEEPSEEK_KEY",""); API="https://api.deepseek.com/chat/completions"

def read_rows(p):
    raw=open(p,"rb").read()
    for bom,enc in ((codecs.BOM_UTF16_LE,"utf-16-le"),(codecs.BOM_UTF8,"utf-8-sig")):
        if raw.startswith(bom): return raw.decode(enc).replace("\r","").split("\n")
    return raw.decode("utf-8","ignore").replace("\r","").split("\n")

sigs=[]; pend=None
for line in read_rows(JOURNAL):
    c=line.split(";")
    if len(c)<15: continue
    if c[12].startswith("ENTER"):
        try: d=dt.datetime.strptime(c[0].strip(),"%Y.%m.%d %H:%M")
        except: pend=None; continue
        pend={"dt":d,"sym":c[1],"dir":("ACHAT" if "BUY" in c[12] else "VENTE"),"entry":c[5],"sl":c[6],"tp":c[7],"atr":c[11],"ctx":(c[16] if len(c)>16 else "")}
    elif c[12]=="CLOSE" and pend:
        try: pend["win"]=float(c[14])>0
        except: pend["win"]=False
        sigs.append(pend); pend=None
sigs=sigs[:LIMIT]
SYS=("Tu es un analyste trading prudent. Signal technique deja genere par une strategie. Reponds UNIQUEMENT "
     "par: VERDICT|NOTE (VERDICT=ACCEPTE/REFUSE/ATTENDRE, NOTE=0-10). Aucune autre explication.")
def ask(s):
    u=f"Signal {s['dir']} {s['sym']}. Entree {s['entry']}, stop {s['sl']}, objectif {s['tp']}, ATR {s['atr']}. Contexte: {s['ctx'] or 'n/d'}. Prendre ?"
    body=json.dumps({"model":"deepseek-chat","temperature":0,"messages":[{"role":"system","content":SYS},{"role":"user","content":u}]}).encode()
    req=urllib.request.Request(API,data=body,headers={"Authorization":f"Bearer {KEY}","Content-Type":"application/json"})
    try:
        r=json.loads(urllib.request.urlopen(req,timeout=40).read()); t=r["choices"][0]["message"]["content"].strip().upper()
        return "ACCEPTE" if "ACCEPTE" in t else ("REFUSE" if "REFUSE" in t else "ATTENDRE")
    except: return "ERR"
for i,s in enumerate(sigs):
    s["v"]=ask(s)
    if (i+1)%40==0: print(f"  ...{i+1}/{len(sigs)}",flush=True)
    time.sleep(0.2)

def report(name,rows):
    acc=[r for r in rows if r["v"]=="ACCEPTE"]; ref=[r for r in rows if r["v"]=="REFUSE"]
    aw=100*sum(r["win"] for r in acc)/len(acc) if acc else 0
    rw=100*sum(r["win"] for r in ref)/len(ref) if ref else 0
    gap=aw-rw
    print(f"{name:18s} ACCEPTE n={len(acc):<3d} win%={aw:5.1f} | REFUSE n={len(ref):<3d} win%={rw:5.1f} | ecart={gap:+5.1f}")
    return gap
print(f"\n===== OOS DeepSeek sur {os.path.basename(JOURNAL)} ({len(sigs)} signaux, split {SPLIT.date()}) =====")
gd=report("DEV (<split)", [s for s in sigs if s["dt"]<SPLIT])
gt=report("TEST (>=split)",[s for s in sigs if s["dt"]>=SPLIT])
report("GLOBAL", sigs)
print("\nVERDICT OOS:", "REEL - l'ecart tient en DEV ET TEST (>+3)" if (gd>3 and gt>3)
      else "BRUIT - l'ecart ne tient pas dans les deux moities (in-sample seulement)")
