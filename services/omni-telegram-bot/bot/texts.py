"""Textes de l'interface (francais simple) et utilitaires d'affichage."""
from __future__ import annotations

import html
import re

WELCOME = (
    "Bienvenue ! Je suis votre assistant intelligent connecté à DeepSeek, "
    "relié à votre système de trading OMNI.\n\n"
    "Utilisez le menu ci-dessous pour discuter avec l'IA ou consulter l'état du système."
)

# En-tête du menu (Telegram exige un texte avec un clavier : autant qu'il soit sobre).
MENU_TITLE = "🧭 <b>OMNI</b> — poste de commande"

# Les TROIS horizons réellement exécutés (contrat K5) — même méthode, trois unités de temps
# de cartographie. Version HTML (messages non échappés) + version texte (rendus passés à esc()).
HORIZONS = (
    "<b>Trois horizons en parallèle</b>\n\n"
    "• <b>Swing</b> — zones H4 : le flux de fond, quelques opportunités par semaine.\n"
    "• <b>Day trading</b> — zones H1 : les opportunités de la journée.\n"
    "• <b>Intraday</b> — zones M15 : les réactions courtes, surtout en killzone.\n\n"
    "Même méthode pour les trois : biais D1→H4, zone fraîche du bon côté, entrée limite, "
    "stop structurel, objectif 1R, risque identique."
)

HORIZONS_PLAIN = (
    "— ⏱️ LES TROIS HORIZONS EXÉCUTÉS —\n"
    "\n"
    "• Swing (zones H4) : le flux de fond, quelques opportunités par semaine.\n"
    "• Day trading (zones H1) : les opportunités de la journée.\n"
    "• Intraday (zones M15) : les réactions courtes, surtout en killzone.\n"
    "\n"
    "Même méthode pour les trois : biais D1→H4, zone fraîche du bon côté, entrée\n"
    "limite, stop structurel, objectif 1R, risque identique. Chaque horizon est\n"
    "mesuré SÉPARÉMENT — aucun ne bénéficie du résultat d'un autre."
)

HELP = (
    "<b>Aide</b>\n\n"
    "<b>Commandes</b>\n"
    "/start — démarrer le bot\n"
    "/menu — menu principal\n"
    "/status — état du système sur 24 heures\n"
    "/shadow — bilan Shadow complet (tous les statuts, rien de caché)\n"
    "/verdicts — bilan exact de chaque famille observée en Shadow\n"
    "/sources — santé de TC, IA, news et macro\n"
    "/signaux — derniers signaux\n"
    "/positions — dernières entrées journalisées\n"
    "/historique — derniers trades fermés\n"
    "/trading — 🎮 trading manuel : voir les positions réelles, fermer, annuler, prendre "
    "une position (comptes traders ; démo ; double confirmation)\n"
    "/trades — 📋 tes trades + ton compte (positions auto/manuelles, ordres en attente, "
    "équité, risque engagé) — envoyé aussi automatiquement le matin\n"
    "/remarque — 📝 envoyer une remarque à l'assistant (ce qui doit être corrigé) : "
    "elles sont assemblées et traitées d'un coup, dans l'heure\n"
    "/remarques — mes remarques, chacune avec SON statut et SA réponse (en attente / en cours / "
    "corrigée / expliquée / refusée / en mesure)\n"
    "/chat — discuter avec l'IA\n"
    "/reset — nouvelle conversation\n"
    "/history — mes conversations\n"
    "/settings — mes preferences\n"
    "/vocal — le brief du jour en audio (raconté, sans chiffres)\n"
    "/help — cette aide\n\n"
    + HORIZONS + "\n\n"
    "<b>Bon a savoir</b>\n"
    "• Chaque signal arrive en <b>DEUX messages</b> : <b>1/2</b> l'essentiel avec les boutons "
    "(prendre / modifier / ignorer), <b>2/2</b> le détail complet du plan.\n"
    "• Une <b>remarque</b> (/remarque) part telle quelle à l'assistant : rien n'est perdu même "
    "s'il n'est pas en session — elle attend son tour avec les autres. Chacune reçoit ensuite "
    "<b>son propre statut et sa propre réponse</b> : aucune ne peut être classée en lot.\n"
    "• 🎙️ Tu peux <b>envoyer un message vocal</b> (jusqu'à 2 minutes) : il est transcrit "
    "<b>sur la machine</b>, tu vois le texte compris, puis tu choisis — en faire une remarque, "
    "l'envoyer à l'IA, ou annuler. Rien n'est enregistré avant ton clic.\n"
    "• L'IA <b>explique et propose</b>, elle n'ouvre/ne ferme jamais un trade toute seule — "
    "et elle voit l'état live OMNI à chaque message.\n"
    "• Le tableau de bord et les signaux sont en <b>lecture seule</b> pour le moment.\n"
    "• Le <b>brief vocal</b> est un texte raconté (voix féminine) : ce qui se passe et pourquoi, "
    "sans chiffres — les chiffres exacts sont dans /shadow.\n"
    "• Utilisez le bouton « Retour » a tout moment."
)

AI_DISCLAIMER = "ℹ️ L'IA donne un avis informatif. Elle n'execute aucune action de trading."


def esc(s) -> str:
    return html.escape(str(s) if s is not None else "")


def md_to_html(text: str) -> str:
    """Convertit le Markdown de DeepSeek en HTML Telegram (gras, italique, code, titres, listes, liens).

    Robuste : on isole d'abord les blocs de code, on echappe le reste, puis on applique les styles.
    Si le rendu casse cote Telegram, l'appelant renvoie en texte brut (repli).
    """
    text = text or ""
    blocks: list[str] = []
    inlines: list[str] = []

    def _stash_block(m: re.Match) -> str:
        blocks.append(m.group(2) or "")
        return f"\x00B{len(blocks) - 1}\x00"

    def _stash_inline(m: re.Match) -> str:
        inlines.append(m.group(1))
        return f"\x00I{len(inlines) - 1}\x00"

    text = re.sub(r"```(\w+)?\n?(.*?)```", _stash_block, text, flags=re.S)
    text = re.sub(r"`([^`\n]+)`", _stash_inline, text)
    text = html.escape(text, quote=False)

    text = re.sub(r"(?m)^\s{0,3}#{1,6}\s*(.+?)\s*$", r"<b>\1</b>", text)      # titres -> gras
    text = re.sub(r"\*\*([^*\n]+?)\*\*", r"<b>\1</b>", text)                  # **gras**
    text = re.sub(r"(?<![\w*])\*([^*\n]+?)\*(?![\w*])", r"<i>\1</i>", text)   # *italique*
    text = re.sub(r"(?<![\w_])_([^_\n]+?)_(?![\w_])", r"<i>\1</i>", text)     # _italique_
    text = re.sub(r"(?m)^\s*[-*]\s+", "• ", text)                            # puces
    text = re.sub(r"\[([^\]]+)\]\((https?://[^\s)]+)\)", r'<a href="\2">\1</a>', text)  # liens

    for i, c in enumerate(inlines):
        text = text.replace(f"\x00I{i}\x00", f"<code>{html.escape(c, quote=False)}</code>")
    for i, c in enumerate(blocks):
        text = text.replace(f"\x00B{i}\x00", f"<pre>{html.escape(c, quote=False)}</pre>")
    return text


def split_message(text: str, limit: int = 4000) -> list[str]:
    """Decoupe proprement un texte long pour Telegram (limite ~4096)."""
    text = text or ""
    if len(text) <= limit:
        return [text]
    parts: list[str] = []
    buf = ""
    for line in text.split("\n"):
        while len(line) > limit:
            parts.append((buf + line[:limit]).rstrip())
            line = line[limit:]
            buf = ""
        if len(buf) + len(line) + 1 > limit:
            parts.append(buf.rstrip())
            buf = line + "\n"
        else:
            buf += line + "\n"
    if buf.strip():
        parts.append(buf.rstrip())
    return [p for p in parts if p]
