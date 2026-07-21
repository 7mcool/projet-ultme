"""🎙️ Transcription locale : décision pure, verrou, moteur INJECTÉ, chemin remarque complet.

Tests PURS : `bot.transcribe` n'importe ni aiogram ni faster_whisper (import tardif), donc
aucun modèle n'est téléchargé et rien n'est décodé — le moteur est un faux qui rend du texte.
"""
import asyncio
import json
import threading

import pytest

from bot import remarks, transcribe

UID = 8641117832


# ---------------------------------------------------------------- faux moteurs (injectés)

class FauxMoteur:
    """Rend un texte fixe ; compte les chargements pour vérifier le cycle de vie."""

    charges = 0

    def __init__(self, texte="voici ma remarque dictée", delai=0.0):
        self.texte = texte
        self.delai = delai
        self.appels = 0
        self.ferme = False
        FauxMoteur.charges += 1

    def transcribe(self, path, *, language=None):
        self.appels += 1
        if self.delai:
            threading.Event().wait(self.delai)
        return self.texte

    def close(self):
        self.ferme = True


class MoteurQuiCasse:
    def transcribe(self, path, *, language=None):
        raise RuntimeError("modèle introuvable")


def _t(**kw):
    """Transcripteur de test : bornes explicites, jamais celles du .env."""
    base = dict(max_seconds=120, max_bytes=20 * 1024 * 1024, idle_release_s=600, enabled=True)
    base.update(kw)
    return transcribe.Transcriber(**base)


# ---------------------------------------------------------------- décision (fonction pure)

def test_audio_normal_est_accepte():
    v = transcribe.check(35, 250_000, max_seconds=120, max_bytes=10_000_000)
    assert v.ok is True and v.raison == transcribe.OK and v.message == ""


def test_audio_trop_long_est_refuse_avec_un_message_utile():
    v = transcribe.check(190, 400_000, max_seconds=120, max_bytes=10_000_000)
    assert v.ok is False and v.raison == transcribe.TROP_LONG
    assert v.message                                    # JAMAIS un silence
    assert "3 min 10 s" in v.message                    # la durée réelle est dite
    assert "2 min 00 s" in v.message                    # et la limite aussi
    assert "/remarque" in v.message                     # et une porte de sortie


def test_audio_trop_lourd_est_refuse():
    v = transcribe.check(10, 30 * 1024 * 1024, max_seconds=120, max_bytes=20 * 1024 * 1024)
    assert v.ok is False and v.raison == transcribe.TROP_LOURD
    assert "30.0 Mo" in v.message and "20.0 Mo" in v.message


def test_occupe_est_refuse_sans_faire_attendre():
    v = transcribe.check(10, 1000, max_seconds=120, max_bytes=10_000_000, busy=True)
    assert v.ok is False and v.raison == transcribe.OCCUPE
    assert "déjà en cours" in v.message


def test_desactive_et_sans_audio_disent_quoi_faire():
    off = transcribe.check(10, 1000, enabled=False)
    assert off.raison == transcribe.DESACTIVE and "/remarque" in off.message
    vide = transcribe.check(0, 0, has_audio=False)
    assert vide.raison == transcribe.SANS_AUDIO and vide.message


def test_duree_inconnue_ne_bloque_pas():
    assert transcribe.check(0, 1000, max_seconds=120, max_bytes=10_000_000).ok is True
    assert transcribe.check(None, None, max_seconds=120, max_bytes=10_000_000).ok is True


def test_hms_et_mb_sont_lisibles():
    assert transcribe.hms(45) == "45 s"
    assert transcribe.hms(125) == "2 min 05 s"
    assert transcribe.hms("bof") == "durée inconnue"
    assert transcribe.mb(1024 * 1024) == "1.0 Mo"


# ---------------------------------------------------------------- transcription (moteur injecté)

def test_transcription_rend_le_texte_du_moteur():
    moteur = FauxMoteur("aère le message de signal")
    t = _t(engine_factory=lambda: moteur)
    res = asyncio.run(t.run("/tmp/faux.oga", 12, 5000))
    assert res.ok is True and res.raison == transcribe.OK
    assert res.texte == "aère le message de signal"
    assert moteur.appels == 1


def test_transcription_trop_longue_ne_charge_meme_pas_le_moteur():
    charges = []
    t = _t(max_seconds=60, engine_factory=lambda: charges.append(1) or FauxMoteur())
    res = asyncio.run(t.run("/tmp/faux.oga", 300, 5000))
    assert res.ok is False and res.raison == transcribe.TROP_LONG
    assert res.texte == "" and res.message
    assert charges == []                        # la machine n'a rien calculé du tout
    assert t.loaded is False


def test_echec_du_moteur_donne_un_message_clair_pas_une_exception():
    t = _t(engine_factory=MoteurQuiCasse)
    res = asyncio.run(t.run("/tmp/faux.oga", 12, 5000))
    assert res.ok is False and res.raison == transcribe.ECHEC
    assert res.texte == "" and "Transcription impossible" in res.message
    assert t.busy is False                      # le verrou est bien rendu


def test_moteur_absent_ne_casse_pas_le_bot():
    def factory():
        raise ImportError("faster_whisper non installé")

    res = asyncio.run(_t(engine_factory=factory).run("/tmp/faux.oga", 5, 100))
    assert res.ok is False and res.raison == transcribe.ECHEC and res.message


def test_transcription_vide_le_dit_au_lieu_d_inventer():
    res = asyncio.run(_t(engine_factory=lambda: FauxMoteur("   ")).run("/tmp/f.oga", 5, 100))
    assert res.ok is False and res.raison == transcribe.VIDE
    assert res.texte == "" and "rien compris" in res.message


def test_texte_transcrit_est_borne_et_normalise():
    moteur = FauxMoteur("  ligne1\r\n  ligne2  ")
    res = asyncio.run(_t(engine_factory=lambda: moteur).run("/tmp/f.oga", 5, 100))
    assert res.texte == "ligne1\nligne2"
    long = asyncio.run(_t(engine_factory=lambda: FauxMoteur("x" * 5000)).run("/tmp/f.oga", 5, 1))
    assert len(long.texte) == transcribe.MAX_TEXT_LEN + 1 and long.texte.endswith("…")


# ---------------------------------------------------------------- verrou : UNE à la fois

def test_verrou_deux_appels_simultanes_un_seul_transcrit():
    """Deux vocaux en même temps : le second est REFUSÉ avec un message, pas mis en attente."""
    en_cours = threading.Event()
    liberer = threading.Event()

    class Lent:
        def transcribe(self, path, *, language=None):
            en_cours.set()
            liberer.wait(5)
            return "premier vocal"

    t = _t(engine_factory=Lent)

    async def scenario():
        premier = asyncio.create_task(t.run("/tmp/a.oga", 10, 100))
        await asyncio.to_thread(en_cours.wait, 5)      # le moteur tourne vraiment
        second = await t.run("/tmp/b.oga", 10, 100)     # arrive pendant
        liberer.set()
        return await premier, second

    premier, second = asyncio.run(scenario())
    assert premier.ok is True and premier.texte == "premier vocal"
    assert second.ok is False and second.raison == transcribe.OCCUPE
    assert "une à la fois" in second.message.lower() or "UNE à la fois" in second.message


def test_le_verrou_est_rendu_apres_chaque_transcription():
    t = _t(engine_factory=lambda: FauxMoteur("ok"))
    assert t.busy is False
    assert asyncio.run(t.run("/tmp/a.oga", 5, 100)).ok is True
    assert t.busy is False
    assert asyncio.run(t.run("/tmp/b.oga", 5, 100)).ok is True   # réutilisable tout de suite


# ---------------------------------------------------------------- cycle de vie du modèle

def test_modele_charge_a_la_demande_puis_reutilise():
    FauxMoteur.charges = 0
    t = _t(engine_factory=FauxMoteur)
    assert t.loaded is False                     # rien en RAM tant qu'aucun vocal n'arrive
    asyncio.run(t.run("/tmp/a.oga", 5, 100))
    assert t.loaded is True and FauxMoteur.charges == 1
    asyncio.run(t.run("/tmp/b.oga", 5, 100))
    assert FauxMoteur.charges == 1               # pas rechargé à chaque vocal


def test_modele_relache_apres_inactivite_et_recharge_ensuite():
    FauxMoteur.charges = 0
    horloge = {"t": 1000.0}
    t = _t(engine_factory=FauxMoteur, idle_release_s=300, clock=lambda: horloge["t"])
    asyncio.run(t.run("/tmp/a.oga", 5, 100))
    assert t.loaded is True

    horloge["t"] += 100
    assert t.release_if_idle() is False           # trop tôt : on garde
    assert t.loaded is True

    horloge["t"] += 500
    assert t.release_if_idle() is True            # RAM rendue
    assert t.loaded is False
    assert t.release_if_idle() is False           # rien à relâcher deux fois

    asyncio.run(t.run("/tmp/b.oga", 5, 100))
    assert FauxMoteur.charges == 2                # rechargé quand on en a besoin


def test_modele_jamais_relache_pendant_une_transcription():
    en_cours = threading.Event()
    liberer = threading.Event()

    class Lent:
        def transcribe(self, path, *, language=None):
            en_cours.set()
            liberer.wait(5)
            return "texte"

        def close(self):
            raise AssertionError("relâché en pleine transcription !")

    t = _t(engine_factory=Lent, idle_release_s=0)

    async def scenario():
        tache = asyncio.create_task(t.run("/tmp/a.oga", 10, 100))
        await asyncio.to_thread(en_cours.wait, 5)
        libere = t.release_if_idle(now=10 ** 9)
        liberer.set()
        return libere, await tache

    libere, res = asyncio.run(scenario())
    assert libere is False and res.ok is True


def test_shutdown_ferme_le_moteur():
    moteur = FauxMoteur("ok")
    t = _t(engine_factory=lambda: moteur)
    asyncio.run(t.run("/tmp/a.oga", 5, 100))
    t.shutdown()
    assert t.loaded is False and moteur.ferme is True


# ---------------------------------------------------------------- chemin remarque complet

def test_vocal_transcrit_suit_le_chemin_exact_d_une_remarque_ecrite(tmp_path, monkeypatch):
    """Dicté ou tapé : MÊME fichier, MÊME format de ligne, MÊME statut de départ."""
    monkeypatch.setattr(remarks.settings, "mt5_cmd_dir", str(tmp_path))
    dicte = asyncio.run(_t(engine_factory=lambda: FauxMoteur("le bouton est trop petit"))
                        .run("/tmp/a.oga", 8, 3000))
    assert dicte.ok is True

    assert remarks.record(UID, dicte.texte, ts=1784560000) is True     # ce que fait le handler
    assert remarks.record(UID, "le bouton est trop petit", ts=1784560000) is True   # à la main

    lignes = [l for l in (tmp_path / remarks.FILENAME).read_text(encoding="utf-8").splitlines()
              if l.strip()]
    assert lignes[0] == lignes[1]                       # rigoureusement identiques
    ligne = json.loads(lignes[0])
    assert list(ligne) == ["ts", "uid", "texte", "statut"]
    assert ligne["texte"] == "le bouton est trop petit"
    assert ligne["statut"] == remarks.STATUT_NOUVELLE


def test_vocal_refuse_n_ecrit_rien(tmp_path, monkeypatch):
    monkeypatch.setattr(remarks.settings, "mt5_cmd_dir", str(tmp_path))
    res = asyncio.run(_t(max_seconds=60, engine_factory=FauxMoteur).run("/tmp/a.oga", 400, 10))
    assert res.ok is False
    if res.texte:
        pytest.fail("un vocal refusé ne doit produire aucun texte")
    assert not (tmp_path / remarks.FILENAME).exists()   # rien n'a été enregistré


def test_transcripteur_desactive_repond_sans_calculer():
    t = _t(enabled=False, engine_factory=MoteurQuiCasse)
    res = asyncio.run(t.run("/tmp/a.oga", 5, 100))
    assert res.ok is False and res.raison == transcribe.DESACTIVE and res.message
