"""📋 « Tes trades + ton compte » — le rappel du matin (et /trades à la demande).

Rien de neuf n'est inventé ici : on ASSEMBLE ce qui existe déjà et qui fait foi.
  - positions/ordres RÉELS : `mt5_bridge.read_positions()` (photo TG_POS.txt de l'EA, ~15 s),
  - compte : `market_context.parse_acct()` sur ACCT.txt (équité, solde, résultat du jour,
    risque engagé, positions/ordres du moteur zone),
  - réalisé du jour : le journal Postgres, SI la base est joignable (sinon on se tait).

Deux honnêtetés obligatoires : dire quand la photo n'est PAS fraîche (EA muet > 2 min) et ne
jamais présenter un chiffre qu'on n'a pas. Le rendu est une fonction PURE (`render`) : testable
sans Telegram, sans MT5 et sans base.
"""
from __future__ import annotations

import os
import time

from . import market_context, mt5_bridge, texts
from .config import settings

# Étiquettes d'origine posées par l'EA dans TG_POS.txt.
_SECTIONS = (
    ("AUTO", "🤖 <b>AUTO — moteur zone</b>"),
    ("MANUEL", "✋ <b>MANUEL — tes prises</b>"),
    ("LEGACY", "🕰 <b>ANCIEN — v1 en observation</b>"),
)


def _num(value, default=None):
    try:
        return float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return default


def _money(value) -> str:
    """P&L lisible, signe explicite (« +12.3 $ » / « -4.05 $ ») ; « ? » si illisible."""
    v = _num(value)
    if v is None:
        return "?"
    return f"{v:+.2f} $"


def _round(value, nd: int = 2) -> str:
    """Chiffre arrondi SANS %g (qui massacrerait un prix crypto à 6 chiffres) ; « ? » si illisible."""
    v = _num(value)
    if v is None:
        return "?"
    if nd <= 0:
        return f"{v:.0f}"
    return f"{v:.{nd}f}".rstrip("0").rstrip(".") or "0"


def _pct(value) -> str:
    """Deux décimales FIXES (%, équité, solde) : « 0.00 » reste « 0.00 » — un zéro est une info."""
    v = _num(value)
    return "?" if v is None else f"{v:.2f}"


def _age(opened) -> str:
    """« ouverte depuis 3 h » — l'heure d'ouverture est exportée par l'EA depuis le 20/07."""
    ts = _num(opened)
    if not ts:
        return ""
    mins = int(max(0.0, time.time() - ts) // 60)
    if mins < 60:
        return f" · depuis {mins} min"
    if mins < 60 * 48:
        return f" · depuis {mins // 60} h"
    return f" · depuis {mins // (60 * 24)} j"


def _pos_line(p: dict) -> str:
    snd = "🟢 ACHAT" if str(p.get("dir", "")).upper() == "BUY" else "🔴 VENTE"
    return (f"• #{texts.esc(p.get('ticket'))} {texts.esc(p.get('symbol'))} {snd} "
            f"{_round(p.get('lot'), 2)} lot · entrée {_round(p.get('entry'), 5)} · "
            f"SL {_round(p.get('sl'), 5)} · TP {_round(p.get('tp'), 5)} · "
            f"P&L {_money(p.get('profit'))}{_age(p.get('opened'))}")


def render(pos: dict, acct: dict, fresh: bool | None = None, realized: dict | None = None) -> str:
    """Compose le message. `pos` = mt5_bridge.read_positions(), `acct` = parse_acct(ACCT.txt)."""
    pos = pos or {}
    acct = acct or {}
    positions = list(pos.get("positions") or [])
    pendings = list(pos.get("pendings") or [])
    if fresh is None:
        fresh = mt5_bridge.positions_fresh(pos)

    # AÉRATION (demande utilisateur 20/07 : « c'est trop collé ») : une ligne VIDE avant
    # chaque titre de section ET après, pour que l'œil trouve les blocs sans les lire.
    lines = ["📋 <b>Tes trades &amp; ton compte</b>", ""]
    if not positions and not pendings:
        lines.append("Aucune position ouverte, aucun ordre en attente.")
        if not fresh:
            lines += ["",
                      "⚠️ Et attention : la photo des positions n'est PAS fraîche "
                      "(l'EA n'a rien exporté depuis plus de deux minutes) — ce « rien » "
                      "peut être un silence, pas une vérité."]
    elif not fresh:
        lines.append("⚠️ <b>Photo PAS fraîche</b> (l'EA n'a rien exporté depuis plus de deux "
                     "minutes) : ce qui suit peut être périmé, vérifie dans /trading.")

    total_all = 0.0
    for origin, title in _SECTIONS:
        group = [p for p in positions if str(p.get("origin", "")).upper() == origin]
        if not group:
            continue
        subtotal = sum(_num(p.get("profit"), 0.0) or 0.0 for p in group)
        total_all += subtotal
        lines += ["", f"{title} — {len(group)} position(s), {_money(subtotal)}", ""]
        lines.extend(_pos_line(p) for p in group)

    unknown = [p for p in positions
               if str(p.get("origin", "")).upper() not in {o for o, _ in _SECTIONS}]
    if unknown:
        subtotal = sum(_num(p.get("profit"), 0.0) or 0.0 for p in unknown)
        total_all += subtotal
        lines += ["",
                  f"❔ <b>ORIGINE INCONNUE</b> — {len(unknown)} position(s), {_money(subtotal)}",
                  ""]
        lines.extend(_pos_line(p) for p in unknown)

    if positions:
        lines += ["", f"<b>Total flottant : {_money(total_all)}</b> "
                      "<i>(non réalisé — il bouge tant que c'est ouvert)</i>"]

    lines += ["", "⏳ <b>EN ATTENTE</b>", ""]
    if pendings:
        for o in pendings:
            tag = {"AUTO": "🤖", "MANUEL": "✋", "LEGACY": "🕰"}.get(
                str(o.get("origin", "")).upper(), "")     # origine exportée par l'EA depuis le 20/07
            lines.append(
                f"• {tag} #{texts.esc(o.get('ticket'))} {texts.esc(o.get('symbol'))} "
                f"{texts.esc(o.get('type'))} {_round(o.get('lot'), 2)} lot @ "
                f"{_round(o.get('price'), 5)} · SL {_round(o.get('sl'), 5)} · "
                f"TP {_round(o.get('tp'), 5)}"
            )
    else:
        lines.append("Aucun ordre limite en attente.")

    lines += ["", "💼 <b>COMPTE</b>", ""]
    if acct.get("equity") or acct.get("balance"):
        lines.append(f"• Équité {_pct(acct.get('equity'))} $ · solde {_pct(acct.get('balance'))} $")
        gain = _num(acct.get("zday_profit"), 0.0) or 0.0
        loss = _num(acct.get("zday_loss"), 0.0) or 0.0
        lines.append(f"• Résultat du jour (moteur zone) : +{_pct(gain)}% / -{_pct(loss)}%")
        lines.append(f"• Risque engagé : {_pct(acct.get('zrisk'))}% · "
                     f"positions zone {_round(acct.get('zpos'), 0)} · "
                     f"ordres zone {_round(acct.get('zpending'), 0)}")
    else:
        lines.append("État du compte indisponible (fichier ACCT.txt de l'EA non lu).")

    if realized:
        n = _num(realized.get("n"), 0) or 0
        lines.append(f"• Réalisé du jour (journal) : {int(n)} trade(s) fermé(s), "
                     f"{_money(realized.get('pnl'))}")

    lines += ["", "<i>Compte démo. Les chiffres viennent de l'EA, pas d'une estimation.</i>"]
    return "\n".join(lines)


async def compose() -> str:
    """Branchement réel : positions + compte + (si joignable) réalisé du jour en base."""
    pos = mt5_bridge.read_positions()
    acct = market_context.parse_acct(
        market_context.read_file(os.path.join(settings.mt5_files_dir, "ACCT.txt")))
    realized = None
    try:                                   # import tardif : la base est OPTIONNELLE
        from . import trading
        realized = await trading.day_realized()
    except Exception:                      # noqa: BLE001 — pas de base = pas de ligne, c'est tout
        realized = None
    return render(pos, acct, mt5_bridge.positions_fresh(pos), realized)
