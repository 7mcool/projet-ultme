"""MAINTIEN DU FEED (30/07) — « absence de donnée ≠ invalidation ».

Contexte mesuré : 138 `ZONE_CANCEL_ABSENT` sur ~707 poses. Cause : `process_symbol` sort AVANT
`write_feeds` (marché fermé, bougies STALE, historique court, aucun horizon, exception) ; le POI reste
figé, l'EA périme chaque ligne au-delà de `ZoneFeedMaxAgeMinutes` (15 min) et annule l'ordre en
attente. Ces tests verrouillent le comportement du maintien ET ses bornes.
"""
from __future__ import annotations

import time

from orderflow.strategy import feeds as feeds_mod

LINE = ("setup_id=ZL:H1:7BCFDD85|side=buy|dir=long|entry=6253.37|sl=6224.99|tp=6281.75"
        "|risk_pct=0.42|armed=1|tf=H1|confirm=price_action|score=0.62|pd=discount|swept=0"
        "|order_kind=limit|trigger=0.0|block=|block_soft=|q100=61|stars=2|twin="
        "|generated=1785376926000|expiry=1785406926000")


def _write(tmp_path, content: str) -> str:
    p = tmp_path / "POI_STOXX50m.txt"
    p.write_text(content, encoding="utf-8", newline="\n")
    return str(p)


def _reset(symbol: str = "STOXX50m") -> None:
    feeds_mod._hold_since.pop(symbol, None)
    feeds_mod._last_poi_write.pop(symbol, None)


def test_maintien_rafraichit_generated_et_rien_d_autre(tmp_path):
    """Le cœur : `generated=` avance, TOUT le reste est intact (aucun plan inventé ni modifié)."""
    _reset()
    path = _write(tmp_path, LINE + "\n")
    avant = time.time() * 1000

    assert feeds_mod.hold_feed(str(tmp_path), "STOXX50m") == "maintenu"

    apres = open(path, encoding="utf-8").read().strip()
    champs_avant = dict(p.split("=", 1) for p in LINE.split("|"))
    champs_apres = dict(p.split("=", 1) for p in apres.split("|"))
    # `generated` a avancé…
    assert int(champs_apres["generated"]) >= avant
    assert int(champs_apres["generated"]) > int(champs_avant["generated"])
    # …et STRICTEMENT rien d'autre n'a bougé — surtout pas expiry/entry/sl/tp.
    for cle in champs_avant:
        if cle != "generated":
            assert champs_apres[cle] == champs_avant[cle], f"champ {cle} modifie par le maintien"


def test_expiry_reste_le_garde_fou(tmp_path):
    """Un setup réellement EXPIRÉ doit mourir : le maintien ne doit pas le ressusciter.

    L'EA invalide toute ligne dont `expiry <= maintenant` (OmniZoneExec.mqh:518). En ne touchant
    jamais `expiry`, le maintien laisse cette mort légitime se produire."""
    _reset()
    perime = LINE.replace("expiry=1785406926000", "expiry=1")
    path = _write(tmp_path, perime + "\n")

    assert feeds_mod.hold_feed(str(tmp_path), "STOXX50m") == "maintenu"

    assert "expiry=1" in open(path, encoding="utf-8").read()


def test_feed_vide_n_est_pas_ressuscite(tmp_path):
    """Une zone retirée par DÉCISION laisse un fichier vide : le maintien ne doit rien réécrire.

    C'est la frontière du correctif : on protège contre le silence technique, jamais contre une
    invalidation réelle (zone mitigée, biais contraire)."""
    _reset()
    path = _write(tmp_path, "")

    assert feeds_mod.hold_feed(str(tmp_path), "STOXX50m") == "vide"

    assert open(path, encoding="utf-8").read() == ""


def test_maintien_borne_dans_le_temps(tmp_path):
    """Marché OUVERT mais aveugle : au-delà de la borne on LÂCHE, l'EA reprend la main.

    Maintenir sans fin ferait vivre un ordre que le cerveau ne surveille plus — pire que l'annuler."""
    _reset()
    _write(tmp_path, LINE + "\n")

    assert feeds_mod.hold_feed(str(tmp_path), "STOXX50m", max_hold_s=1000.0) == "maintenu"
    # On antidate le début du maintien : équivaut à « ça dure depuis trop longtemps ».
    feeds_mod._hold_since["STOXX50m"] = time.time() - 2000.0
    assert feeds_mod.hold_feed(str(tmp_path), "STOXX50m", max_hold_s=1000.0) == "borne"


def test_maintien_non_borne_pour_marche_ferme(tmp_path):
    """Marché fermé : rien ne peut arriver, donc pas de borne (c'est `expiry` qui tranche)."""
    _reset()
    _write(tmp_path, LINE + "\n")
    feeds_mod._hold_since["STOXX50m"] = time.time() - 86_400.0     # fermé depuis 24 h

    assert feeds_mod.hold_feed(str(tmp_path), "STOXX50m", max_hold_s=float("inf")) == "maintenu"


def test_un_vrai_recalcul_remet_le_compteur_a_zero(tmp_path):
    """Après un cycle normal (write_feeds), le maintien précédent ne doit plus compter."""
    _reset()
    _write(tmp_path, LINE + "\n")
    feeds_mod.hold_feed(str(tmp_path), "STOXX50m")
    assert "STOXX50m" in feeds_mod._hold_since

    class _B:
        d1 = "up"; h4 = "up"; direction = "long"; veto = False; note = ""
    feeds_mod.write_feeds(str(tmp_path), "STOXX50m", _B(), [], 1785406926000)

    assert "STOXX50m" not in feeds_mod._hold_since


def test_ligne_sans_generated_reste_intacte(tmp_path):
    """Robustesse : une ligne inattendue ne doit pas être corrompue par le maintien."""
    _reset()
    bizarre = "setup_id=ZL:H1:DEADBEEF|entry=1.0|sl=0.9"
    path = _write(tmp_path, bizarre + "\n")

    assert feeds_mod.hold_feed(str(tmp_path), "STOXX50m") == "maintenu"

    assert open(path, encoding="utf-8").read().strip() == bizarre
