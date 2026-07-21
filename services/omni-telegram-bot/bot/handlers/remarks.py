"""📝 MES REMARQUES — la rubrique où tu écris ce qui doit être corrigé (contrat L3).

Ce que ça fait, honnêtement : ta remarque est AJOUTÉE dans `REMARQUES.jsonl` (le dossier
partagé du pont). L'assistant lit ce fichier quand il est en session et corrige — les
remarques s'assemblent donc et sont traitées d'un coup. Rien ne part par le réseau vers
qui que ce soit d'autre, et rien n'est perdu si personne n'est là dans l'heure.

Ouvert à TOUS les rôles autorisés (toi ET ton oncle) : ce n'est pas une action de trading,
c'est un canal de correction — le bot n'écrit qu'un texte dans un fichier.
"""
from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from .. import db, keyboards, remarks, texts
from .common import safe_edit

router = Router()


class Remark(StatesGroup):
    """Une seule étape : le texte de la remarque (patron des FSM existantes)."""
    texte = State()


PROMPT = (
    "📝 <b>Mes remarques</b>\n"
    "\n"
    "Écris ta remarque… — ce qui ne va pas, ce qui manque, ce que tu veux changer.\n"
    "\n"
    "🎙️ Tu peux aussi <b>l'enregistrer en vocal</b> : je te montre ce que j'ai compris et tu "
    "confirmes avant que ce soit enregistré.\n"
    "\n"
    "Elle part directement à l'assistant. <b>Chaque remarque a son propre statut et sa propre "
    "réponse</b> — aucune ne peut être classée en lot.\n"
    "\n"
    "<i>S'il n'est pas en session à ce moment-là, ta remarque n'est PAS perdue : elle "
    "s'accumule avec les autres et sera traitée au passage suivant.</i>"
)

USAGE = (
    "📝 <b>Envoyer une remarque</b>\n"
    "\n"
    "Écris <code>/remarque</code> suivi de ton message.\n"
    "Exemple : <code>/remarque le message de signal est trop collé, aère-le</code>\n"
    "\n"
    "Ou touche « 📝 Mes remarques » dans le menu pour l'écrire en deux temps.\n"
    "Ou envoie simplement un <b>message vocal</b> : il est transcrit sur la machine et tu "
    "valides le texte avant enregistrement.\n"
    "\n"
    "<code>/remarques</code> (avec un s) liste ce que tu as déjà envoyé et où ça en est."
)

FAIL = (
    "⚠️ <b>Remarque NON enregistrée.</b>\n"
    "\n"
    "Le dossier partagé n'est pas accessible en écriture pour l'instant (montage du pont "
    "absent ?). Je préfère te le dire que faire semblant.\n"
    "\n"
    "Ton texte est juste au-dessus dans la conversation : renvoie-le dans un moment."
)


def _abort_kb() -> object:
    b = InlineKeyboardBuilder()
    b.button(text="🚫 Annuler", callback_data="rq:abort")
    b.button(text="📋 Voir mes remarques", callback_data="view:remarks")
    b.adjust(1)
    return b.as_markup()


def _done_kb() -> object:
    b = InlineKeyboardBuilder()
    b.button(text="📝 Une autre remarque", callback_data="menu:remarks")
    b.button(text="📋 Voir mes remarques", callback_data="view:remarks")
    b.button(text="⬅️ Retour au menu", callback_data="menu:main")
    b.adjust(1)
    return b.as_markup()


def _ok_text(when: str) -> str:
    quand = f" ({when}, heure locale UTC+1)" if when else ""
    return (
        "✅ <b>Remarque enregistrée</b>" + texts.esc(quand) + " — elle sera traitée dans l'heure.\n"
        "\n"
        "Elle rejoint la liste envoyée à l'assistant. Elle recevra <b>son propre statut</b> "
        "(corrigée, expliquée, refusée, en mesure) et <b>sa propre réponse</b> : plus de "
        "classement en lot.\n"
        "\n"
        "<i>Honnêtement : si l'assistant n'est pas en session, elle n'est pas perdue — elle "
        "s'accumule et passe au tour suivant.</i>\n"
        "\n"
        "<code>/remarques</code> pour revoir tes remarques et leur statut."
    )


async def save_remark(target: Message, uid: int, texte: str) -> None:
    """Écrit la remarque et répond franchement (succès comme échec). Ne lève jamais.

    Point d'entrée UNIQUE : le texte écrit et le texte dicté (vocal transcrit) passent tous
    les deux par ici — mêmes contrôles, même fichier, même réponse.
    """
    ok = remarks.record(uid, texte)
    if not ok:
        await target.answer(FAIL, reply_markup=keyboards.back_menu())
        return
    rows = remarks.load(uid)
    when = remarks.local_dt(rows[0]["ts"]) if rows else ""
    await target.answer(_ok_text(when), reply_markup=_done_kb())
    try:
        await db.log_action(uid, "remarque", remarks.clean_text(texte)[:200])
    except Exception:                    # noqa: BLE001 — la base ne doit rien bloquer
        pass


# --- Écrire une remarque -------------------------------------------------------------------

@router.message(Command("remarque"))
async def cmd_remarque(message: Message, command: CommandObject, state: FSMContext) -> None:
    texte = remarks.clean_text(command.args)
    if not texte:
        await state.set_state(Remark.texte)
        await message.answer(PROMPT, reply_markup=_abort_kb())
        return
    await state.clear()
    await save_remark(message, message.from_user.id, texte)


@router.callback_query(F.data == "menu:remarks")
async def cb_remarks_new(cq: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(Remark.texte)
    await safe_edit(cq, PROMPT, _abort_kb())
    await cq.answer()


@router.callback_query(F.data == "rq:abort")
async def cb_abort(cq: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await safe_edit(cq, "🚫 Remarque annulée — rien n'a été enregistré.", keyboards.back_menu())
    await cq.answer("Annulé")


@router.message(Remark.texte, F.text & ~F.text.startswith("/"))
async def msg_remark_text(message: Message, state: FSMContext) -> None:
    texte = remarks.clean_text(message.text)
    if not texte:
        await message.answer("Remarque vide. Écris ce que tu veux me dire, "
                             "ou touche « 🚫 Annuler ».", reply_markup=_abort_kb())
        return
    await state.clear()
    await save_remark(message, message.from_user.id, texte)


# --- Relire ses remarques ------------------------------------------------------------------

def _list_kb() -> object:
    b = InlineKeyboardBuilder()
    b.button(text="📝 Nouvelle remarque", callback_data="menu:remarks")
    b.button(text="⬅️ Retour au menu", callback_data="menu:main")
    b.adjust(1)
    return b.as_markup()


@router.message(Command("remarques"))
async def cmd_remarques(message: Message, state: FSMContext) -> None:
    await state.clear()
    view = remarks.render_list(remarks.load(message.from_user.id))
    chunks = texts.split_message(view)
    for i, chunk in enumerate(chunks):
        last = i == len(chunks) - 1
        await message.answer(chunk, reply_markup=_list_kb() if last else None)


@router.callback_query(F.data == "view:remarks")
async def cb_remarks_list(cq: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    view = remarks.render_list(remarks.load(cq.from_user.id))
    await safe_edit(cq, view, _list_kb())
    await cq.answer()


# --- L'usage, quand /remarque est mal utilisé ----------------------------------------------

@router.message(Command("remarque_aide"))
async def cmd_remarque_help(message: Message) -> None:
    await message.answer(USAGE, reply_markup=keyboards.back_menu())
