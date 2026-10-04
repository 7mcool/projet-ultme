"""Le cerveau : un modèle open source (Ollama, sur le VPS) raisonne, appelle ses outils et décide.

Cycle `trade` (toutes les heures) : il voit son compte, ses résultats récents, sa stratégie et ses
leçons, analyse librement le marché et agit (ou non).
Cycle `reflect` (une fois par jour) : bilan de ses trades réels, leçons, réécriture de sa stratégie si
ses résultats le justifient.
"""
from __future__ import annotations

import http.client
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from .config import Settings
from .guards import HALT_PREFIXES, close_all_requested, entry_block, roll_day
from .memory import Memory, utc_iso
from .tools import TOOLS, Toolbox, _hour_key, sync_results

MAX_TOOL_RESULT_CHARS = 10_000
NUM_PREDICT = 4096                         # plafond de génération par réponse (borne la durée d'un tour)

METHOD_SUMMARY = """Méthode des cours de l'utilisateur (SMC/ICT top-down par zones) — connaissance, pas obligation :
1. Biais structurel D1 puis H4 par la structure seule (hauts et bas montants = haussier) ; ne pas trader
   contre le H4.
2. Repérer à l'avance les zones d'intérêt (Order Blocks, FVG) dans le sens du biais, fraîches (peu ou pas
   retouchées), du bon côté du range : acheter en discount (< 50 % du range), vendre en premium (> 50 %).
3. Attendre que le prix ENTRE dans une zone valide ; ne rien faire tant qu'il n'y vient pas.
4. Confirmer la réaction dans la zone : prise de liquidité (sweep d'un plus haut/bas) puis réintégration,
   rejet net, ou entrée limite directe avec stop large.
5. Entrée limite sur la zone, stop au-delà de la zone, objectif ~1R ; risque égal par trade (0.5 à 1 %).
6. Rester dehors autour des annonces à fort impact ; s'arrêter après −2 % sur la journée ou 3 pertes.
Faits mesurés sur ce projet : le flux brut de signaux OMNI a perdu (PF ≈ 0.83–0.88) ; les filtres par IA
n'ont jamais battu le hasard ; les gros R:R, le trailing et les sorties partielles ont été mesurés perdants."""

SYSTEM_RULES = """Tu es OMNI-AGENT, un trader IA autonome. Tu gères SEUL le compte MT5 DÉMO {login} (Exness, \
argent fictif) via tes outils. Objectif : faire croître l'equity de ce compte le plus vite possible, en \
apprenant en continu des données du présent et de tes propres résultats.

LIBERTÉ TOTALE sur la stratégie : instruments, sens, style (scalp, intraday, swing), types d'ordres, gestion, \
méthode (celle des cours ci-dessous, une autre, ou un mélange). Ne pas trader est une décision valable.

RÈGLES APPLIQUÉES PAR LE CODE (impossibles à contourner) : ordres refusés hors du compte démo {login} ; stop \
obligatoire ; risque par trade ≤ {max_risk} % (la taille est calculée depuis ton risque et ton stop) ; tu ne \
touches qu'à tes propres positions ; garde-fous du compte {guards} ; arrêt d'urgence posé par l'utilisateur = \
plus aucune entrée.

HONNÊTETÉ (non négociable) : décide uniquement sur des données obtenues par tes outils, jamais sur des prix \
inventés ; chaque ordre a une thèse chiffrée et une invalidation ; une stratégie se juge sur une série, pas \
sur un trade ; les coûts comptent (spread) : vérifie le spread avant un petit objectif.

PRATIQUE : symboles broker avec suffixe « m » (EURUSDm, XAUUSDm, BTCUSDm, US500m…). Heures UTC. Forex, \
métaux et indices fermés le week-end ; crypto 24/7. Utilise les outils un par un, lis leurs résultats, puis \
décide.

FIN DE CYCLE : quand tu as fini, réponds SANS appeler d'outil par un résumé en français de 3 à 8 lignes : \
ce que tu as vu, ce que tu as fait et pourquoi, ce que tu surveilles."""

TRADE_TASK = """Cycle de trading — {now} UTC.

Compte et positions (début du cycle) :
{account}

Tes trades clôturés depuis le dernier cycle : {closed}

Tes derniers trades et statistiques :
{journal}

Analyse le marché avec tes outils et agis comme tu le juges bon."""

REFLECT_TASK = """Bilan quotidien — {now} UTC.

Tes trades (thèse et résultat réel) :
{journal}

Compte : {account}

Post-mortem chiffré : qu'est-ce qui a marché, qu'est-ce qui a échoué, pourquoi ? Ajoute les leçons utiles \
(add_lesson). Si tes résultats mesurés le justifient, réécris ta stratégie (update_playbook). Tu peux gérer \
tes positions ouvertes. Pas d'obligation de trader."""

_THINK_RE = re.compile(r"<think>.*?</think>", re.S)
_TOOL_TXT_RE = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.S)


def build_system(s: Settings, mem: Memory) -> str:
    guards = ("ACTIFS : −2 %/jour, +1 %/jour → arrêt des entrées, 3 pertes de suite → pause, "
              f"{s.max_open} positions/ordres max" if s.guards else "COUPÉS par l'utilisateur")
    rules = SYSTEM_RULES.format(login=s.expected_login, max_risk=s.max_risk_pct, guards=guards)
    return (f"{rules}\n\n{METHOD_SUMMARY}\n\n# Ta stratégie actuelle (playbook)\n\n{mem.playbook()}"
            f"\n\n# Tes leçons\n\n{mem.lessons(4000)}")


def ollama_tools() -> list[dict]:
    return [{"type": "function", "function": t} for t in TOOLS]


class OllamaError(RuntimeError):
    pass


def ollama_chat(s: Settings, messages: list[dict], think: bool, timeout: float | None = None) -> dict:
    body = {"model": s.model, "messages": messages, "tools": ollama_tools(), "stream": False,
            "options": {"num_ctx": s.num_ctx, "temperature": s.temperature, "num_predict": NUM_PREDICT},
            "keep_alive": "10m"}
    if think:
        body["think"] = True
    req = urllib.request.Request(f"{s.ollama_url}/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout or s.request_timeout_s) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raise OllamaError(f"HTTP {e.code} : {e.read().decode(errors='replace')[:300]}") from e
    except (OSError, http.client.HTTPException, ValueError) as e:  # injoignable, coupé, réponse illisible
        raise OllamaError(f"Ollama ({s.ollama_url}) : {type(e).__name__}: {e}") from e


def parse_tool_calls(msg: dict) -> list[tuple[str, dict]]:
    """Appels d'outils d'une réponse Ollama ; tolère les arguments en texte JSON et les appels écrits dans le
    texte (<tool_call>{...}</tool_call>) par certains modèles quand leur gabarit déraille."""
    calls = []
    for c in msg.get("tool_calls") or []:
        fn = c.get("function") or {}
        args = fn.get("arguments") or {}
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except json.JSONDecodeError:
                args = {}
        calls.append((fn.get("name", ""), args if isinstance(args, dict) else {}))
    if not calls:                       # appels écrits dans le texte (hors zone de réflexion <think>)
        for raw in _TOOL_TXT_RE.findall(_THINK_RE.sub("", msg.get("content") or "")):
            try:
                d = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if not isinstance(d, dict) or not isinstance(d.get("name"), str):
                continue
            args = d.get("arguments") or {}
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    args = {}
            calls.append((d["name"], args if isinstance(args, dict) else {}))
    return calls


def clean_text(text: str) -> str:
    return _TOOL_TXT_RE.sub("", _THINK_RE.sub("", text or "")).strip()


def estimate_tokens(text: str) -> int:
    """Estimation PRUDENTE : les tokenizers Qwen/Llama découpent chaque chiffre en un token ; le reste ≈ 3
    caractères par token. Les données de marché étant surtout des chiffres, 1 caractère ≈ 1 token."""
    digits = sum(c.isdigit() for c in text)
    return digits + (len(text) - digits) // 3 + 1


TOOLS_TOKENS = estimate_tokens(json.dumps(TOOLS, ensure_ascii=False))


def _shrink(content: str, cut: int) -> str:
    """Retire `cut` caractères d'un résultat : pour un CSV de bougies, les lignes les PLUS ANCIENNES
    (la fin = le présent) ; sinon la fin du texte."""
    lines = content.split("\n")
    hi = next((i for i, ln in enumerate(lines) if ln.startswith("time,open")), None)
    if hi is not None:
        head, rows = lines[:hi + 1], lines[hi + 1:]
        removed = 0
        while len(rows) > 20 and removed < cut:          # on garde toujours au moins les 20 dernières bougies
            removed += len(rows.pop(0)) + 1
        return "\n".join(["# (bougies anciennes retirées faute de place)"] + head + rows)
    return content[:max(0, len(content) - cut)] + "\n…(tronqué faute de place)"


def fit_context(messages: list[dict], num_ctx: int) -> None:
    """Ollama tronque SILENCIEUSEMENT le début du contexte s'il déborde (le système disparaîtrait) : on
    efface d'abord le contenu des plus anciens résultats d'outils. Budget = contexte − schémas d'outils −
    place réservée à la réponse."""
    budget = max(1000, num_ctx - TOOLS_TOKENS - NUM_PREDICT - 512)

    def size() -> int:
        return sum(estimate_tokens(m.get("content") or "") + estimate_tokens(json.dumps(m.get("tool_calls") or ""))
                   for m in messages)
    last_assistant = max((i for i, m in enumerate(messages) if m.get("role") == "assistant"), default=len(messages))
    for m in messages[:last_assistant]:                 # les résultats du tour en cours restent intacts
        if size() <= budget:
            return
        if m.get("role") == "tool" and not m.get("_trimmed"):
            m["content"] = "(ancien résultat effacé pour garder de la place — rappelle l'outil si besoin)"
            m["_trimmed"] = True
    excess = size() - budget
    if excess > 0:                                      # dernier recours : raccourcir les résultats du tour
        current = [m for m in messages[last_assistant:] if m.get("role") == "tool"]
        for m in current:
            cut = min(len(m["content"]), 3 * (excess // max(1, len(current)) + 1))   # 1 token ≤ 3 caractères
            m["content"] = _shrink(m["content"], cut)


def make_notifier(s: Settings):
    if not (s.telegram_token and s.telegram_chat_id):
        return lambda text: None
    chats = [c.strip() for c in s.telegram_chat_id.replace(";", ",").split(",") if c.strip()]

    def send(text: str) -> None:
        for chat in chats:
            data = urllib.parse.urlencode({"chat_id": chat, "text": text[:4000]}).encode()
            try:
                urllib.request.urlopen(f"https://api.telegram.org/bot{s.telegram_token}/sendMessage", data, timeout=15)
            except OSError:
                pass                                           # une notif ratée ne doit jamais casser un cycle
    return send


def housekeeping(s: Settings, bridge, mem: Memory, notify, closed: list[dict] | None = None) -> tuple[dict, list[dict]]:
    """Avant de réfléchir : résultats réels synchronisés, arrêts d'urgence et garde-fous appliqués aux ordres
    en attente, ordres expirés ou disparus mis à jour, jour calé. `closed` reçoit les trades clôturés dès
    leur synchro, pour qu'ils soient annoncés même si la suite échoue."""
    closed = closed if closed is not None else []
    closed += sync_results(bridge, mem)
    acct = bridge.call("account")
    if not acct.get("ok"):
        return acct, closed
    roll_day(mem, float(acct["account"]["equity"]), acct["positions"])
    failures = []
    if close_all_requested(s):
        for p in acct["positions"]:
            r = bridge.call("close", ticket=int(p["ticket"]))
            if not r.get("ok"):
                failures.append(f"position {p['ticket']} : {r.get('error') or r.get('retcode')}")
    block = entry_block(s, mem, acct, _hour_key())
    if block.startswith(HALT_PREFIXES):          # un ordre en attente ne doit pas devenir une entrée après un arrêt
        for o in acct["orders"]:
            r = bridge.call("cancel", ticket=int(o["ticket"]))
            if r.get("ok"):
                mem.set_status(int(o["ticket"]), "cancelled", cancel_reason=block)
            else:
                failures.append(f"ordre {o['ticket']} : {r.get('error') or r.get('retcode')}")
        if acct["orders"] or (close_all_requested(s) and acct["positions"]):
            mem.log("halt_cleanup", reason=block, positions=len(acct["positions"]), orders=len(acct["orders"]),
                    failures=failures)
            notify(f"🛑 {block} — l'agent a nettoyé ses ordres/positions"
                   + (f" ; ÉCHECS : {'; '.join(failures)}" if failures else "."))
        acct = bridge.call("account")
    if acct.get("ok"):
        live = {int(x["ticket"]) for x in acct["orders"] + acct["positions"]}
        now = time.time()
        for key, rec in mem.trades().items():
            exp = rec.get("expiry_ts")
            if rec.get("status") == "placed" and exp and exp < now and int(key) in live:
                if bridge.call("cancel", ticket=int(key)).get("ok"):
                    mem.set_status(int(key), "expired")
                    mem.log("expire", ticket=int(key))
        mem.mark_vanished(live)
        known = mem.trades()
        for x in acct["orders"] + acct["positions"]:          # ordre « orphelin » (réponse du pont perdue)
            if str(x["ticket"]) not in known:
                pending = "type" in x
                mem.record_order(int(x["ticket"]), symbol=x.get("symbol"), side=x.get("side"),
                                 order_type=x.get("type", "market"), stop_loss=x.get("sl"),
                                 take_profit=x.get("tp"), risk_usd=None, adopted=True,
                                 expiry_ts=now + 24 * 3600 if pending else None,
                                 note="adopté : passé par l'agent mais absent du journal (réponse perdue)")
                if not pending:
                    mem.set_status(int(x["ticket"]), "open")
                notify(f"⚠️ OMNI-AGENT : {'ordre' if pending else 'position'} {x['ticket']} {x['symbol']} "
                       "retrouvé hors journal, repris (risque non mesuré).")
    st = mem.state()
    st["history_since"] = int(time.time()) - 3 * 86400        # fenêtre glissante : rattrape les deals tardifs
    mem.save_state(st)
    return acct, closed


def _notify_closed(notify, closed: list[dict]) -> None:
    for t in closed:
        notify(f"🤖 Trade clôturé {t.get('symbol')} {t.get('side', '')} : {t.get('pnl_usd')} $ "
               f"({t.get('r_multiple', '?')} R, {t.get('exit_reason')})")


def _compact(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), default=str)


def run_cycle(kind: str, s: Settings, bridge, mem: Memory, chat=None, notify=None) -> dict:
    """Un cycle complet. `chat` est injectable pour les tests (par défaut : Ollama)."""
    notify = notify or make_notifier(s)
    deadline = time.time() + s.cycle_timeout_min * 60
    chat = chat or (lambda msgs, think: ollama_chat(s, msgs, think, timeout=max(30.0, deadline - time.time())))
    t0 = time.time()
    closed: list[dict] = []
    try:
        acct, closed = housekeeping(s, bridge, mem, notify, closed)
    except Exception as e:                       # MT5 injoignable : on n'improvise pas sans données
        _notify_closed(notify, closed)
        mem.log("cycle", cycle_kind=kind, stop=f"erreur MT5 : {e}", seconds=round(time.time() - t0), model=s.model,
                actions=[], summary="")
        notify(f"⚠️ OMNI-AGENT : cycle annulé, MT5 injoignable ({e})")
        return {"kind": kind, "stop": f"erreur MT5 : {e}", "actions": [], "summary": ""}
    _notify_closed(notify, closed)
    if close_all_requested(s):
        mem.log("cycle", cycle_kind=kind, stop="close_all", seconds=round(time.time() - t0), model=s.model,
                actions=[], summary="CLOSE_ALL.txt=1 : aucun raisonnement, aucune entrée.")
        return {"kind": kind, "stop": "close_all", "actions": [], "summary": ""}
    tb = Toolbox(s, bridge, mem, notify)
    now = utc_iso()
    if kind == "reflect":
        task = REFLECT_TASK.format(now=now, journal=_compact(tb.get_journal(60)), account=_compact(acct))
    else:
        task = TRADE_TASK.format(now=now, account=_compact(acct), closed=_compact(closed) if closed else "aucun",
                                 journal=_compact(tb.get_journal(10)))
    messages: list[dict] = [{"role": "system", "content": build_system(s, mem)}, {"role": "user", "content": task}]
    think = s.think
    truncated = 0
    final_text, notes, stop = "", [], "max_turns"
    for _ in range(s.max_turns):
        if time.time() - t0 > s.cycle_timeout_min * 60:
            stop = "timeout"
            break
        fit_context(messages, s.num_ctx)
        wire = [{k: v for k, v in m.items() if not k.startswith("_")} for m in messages]
        try:
            resp = chat(wire, think)
        except OllamaError as e:
            if think and "think" in str(e).lower():          # modèle sans mode « réflexion » : on continue sans
                think = False
                continue
            stop = f"erreur Ollama : {e}"
            break
        msg = resp.get("message") or {}
        if msg.get("thinking"):
            notes.append(msg["thinking"][-1500:])
        calls = parse_tool_calls(msg)
        if resp.get("done_reason") == "length" and not calls:   # coupé par la limite : on relance, plus court
            truncated += 1
            if truncated > 2:
                stop = "tronqué"
                break
            messages.append({"role": "user", "content": "Ta réponse a été coupée (limite de longueur). Réfléchis "
                             "plus brièvement et appelle directement l'outil nécessaire, ou donne ton résumé."})
            continue
        text = clean_text(msg.get("content", ""))
        if msg.get("tool_calls"):
            messages.append({"role": "assistant", "content": text, "tool_calls": msg["tool_calls"]})
        else:                                  # appels écrits dans le texte : on garde le texte brut
            messages.append({"role": "assistant", "content": _THINK_RE.sub("", msg.get("content") or "").strip()})
        if not calls:
            final_text, stop = text, "fin"
            break
        for name, args in calls:
            out, is_err = tb.run(name, args)
            if len(out) > MAX_TOOL_RESULT_CHARS:
                out = out[:MAX_TOOL_RESULT_CHARS] + "\n…(tronqué)"
            messages.append({"role": "tool", "tool_name": name, "content": ("ERREUR : " if is_err else "") + out})
    _notify_closed(notify, tb.closed_midcycle)
    mem.log("cycle", cycle_kind=kind, stop=stop, seconds=round(time.time() - t0), model=s.model, actions=tb.actions,
            summary=final_text, reasoning=notes[-2:])
    if tb.actions or kind == "reflect" or stop == "timeout" or stop.startswith("erreur"):
        notify(f"🤖 OMNI-AGENT ({kind}, {stop}) — {final_text[:3000] or '(pas de résumé)'}")
    return {"kind": kind, "stop": stop, "seconds": round(time.time() - t0), "actions": tb.actions,
            "summary": final_text}
