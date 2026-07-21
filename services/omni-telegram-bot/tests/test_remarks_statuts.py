"""📝 STATUTS INDIVIDUELS — fin du « tri » : une remarque, un statut, une réponse.

Le statut unique TRAITEE a permis de marquer 9 remarques d'un coup sans les traiter. Ces
tests vérifient que ce geste est désormais IMPOSSIBLE par construction, et que /remarques
montre pour chaque remarque sa date, son statut lisible et sa réponse — sans rien inventer.

Tests PURS : `bot.remarks` n'importe pas aiogram, tout passe par tmp_path.
"""
import json

import pytest

from bot import remarks

TS = 1784560000          # 20/07 15:06 UTC → 16:06 en heure locale UTC+1
UID = 8641117832


def _use(tmp_path, monkeypatch):
    monkeypatch.setattr(remarks.settings, "mt5_cmd_dir", str(tmp_path))


def _raw_lines(tmp_path):
    return [l for l in (tmp_path / remarks.FILENAME).read_text(encoding="utf-8").splitlines()
            if l.strip()]


def _rows(tmp_path):
    return [json.loads(l) for l in _raw_lines(tmp_path)]


def _seed(tmp_path, monkeypatch, n=3):
    """n remarques écrites ; rend {texte: identifiant stable}."""
    _use(tmp_path, monkeypatch)
    for i in range(n):
        remarks.record(UID, f"remarque {i}", ts=TS + i)
    return {r["texte"]: r["rid"] for r in remarks.load()}


# ------------------------------------------------------------------ le jeu de statuts

def test_les_six_statuts_du_contrat_existent():
    assert remarks.STATUTS == ("NOUVELLE", "EN COURS", "CORRIGEE", "EXPLIQUEE",
                               "REFUSEE", "EN MESURE")
    for st in remarks.STATUTS:
        assert st in remarks.STATUT_FR


def test_traitee_n_est_plus_un_statut_ecrivable():
    """C'est LUI qui a permis de marquer 9 remarques d'un coup : plus jamais écrit."""
    assert remarks.STATUT_LEGACY_TRAITEE not in remarks.STATUTS
    assert remarks.STATUT_LEGACY_TRAITEE in remarks.STATUTS_CONNUS      # mais toujours LISIBLE


def test_identifiant_est_stable_et_distinct():
    a = remarks.make_rid(TS, UID, "aère les signaux")
    assert a == remarks.make_rid(TS, UID, "aère les signaux")           # même ligne, même id
    assert a != remarks.make_rid(TS, UID, "autre texte")
    assert a != remarks.make_rid(TS + 1, UID, "aère les signaux")
    assert a != remarks.make_rid(TS, 999, "aère les signaux")
    assert len(a) == 8


# ------------------------------------------------------------------ écriture : UNE à la fois

def test_chaque_statut_est_accepte(tmp_path, monkeypatch):
    ids = _seed(tmp_path, monkeypatch, n=len(remarks.STATUTS))
    for i, st in enumerate(remarks.STATUTS):
        ev = remarks.set_statut(ids[f"remarque {i}"], st, f"reponse pour {st}",
                                source="formations/LA_METHODE_FORMATIONS.md")
        assert ev["statut"] == st and ev["reponse"] == f"reponse pour {st}"
    par_texte = {r["texte"]: r for r in remarks.load()}
    for i, st in enumerate(remarks.STATUTS):
        assert par_texte[f"remarque {i}"]["statut"] == st
        assert par_texte[f"remarque {i}"]["reponse"] == f"reponse pour {st}"


def test_statut_inconnu_est_refuse(tmp_path, monkeypatch):
    ids = _seed(tmp_path, monkeypatch, n=1)
    with pytest.raises(ValueError, match="inconnu"):
        remarks.set_statut(ids["remarque 0"], "BIDULE", "une reponse")
    assert remarks.load()[0]["statut"] == remarks.STATUT_NOUVELLE       # rien n'a bougé


def test_statut_traitee_est_explicitement_refuse(tmp_path, monkeypatch):
    ids = _seed(tmp_path, monkeypatch, n=1)
    with pytest.raises(ValueError) as e:
        remarks.set_statut(ids["remarque 0"], "TRAITEE", "j'ai tout trie")
    for mot in ("CORRIGEE", "EXPLIQUEE", "REFUSEE"):
        assert mot in str(e.value)                       # on dit QUOI mettre à la place
    assert remarks.load()[0]["statut"] == remarks.STATUT_NOUVELLE


def test_reponse_vide_est_refusee(tmp_path, monkeypatch):
    ids = _seed(tmp_path, monkeypatch, n=1)
    for vide in ("", "   ", None, "\n\n"):
        with pytest.raises(ValueError, match="obligatoire"):
            remarks.set_statut(ids["remarque 0"], "CORRIGEE", vide)
    ligne = remarks.load()[0]
    assert ligne["statut"] == remarks.STATUT_NOUVELLE and ligne["reponse"] == ""


def test_refus_sans_citation_des_cours_est_refuse(tmp_path, monkeypatch):
    ids = _seed(tmp_path, monkeypatch, n=1)
    with pytest.raises(ValueError, match="citation des cours"):
        remarks.set_statut(ids["remarque 0"], "REFUSEE", "non, ca ne se fait pas")
    ev = remarks.set_statut(ids["remarque 0"], "REFUSEE", "non : le TP reste fixe a 1R",
                            source="formations/LA_METHODE_FORMATIONS.md - TP fixe 1R")
    assert ev["source"].startswith("formations/")
    ligne = remarks.load()[0]
    assert ligne["statut"] == "REFUSEE" and "TP fixe 1R" in ligne["source"]


def test_marquage_groupe_est_impossible_par_construction(tmp_path, monkeypatch):
    """Le geste exact qui a marqué 9 remarques d'un coup doit LEVER, pas passer."""
    ids = _seed(tmp_path, monkeypatch, n=3)
    lot = [ids["remarque 0"], ids["remarque 1"], ids["remarque 2"]]
    for groupe in (lot, tuple(lot), set(lot), {r: 1 for r in lot}):
        with pytest.raises(ValueError, match="une seule remarque"):
            remarks.set_statut(groupe, "CORRIGEE", "tout corrige")
    assert [r["statut"] for r in remarks.load()] == [remarks.STATUT_NOUVELLE] * 3


def test_identifiant_vide_ou_inconnu_est_refuse(tmp_path, monkeypatch):
    _seed(tmp_path, monkeypatch, n=1)
    with pytest.raises(ValueError, match="identifiant"):
        remarks.set_statut("", "CORRIGEE", "reponse")
    with pytest.raises(ValueError, match="introuvable"):
        remarks.set_statut("deadbeef", "CORRIGEE", "reponse")


def test_ecrire_une_remarque_n_altere_pas_les_autres(tmp_path, monkeypatch):
    ids = _seed(tmp_path, monkeypatch, n=3)
    avant = _raw_lines(tmp_path)
    remarks.set_statut(ids["remarque 1"], "EXPLIQUEE", "c'est deja le comportement voulu")

    apres = _raw_lines(tmp_path)
    assert apres[:len(avant)] == avant                   # APPEND strict : rien n'est réécrit
    assert len(apres) == len(avant) + 1

    par_texte = {r["texte"]: r for r in remarks.load()}
    assert par_texte["remarque 1"]["statut"] == "EXPLIQUEE"
    assert par_texte["remarque 0"]["statut"] == remarks.STATUT_NOUVELLE
    assert par_texte["remarque 2"]["statut"] == remarks.STATUT_NOUVELLE
    assert par_texte["remarque 0"]["reponse"] == ""
    assert par_texte["remarque 2"]["reponse"] == ""


def test_dernier_statut_ecrit_fait_foi(tmp_path, monkeypatch):
    ids = _seed(tmp_path, monkeypatch, n=1)
    remarks.set_statut(ids["remarque 0"], "EN COURS", "je regarde", ts=TS + 10)
    remarks.set_statut(ids["remarque 0"], "CORRIGEE", "deploye", ts=TS + 20)
    ligne = remarks.load()[0]
    assert ligne["statut"] == "CORRIGEE" and ligne["reponse"] == "deploye"
    assert ligne["maj_ts"] == TS + 20
    assert len(_raw_lines(tmp_path)) == 3        # l'historique complet reste dans le fichier


def test_evenement_de_statut_a_un_format_stable(tmp_path, monkeypatch):
    ids = _seed(tmp_path, monkeypatch, n=1)
    remarks.set_statut(ids["remarque 0"], "EN MESURE", "parti en shadow", ts=TS + 5)
    event = _rows(tmp_path)[-1]
    assert list(event) == ["ts", "type", "rid", "statut", "reponse", "source"]
    assert event == {"ts": TS + 5, "type": "statut", "rid": ids["remarque 0"],
                     "statut": "EN MESURE", "reponse": "parti en shadow", "source": ""}


def test_evenement_n_est_jamais_pris_pour_une_remarque(tmp_path, monkeypatch):
    ids = _seed(tmp_path, monkeypatch, n=2)
    remarks.set_statut(ids["remarque 0"], "CORRIGEE", "fait")
    assert len(remarks.load()) == 2              # 2 remarques, pas 3


def test_reponse_est_bornee(tmp_path, monkeypatch):
    ids = _seed(tmp_path, monkeypatch, n=1)
    ev = remarks.set_statut(ids["remarque 0"], "CORRIGEE", "y" * (remarks.MAX_REPONSE_LEN + 500))
    assert len(ev["reponse"]) == remarks.MAX_REPONSE_LEN + 1 and ev["reponse"].endswith("…")


def test_statut_reste_lisible_apres_relecture_du_fichier(tmp_path, monkeypatch):
    """Le statut survit au redémarrage : il est dans le fichier, pas en mémoire."""
    ids = _seed(tmp_path, monkeypatch, n=2)
    remarks.set_statut(ids["remarque 0"], "CORRIGEE", "deploye ce matin")
    relu = {r["texte"]: r for r in remarks.load(UID)}
    assert relu["remarque 0"]["statut"] == "CORRIGEE"
    assert relu["remarque 0"]["reponse"] == "deploye ce matin"


# ------------------------------------------------------------------ lecture / rendu

def test_anciennes_lignes_traitee_restent_lisibles_et_signalees(tmp_path, monkeypatch):
    """Les 9 marquées en lot ne sont pas renommées en douce : dites « à re-qualifier »."""
    _use(tmp_path, monkeypatch)
    (tmp_path / remarks.FILENAME).write_text(
        "".join(json.dumps({"ts": TS + i, "uid": UID, "texte": f"vieille {i}",
                            "statut": "TRAITEE"}, ensure_ascii=False) + "\n"
                for i in range(9)),
        encoding="utf-8")
    rows = remarks.load()
    assert len(rows) == 9 and all(r["statut"] == "TRAITEE" for r in rows)
    assert all(r["reponse"] == "" for r in rows)         # aucune réponse inventée
    out = remarks.render_list(rows)
    assert "🗂️ 9 anciennes « traitées »" in out
    assert "re-qualifi" in out                           # on dit ce qui va leur arriver
    assert "✅" not in out                                # surtout pas affichées comme corrigées


def test_render_compte_chaque_statut_sans_rien_inventer(tmp_path, monkeypatch):
    ids = _seed(tmp_path, monkeypatch, n=4)
    remarks.set_statut(ids["remarque 0"], "CORRIGEE", "deploye")
    remarks.set_statut(ids["remarque 1"], "EXPLIQUEE", "deja le comportement voulu")
    remarks.set_statut(ids["remarque 2"], "REFUSEE", "contraire a la methode",
                       source="formations/DEEP_SMC.md")
    rows = remarks.load()

    assert remarks.count_by_statut(rows) == {"NOUVELLE": 1, "CORRIGEE": 1,
                                             "EXPLIQUEE": 1, "REFUSEE": 1}
    out = remarks.render_list(rows)
    for attendu in ("🆕 1 nouvelle", "✅ 1 corrigée", "💬 1 expliquée", "⛔ 1 refusée"):
        assert attendu in out, attendu
    resume = out.split("\n\n")[1]
    assert "en cours" not in resume and "en mesure" not in resume   # aucun statut absent affiché
    assert "🗂️" not in out                                          # aucune ancienne ici
    for reponse in ("deploye", "deja le comportement voulu", "contraire a la methode",
                    "formations/DEEP_SMC.md"):
        assert reponse in out, reponse
    assert "#" + ids["remarque 0"] in out              # l'identifiant est visible et citable


def test_render_montre_date_statut_et_reponse_de_chaque_remarque():
    rows = [
        {"ts": TS, "uid": UID, "texte": "aère les signaux", "statut": "CORRIGEE",
         "rid": "a1b2c3d4", "reponse": "message coupé en deux, déployé", "source": ""},
        {"ts": TS - 60, "uid": UID, "texte": "mets un TP flottant", "statut": "REFUSEE",
         "rid": "e5f6a7b8", "reponse": "non : TP fixe 1R",
         "source": "formations/LA_METHODE_FORMATIONS.md"},
    ]
    out = remarks.render_list(rows)
    assert "20/07 à 16:06" in out and "20/07 à 16:05" in out
    assert "#a1b2c3d4" in out and "#e5f6a7b8" in out
    assert "corrigée" in out and "refusée" in out
    assert "message coupé en deux, déployé" in out and "non : TP fixe 1R" in out
    assert "formations/LA_METHODE_FORMATIONS.md" in out
    assert out.count("\n\n") >= 2                        # aéré : une ligne vide par remarque


def test_render_tronque_la_reponse_sans_la_perdre():
    rows = [{"ts": TS, "uid": UID, "texte": "court", "statut": "CORRIGEE", "rid": "aaaabbbb",
             "reponse": "z" * (remarks.REPONSE_PREVIEW_LEN + 80)}]
    out = remarks.render_list(rows)
    assert "z" * remarks.REPONSE_PREVIEW_LEN in out
    assert "z" * (remarks.REPONSE_PREVIEW_LEN + 1) not in out
    assert "…" in out


def test_render_echappe_la_reponse_de_l_assistant():
    out = remarks.render_list([{"ts": TS, "uid": UID, "texte": "ok", "statut": "EXPLIQUEE",
                                "rid": "aaaabbbb", "reponse": "<script>alert(1)</script>"}])
    assert "<script>" not in out and "&lt;script&gt;" in out


def test_render_n_affiche_aucune_reponse_quand_il_n_y_en_a_pas():
    out = remarks.render_list([{"ts": TS, "uid": UID, "texte": "en attente",
                                "statut": "NOUVELLE", "rid": "aaaabbbb"}])
    assert "↳" not in out and "📚" not in out


def test_statuts_lus_tolerent_casse_accents_et_underscores():
    assert remarks.normalize_statut("corrigée") == "CORRIGEE"
    assert remarks.normalize_statut("en_mesure") == "EN MESURE"
    assert remarks.normalize_statut("En-Cours") == "EN COURS"
    assert remarks.normalize_statut("Refusé") == "REFUSEE"
    assert remarks.normalize_statut("Traitée") == "TRAITEE"
    assert remarks.normalize_statut("") == "NOUVELLE"


def test_statut_label_n_invente_rien_pour_un_inconnu():
    assert remarks.statut_label("CORRIGEE") == ("✅", "corrigée — code déployé")
    assert remarks.statut_label("BIDULE") == ("•", "bidule")


def test_evenement_sur_remarque_inconnue_est_ignore_a_la_lecture(tmp_path, monkeypatch):
    _use(tmp_path, monkeypatch)
    remarks.record(UID, "la seule vraie", ts=TS)
    with open(tmp_path / remarks.FILENAME, "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": TS + 1, "type": "statut", "rid": "00000000",
                            "statut": "CORRIGEE", "reponse": "fantome"}) + "\n")
    rows = remarks.load()
    assert len(rows) == 1
    assert rows[0]["statut"] == remarks.STATUT_NOUVELLE and rows[0]["reponse"] == ""


def test_evenement_casse_ne_fait_pas_tomber_la_lecture(tmp_path, monkeypatch):
    _use(tmp_path, monkeypatch)
    remarks.record(UID, "vraie remarque", ts=TS)
    with open(tmp_path / remarks.FILENAME, "a", encoding="utf-8") as f:
        f.write('{"type":"statut"}\n')                          # sans rid
        f.write('{"type":"statut","rid":"","statut":"CORRIGEE"}\n')
        f.write('pas du json\n')
    rows = remarks.load()
    assert len(rows) == 1 and rows[0]["statut"] == remarks.STATUT_NOUVELLE
