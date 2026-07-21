"""🎙️ TRANSCRIPTION LOCALE des messages vocaux (demande utilisateur : « je veux pouvoir
envoyer des audio au bot pour mes remarques et même pour parler à l'IA »).

Ce que ça fait, honnêtement
--------------------------
Le vocal reçu par Telegram est transcrit **sur la machine**, avec `faster-whisper` en modèle
léger (`base`, quantifié `int8`). Rien ne part chez un tiers pour la transcription.

Contraintes MACHINE (VPS mesuré : 2 cœurs, ~3 Go de RAM libre, 18 Go de disque, PAS de
binaire `ffmpeg` installé) — les garde-fous d'ici en découlent directement :

- **Pas besoin de `ffmpeg`** : VÉRIFIÉ. `faster-whisper` décode l'audio via `av` (PyAV), et les
  roues PyAV embarquent leur propre FFmpeg (avcodec/avformat/avutil/swresample + libopus).
  Contrôle fait sur roue PyAV 18.0.0 : round-trip OGG/Opus encodé puis décodé sans aucun
  binaire externe, `opus DECODER OK`. Le format des vocaux Telegram (OGG/Opus) passe donc.
- **Durée bornée** (`max_seconds`, 120 s par défaut) : au-delà on REFUSE, avec un message qui
  dit pourquoi et quoi faire — jamais un silence.
- **Une transcription à la fois** (verrou non bloquant) : 2 cœurs ne font pas deux Whisper.
  Le deuxième demandeur reçoit un message clair, il n'attend pas dans le vide.
- **Modèle chargé à la demande** et **relâché après inactivité** (`idle_release_s`) : la RAM
  n'est prise que pendant l'usage réel.
- **Modèle mis en cache dans `data/`** (volume persistant `./data:/app/data`) : téléchargé UNE
  fois, jamais re-téléchargé au redémarrage. Taille réelle du modèle `base` : **145,2 Mo**
  (`model.bin`) + 2,2 Mo de tokenizer ≈ **148 Mo** sur disque (`small` = 486 Mo, `tiny` = 78 Mo).

Ce module est PUR côté logique : aucun import aiogram, et `faster_whisper` n'est importé que
si on transcrit vraiment. La décision (accepter / refuser) est une fonction testable seule, et
le moteur est INJECTABLE — les tests tournent sans le modèle.
"""
from __future__ import annotations

import asyncio
import logging
import os
import threading
import time
from dataclasses import dataclass

from .config import settings

log = logging.getLogger("omni.transcribe")

# --- Raisons (codes stables, utilisés par les tests et les logs) ---------------------------
OK = "OK"
DESACTIVE = "DESACTIVE"
SANS_AUDIO = "SANS_AUDIO"
TROP_LONG = "TROP_LONG"
TROP_LOURD = "TROP_LOURD"
OCCUPE = "OCCUPE"
VIDE = "VIDE"
ECHEC = "ECHEC"

# --- Bornes par défaut (surchargeables par .env, cf. config.Settings) -----------------------
DEFAULT_MAX_SECONDS = 120
DEFAULT_MAX_MB = 20.0                 # Telegram ne laisse de toute façon pas télécharger plus
DEFAULT_IDLE_RELEASE_S = 600          # 10 min sans vocal → on rend la RAM
MAX_TEXT_LEN = 2000                   # même borne qu'une remarque écrite (remarks.MAX_LEN)


def hms(seconds) -> str:
    """Durée lisible : « 45 s », « 2 min 05 s »."""
    try:
        s = int(round(float(seconds)))
    except (TypeError, ValueError):
        return "durée inconnue"
    if s < 0:
        s = 0
    if s < 60:
        return f"{s} s"
    return f"{s // 60} min {s % 60:02d} s"


def mb(size_bytes) -> str:
    try:
        return f"{float(size_bytes) / (1024 * 1024):.1f} Mo"
    except (TypeError, ValueError):
        return "taille inconnue"


def clean_text(raw) -> str:
    """Texte transcrit normalisé (mêmes règles qu'une remarque écrite : une seule forme)."""
    if raw is None:
        return ""
    text = str(raw).replace("\r\n", "\n").replace("\r", "\n").strip()
    text = "\n".join(line.strip() for line in text.split("\n")).strip()
    if len(text) > MAX_TEXT_LEN:
        text = text[:MAX_TEXT_LEN].rstrip() + "…"
    return text


# ---------------------------------------------------------------------------
# Décision : accepter ou refuser CET audio (fonction pure, testable seule)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Verdict:
    """Réponse de la porte d'entrée : `ok`, un code `raison`, et la phrase à envoyer."""
    ok: bool
    raison: str
    message: str


def check(duration_s, size_bytes=0, *, max_seconds: int = DEFAULT_MAX_SECONDS,
          max_bytes: int = int(DEFAULT_MAX_MB * 1024 * 1024), busy: bool = False,
          enabled: bool = True, has_audio: bool = True) -> Verdict:
    """Dit si cet audio est transcriptible ICI, et sinon POURQUOI, en français utile.

    Fonction PURE : aucun accès disque, aucun modèle. C'est elle qui protège la machine
    modeste — la transcription ne démarre jamais sans être passée par là.
    """
    if not enabled:
        return Verdict(False, DESACTIVE, (
            "🎙️ <b>Vocaux désactivés.</b>\n"
            "\n"
            "La transcription locale est coupée sur cette machine (réglage "
            "<code>VOICE_INPUT_ENABLED</code>).\n"
            "\n"
            "Écris ta remarque avec <code>/remarque</code> — elle suit exactement le même chemin."
        ))
    if not has_audio:
        return Verdict(False, SANS_AUDIO, (
            "🎙️ Je n'ai pas trouvé d'audio dans ce message.\n"
            "\n"
            "Envoie un message vocal (le micro de Telegram) ou un fichier audio court."
        ))

    try:
        duration = float(duration_s or 0)
    except (TypeError, ValueError):
        duration = 0.0
    try:
        size = float(size_bytes or 0)
    except (TypeError, ValueError):
        size = 0.0

    limit_s = max(1, int(max_seconds or DEFAULT_MAX_SECONDS))
    if duration > limit_s:
        return Verdict(False, TROP_LONG, (
            f"🎙️ <b>Vocal trop long</b> — {hms(duration)} pour une limite de {hms(limit_s)}.\n"
            "\n"
            "Ce n'est pas un caprice : la machine a 2 cœurs et transcrit à peu près en temps "
            "réel. Au-delà, tu attendrais très longtemps sans savoir où ça en est.\n"
            "\n"
            "Refais-le en plusieurs vocaux courts, ou écris-le avec <code>/remarque</code>."
        ))

    limit_b = max(1, int(max_bytes or 1))
    if size > limit_b:
        return Verdict(False, TROP_LOURD, (
            f"🎙️ <b>Fichier audio trop lourd</b> — {mb(size)} pour une limite de {mb(limit_b)}.\n"
            "\n"
            "Envoie plutôt un message vocal (il est compressé), ou un extrait plus court."
        ))

    if busy:
        return Verdict(False, OCCUPE, (
            "🎙️ <b>Une transcription est déjà en cours.</b>\n"
            "\n"
            "La machine n'en fait qu'UNE à la fois (2 cœurs) — je préfère te le dire plutôt "
            "que de tout ralentir.\n"
            "\n"
            "Réessaie dans quelques secondes : ton vocal n'est pas perdu, il est encore dans "
            "la conversation."
        ))

    return Verdict(True, OK, "")


# ---------------------------------------------------------------------------
# Résultat d'une transcription
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Result:
    ok: bool
    raison: str
    texte: str
    message: str          # ce qu'on envoie à l'utilisateur quand ok=False (jamais vide alors)


MSG_ECHEC = (
    "🎙️ <b>Transcription impossible.</b>\n"
    "\n"
    "Je n'ai pas réussi à lire cet audio (format inattendu, ou le moteur n'a pas pu se "
    "charger). Je te le dis franchement plutôt que d'inventer un texte.\n"
    "\n"
    "Réessaie avec un message vocal, ou écris-le avec <code>/remarque</code>."
)

MSG_VIDE = (
    "🎙️ <b>Je n'ai rien compris d'exploitable</b> dans ce vocal (silence, bruit, ou trop bas).\n"
    "\n"
    "Rapproche-toi du micro et refais-le — ou écris-le avec <code>/remarque</code>."
)


# ---------------------------------------------------------------------------
# Moteur faster-whisper (chargé À LA DEMANDE, relâché après inactivité)
# ---------------------------------------------------------------------------

class WhisperEngine:
    """Enveloppe minimale autour de `faster_whisper.WhisperModel`.

    L'import de `faster_whisper` est fait ICI, au premier usage : le bot démarre même si la
    dépendance n'est pas installée (on répond alors « transcription impossible », pas un crash).
    """

    def __init__(self, model_size: str = "base", *, device: str = "cpu",
                 compute_type: str = "int8", cache_dir: str = "data/models",
                 cpu_threads: int = 1, beam_size: int = 1) -> None:
        self.model_size = str(model_size or "base")
        self.device = str(device or "cpu")
        self.compute_type = str(compute_type or "int8")
        self.cache_dir = str(cache_dir or "data/models")
        self.cpu_threads = max(1, int(cpu_threads or 1))
        self.beam_size = max(1, int(beam_size or 1))
        self._model = None

    def load(self):
        """Charge le modèle (télécharge UNE fois dans `cache_dir`, volume persistant)."""
        if self._model is None:
            from faster_whisper import WhisperModel      # import tardif : jamais au démarrage

            os.makedirs(self.cache_dir, exist_ok=True)
            log.info("chargement du modèle Whisper %s (%s, %s) depuis %s",
                     self.model_size, self.device, self.compute_type, self.cache_dir)
            self._model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type=self.compute_type,
                download_root=self.cache_dir,
                cpu_threads=self.cpu_threads,
            )
        return self._model

    def transcribe(self, path: str, *, language: str | None = "fr") -> str:
        model = self.load()
        segments, _info = model.transcribe(
            path,
            language=language or None,
            beam_size=self.beam_size,          # 1 = greedy : le moins cher pour 2 cœurs
            vad_filter=True,                   # coupe les silences → moins de calcul
        )
        return " ".join((seg.text or "").strip() for seg in segments).strip()

    def close(self) -> None:
        self._model = None


def default_engine_factory() -> WhisperEngine:
    """Le moteur tel que la configuration du bot le demande (surchargable par .env)."""
    return WhisperEngine(
        getattr(settings, "stt_model", "base"),
        device=getattr(settings, "stt_device", "cpu"),
        compute_type=getattr(settings, "stt_compute_type", "int8"),
        cache_dir=getattr(settings, "stt_cache_dir", "data/models"),
        cpu_threads=getattr(settings, "stt_cpu_threads", 1),
    )


# ---------------------------------------------------------------------------
# Le transcripteur : verrou, chargement paresseux, libération après inactivité
# ---------------------------------------------------------------------------

class Transcriber:
    """UNE transcription à la fois, modèle chargé à la demande et relâché quand ça dort.

    `engine_factory` est INJECTABLE : les tests passent un faux moteur et n'ont besoin ni du
    modèle, ni de `faster_whisper`, ni d'un vrai fichier audio.
    """

    def __init__(self, engine_factory=None, *, max_seconds: int | None = None,
                 max_bytes: int | None = None, idle_release_s: int | None = None,
                 language: str | None = None, enabled: bool | None = None,
                 clock=time.monotonic) -> None:
        self._factory = engine_factory or default_engine_factory
        self.max_seconds = int(max_seconds if max_seconds is not None
                               else getattr(settings, "voice_input_max_seconds",
                                            DEFAULT_MAX_SECONDS))
        if max_bytes is not None:
            self.max_bytes = int(max_bytes)
        else:
            self.max_bytes = int(float(getattr(settings, "voice_input_max_mb",
                                               DEFAULT_MAX_MB)) * 1024 * 1024)
        self.idle_release_s = int(idle_release_s if idle_release_s is not None
                                  else getattr(settings, "stt_idle_release_s",
                                               DEFAULT_IDLE_RELEASE_S))
        self.language = language if language is not None else getattr(settings, "stt_language", "fr")
        self.enabled = bool(enabled if enabled is not None
                            else getattr(settings, "voice_input_enabled", True))
        self._clock = clock
        self._guard = threading.Lock()
        self._busy = False
        self._engine = None
        self._last_used = 0.0
        self._timer = None

    # --- état -------------------------------------------------------------------------
    @property
    def busy(self) -> bool:
        with self._guard:
            return self._busy

    @property
    def loaded(self) -> bool:
        with self._guard:
            return self._engine is not None

    def check(self, duration_s, size_bytes=0, *, has_audio: bool = True) -> Verdict:
        """La porte d'entrée, avec les bornes de CE transcripteur."""
        return check(duration_s, size_bytes, max_seconds=self.max_seconds,
                     max_bytes=self.max_bytes, busy=self.busy, enabled=self.enabled,
                     has_audio=has_audio)

    # --- verrou -----------------------------------------------------------------------
    def _claim(self) -> bool:
        """Prend le verrou SANS attendre : False = déjà occupé (on le dira à l'utilisateur)."""
        with self._guard:
            if self._busy:
                return False
            self._busy = True
            return True

    def _unclaim(self) -> None:
        with self._guard:
            self._busy = False
            self._last_used = self._clock()

    # --- cycle de vie du modèle -------------------------------------------------------
    def _get_engine(self):
        with self._guard:
            engine = self._engine
        if engine is None:
            engine = self._factory()
            with self._guard:
                self._engine = engine
        return engine

    def release_if_idle(self, now=None) -> bool:
        """Relâche le modèle s'il dort depuis `idle_release_s`. Rend True s'il a été relâché."""
        with self._guard:
            if self._engine is None or self._busy:
                return False
            moment = self._clock() if now is None else float(now)
            if self._last_used and (moment - self._last_used) < self.idle_release_s:
                return False
            engine = self._engine
            self._engine = None
        closer = getattr(engine, "close", None)
        if callable(closer):
            try:
                closer()
            except Exception as exc:                # noqa: BLE001 — libérer ne casse jamais rien
                log.warning("libération du moteur (%s): %s", type(exc).__name__, exc)
        log.info("modèle Whisper relâché après inactivité (RAM rendue)")
        return True

    def _arm_release(self) -> None:
        """Programme la libération automatique (sans boucle de fond : un simple minuteur)."""
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        if self._timer is not None:
            self._timer.cancel()
        delay = max(5, int(self.idle_release_s))
        self._timer = loop.call_later(delay, self.release_if_idle)

    def shutdown(self) -> None:
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None
        self._last_used = 0.0
        self.release_if_idle(now=0.0)

    # --- transcription ----------------------------------------------------------------
    async def run(self, path: str, duration_s=0, size_bytes=0) -> Result:
        """Transcrit le fichier. Ne lève JAMAIS : tout échec devient un message lisible."""
        verdict = self.check(duration_s, size_bytes)
        if not verdict.ok:
            return Result(False, verdict.raison, "", verdict.message)

        if not self._claim():
            occupe = check(duration_s, size_bytes, max_seconds=self.max_seconds,
                           max_bytes=self.max_bytes, busy=True, enabled=True)
            return Result(False, OCCUPE, "", occupe.message)

        try:
            engine = await asyncio.to_thread(self._get_engine)
            texte = await asyncio.to_thread(engine.transcribe, path, language=self.language)
        except Exception as exc:                    # noqa: BLE001 — un vocal raté ne casse rien
            log.warning("transcription échouée (%s): %s", type(exc).__name__, exc)
            return Result(False, ECHEC, "", MSG_ECHEC)
        finally:
            self._unclaim()
            self._arm_release()

        texte = clean_text(texte)
        if not texte:
            return Result(False, VIDE, "", MSG_VIDE)
        return Result(True, OK, texte, "")


# Instance partagée par les handlers (une machine = un transcripteur = un verrou).
transcriber = Transcriber()
