"""Claviers inline (menus, sous-menus, boutons Retour)."""
from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_menu(is_admin: bool = False) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="💬 Discuter avec l'IA", callback_data="menu:chat")
    b.button(text="🧠 Nouvelle conversation", callback_data="chat:new")
    b.button(text="🎮 Trading manuel", callback_data="menu:trading")
    b.button(text="📋 Mes trades & mon compte", callback_data="view:trades")
    b.button(text="📊 Tableau de bord", callback_data="view:dashboard")
    b.button(text="🌑 Bilan Shadow", callback_data="view:shadow")
    b.button(text="🎙️ Brief vocal", callback_data="view:voice")
    b.button(text="📈 Positions ouvertes", callback_data="view:positions")
    b.button(text="📋 Historique des trades", callback_data="view:history")
    b.button(text="🔔 Signaux", callback_data="view:signals")
    b.button(text="🩺 Santé des sources", callback_data="view:sources")
    b.button(text="🖥️ État du système", callback_data="view:system")
    b.button(text="⚙️ Paramètres", callback_data="menu:settings")
    b.button(text="🛠️ Réglages système", callback_data="menu:system")
    # 📝 Remarques : ouvert à TOUS les rôles autorisés (toi et ton oncle).
    b.button(text="📝 Mes remarques", callback_data="menu:remarks")
    b.button(text="👤 Mon profil", callback_data="view:profile")
    b.button(text="ℹ️ Aide", callback_data="view:help")
    if is_admin:
        b.button(text="🔐 Administration", callback_data="menu:admin")
    b.adjust(1, 2, 1, 2, 2, 2, 2, 2, 1, 1, 1)
    return b.as_markup()


def chat_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="💬 Nouvelle discussion", callback_data="chat:new")
    b.button(text="🧠 Résumer la journée", callback_data="chat:summary")
    b.button(text="📊 Analyser les résultats", callback_data="chat:analyze")
    b.button(text="📈 Expliquer un trade", callback_data="chat:explain_trade")
    b.button(text="🔎 Expliquer un signal refusé", callback_data="chat:explain_reject")
    b.button(text="🗑️ Effacer la conversation", callback_data="chat:clear")
    b.button(text="⬅️ Retour", callback_data="menu:main")
    b.adjust(1, 2, 2, 1, 1)
    return b.as_markup()


def settings_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🗣️ Langue", callback_data="set:lang")
    b.button(text="✍️ Style de réponse", callback_data="set:style")
    b.button(text="🎭 Rôle de l'IA", callback_data="set:role")
    b.button(text="🧩 Taille du contexte", callback_data="set:ctx")
    b.button(text="📚 Historique on/off", callback_data="set:history")
    b.button(text="🗑️ Supprimer mes données", callback_data="set:wipe")
    b.button(text="⬅️ Retour", callback_data="menu:main")
    b.adjust(2, 2, 2, 1)
    return b.as_markup()


def admin_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="📊 Statistiques", callback_data="adm:stats")
    b.button(text="🐞 Erreurs récentes", callback_data="adm:errors")
    b.button(text="🧪 Test DeepSeek", callback_data="adm:ping")
    b.button(text="⬅️ Retour", callback_data="menu:main")
    b.adjust(2, 1, 1)
    return b.as_markup()


def chat_reply() -> InlineKeyboardMarkup:
    """Mini-clavier discret sous les reponses de l'IA (evite de re-coller le gros menu)."""
    b = InlineKeyboardBuilder()
    b.button(text="🔄 Nouvelle", callback_data="chat:new")
    b.button(text="☰ Menu", callback_data="menu:main")
    b.adjust(2)
    return b.as_markup()


def shadow_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="⚖️ Verdicts Shadow détaillés", callback_data="view:verdicts")
    b.button(text="🧪 Toutes les mesures", callback_data="view:modules")
    b.button(text="🧠 Explique-moi ce rapport", callback_data="chat:explain_shadow")
    b.button(text="⬅️ Retour au menu", callback_data="menu:main")
    b.adjust(1)
    return b.as_markup()


def sources_menu(can_refresh: bool = False) -> InlineKeyboardMarkup:
    """Vue 🩺 Santé des sources. Le bouton TC (contrat K3) n'est offert qu'aux admins."""
    b = InlineKeyboardBuilder()
    if can_refresh:
        b.button(text="🔄 Rafraîchir TC", callback_data="src:tc_refresh")
    b.button(text="⬅️ Retour au menu", callback_data="menu:main")
    b.adjust(1)
    return b.as_markup()


def sources_back() -> InlineKeyboardMarkup:
    """Après une demande de rafraîchissement TC : revenir au relevé ou au menu."""
    b = InlineKeyboardBuilder()
    b.button(text="🩺 Revoir les sources", callback_data="view:sources")
    b.button(text="⬅️ Retour au menu", callback_data="menu:main")
    b.adjust(1)
    return b.as_markup()


def back_menu(target: str = "menu:main") -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="⬅️ Retour au menu", callback_data=target)
    return b.as_markup()


def choice_menu(prefix: str, options: list[tuple[str, str]], back: str = "menu:settings") -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for label, value in options:
        b.button(text=label, callback_data=f"{prefix}:{value}")
    b.button(text="⬅️ Retour", callback_data=back)
    b.adjust(1)
    return b.as_markup()
