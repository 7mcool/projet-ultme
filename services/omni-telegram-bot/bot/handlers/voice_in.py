"""🎙️ VOCAUX REÇUS — « je veux pouvoir envoyer des audio au bot pour mes remarques et même
pour parler à l'IA ».

Le chemin, en clair :
  1. tu envoies un message vocal (ou un fichier audio court) ;
  2. le bot vérifie AVANT tout calcul que la machine peut le faire (durée, poids, verrou) —
     et s'il refuse, il dit pourquoi et quoi faire, jamais un silence ;
  3. la transcription est LOCALE (bot/transcribe.py, faster-whisper) : rien ne part chez un
     tiers pour convertir ta voix en texte ;
  4. tu VOIS ce qui a été compris et tu choisis : enregistrer comme remarque, envoyer à l'IA,
     ou annuler. Rien n'est enregistré avant ton clic.
  5. si tu confirmes « remarque », le texte suit EXACTEMENT le chemin d'une remarque écrite
     (`handlers.remarks.save_remark`) ; si tu confirmes « IA », il suit exactement le chemin
     d'un message de /chat (`handlers.chat._run_ai`), sans rien changer à sa logique.
"""
from __future__ import annotations

import logging
import os
import tempfile

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from .. import keyboards, texts
from ..transcribe import ECHEC, MSG_ECHEC, Result, hms, transcriber
from .chat import Chat, _run_ai
from .common import safe_edit
from .remarks import Remark, save_remark

log = logging.getLogger("omni.voice_in")

router = Router()


class VoiceIn(StatesGroup):
    """Une seule étape : tu confirmes (ou pas) ce que j'ai compris."""
    confirm = State()


WAIT = (
    "🎧 <b>Je t'écoute…</b>\n"
    "\n"
    "Transcription sur la machine (2 cœurs) : compte à peu près la durée du vocal. "
    "Je te montre le texte avant d'enregistrer quoi que ce soit."
)

BUSY = (
    "🎙️ <b>Une saisie est déjà en cours.</b>\n"
    "\n"
    "Tu es en train de renseigner quelque chose (risque, stop, confirmation…). Je ne veux pas "
    "l'écraser avec un vocal sans te prévenir.\n"
    "\n"
    "Termine-la ou annule-la, puis renvoie ton message vocal."
)


def _confirm_kb(mode: str) -> object:
    """Remarque d'abord, IA d'abord — selon d'où tu viens ; les deux restent proposés."""
    b = InlineKeyboardBuilder()
    if mode == "chat":
        b.button(text="💬 Envoyer à l'IA", callback_data="vx:ai")
        b.button(text="📝 En faire une remarque", callback_data="vx:save")
    else:
        b.button(text="✅ Enregistrer la remarque", callback_data="vx:save")
        b.button(text="💬 Envoyer plutôt à l'IA", callback_data="vx:ai")
    b.button(text="🚫 Annuler", callback_data="vx:drop")
    b.adjust(1)
    return b.as_markup()


def confirm_text(texte: str, mode: str, duration_s=0) -> str:
    """Ce que j'ai compris, mot pour mot, avant tout enregistrement."""
    quand = f" ({hms(duration_s)})" if duration_s else ""
    suite = ("Je l'envoie à l'IA ?" if mode == "chat"
             else "Je l'enregistre comme remarque ?")
    return (
        "🎙️ <b>Voici ce que j'ai compris</b>" + texts.esc(quand) + " :\n"
        "\n"
        f"<blockquote>{texts.esc(texte)}</blockquote>\n"
        "\n"
        f"{suite} Rien n'est encore enregistré — tu peux annuler."
    )


async def _mode_from_state(state: FSMContext) -> str:
    """D'où vient l'utilisateur : « chat », « remark » (défaut), ou « busy ».

    « busy » = une saisie en cours ailleurs (risque, SL, confirmation d'arrêt…). On refuse
    plutôt que d'écraser silencieusement ce qu'il était en train de faire.
    """
    current = await state.get_state()
    if current == Chat.active.state:
        return "chat"
    if current in (None, Remark.texte.state, VoiceIn.confirm.state):
        return "remark"
    return "busy"


@router.message(F.voice | F.audio)
async def on_voice(message: Message, state: FSMContext) -> None:
    media = message.voice or message.audio
    duration = getattr(media, "duration", 0) or 0
    size = getattr(media, "file_size", 0) or 0

    verdict = transcriber.check(duration, size, has_audio=media is not None)
    if not verdict.ok:
        await message.answer(verdict.message, reply_markup=keyboards.back_menu())
        return

    mode = await _mode_from_state(state)
    if mode == "busy":
        await message.answer(BUSY, reply_markup=keyboards.back_menu())
        return

    notice = await message.answer(WAIT)

    tmp_path = ""
    try:
        suffix = ".oga" if message.voice else ".audio"
        fd, tmp_path = tempfile.mkstemp(prefix="omni_voice_", suffix=suffix)
        os.close(fd)
        await message.bot.download(media.file_id, destination=tmp_path)
        result = await transcriber.run(tmp_path, duration, size)
    except Exception as exc:                 # noqa: BLE001 — un vocal raté ne casse rien
        log.warning("vocal non transcrit (%s): %s", type(exc).__name__, exc)
        result = Result(False, ECHEC, "", MSG_ECHEC)
    finally:
        if tmp_path:
            try:
                os.remove(tmp_path)          # l'audio ne traîne jamais sur le disque
            except OSError:
                pass

    try:
        await notice.delete()
    except Exception:                        # noqa: BLE001 — cosmétique, jamais bloquant
        pass

    if not result.ok:
        await message.answer(result.message, reply_markup=keyboards.back_menu())
        return

    await state.set_state(VoiceIn.confirm)
    await state.update_data(vx_texte=result.texte, vx_mode=mode)
    await message.answer(confirm_text(result.texte, mode, duration),
                         reply_markup=_confirm_kb(mode))


# --- Confirmation ---------------------------------------------------------------------------

async def _pop(state: FSMContext) -> str:
    data = await state.get_data()
    texte = str(data.get("vx_texte") or "")
    await state.update_data(vx_texte=None, vx_mode=None)
    return texte


def _as_user_message(cq: CallbackQuery):
    """Le message porteur, vu comme émanant de l'UTILISATEUR (et non du bot).

    Sans ça, l'historique de conversation serait attribué au bot. Si la copie échoue, on le
    dit en dégradant : la réponse part quand même, mais elle n'est pas mémorisée.
    """
    try:
        copy = cq.message.model_copy(update={"from_user": cq.from_user})
        rebind = getattr(copy, "as_", None)
        if callable(rebind):
            copy = rebind(cq.bot)
        _ = copy.bot                          # lève si l'objet n'est plus lié au bot
        return copy, True
    except Exception as exc:                  # noqa: BLE001
        log.warning("copie du message impossible (%s): %s", type(exc).__name__, exc)
        return cq.message, False


@router.callback_query(F.data == "vx:save")
async def cb_save(cq: CallbackQuery, state: FSMContext) -> None:
    texte = await _pop(state)
    await state.clear()
    if not texte:
        await safe_edit(cq, "⌛ Cette transcription n'est plus en mémoire — renvoie ton vocal.",
                        keyboards.back_menu())
        await cq.answer()
        return
    await cq.answer("Enregistrement…")
    # EXACTEMENT le chemin d'une remarque écrite (mêmes contrôles, même fichier, même réponse).
    await save_remark(cq.message, cq.from_user.id, texte)


@router.callback_query(F.data == "vx:ai")
async def cb_ai(cq: CallbackQuery, state: FSMContext) -> None:
    texte = await _pop(state)
    if not texte:
        await state.clear()
        await safe_edit(cq, "⌛ Cette transcription n'est plus en mémoire — renvoie ton vocal.",
                        keyboards.back_menu())
        await cq.answer()
        return
    await cq.answer("J'envoie à l'IA…")
    await state.set_state(Chat.active)
    message, mine = _as_user_message(cq)
    # Même logique que /chat : on ne change rien à `_run_ai`.
    await _run_ai(message, texte, remember=mine)


@router.callback_query(F.data == "vx:drop")
async def cb_drop(cq: CallbackQuery, state: FSMContext) -> None:
    await _pop(state)
    await state.clear()
    await safe_edit(cq, "🚫 Vocal ignoré — <b>rien n'a été enregistré</b>.",
                    keyboards.back_menu())
    await cq.answer("Annulé")
