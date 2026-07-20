"""La vue 🧪 Modules doit rendre chaque procès VISIBLE — y compris ceux jamais démarrés."""
from bot.modules_report import _ENGINE_FR, render_modules


def _snap(engines):
    return {"days": 90, "engines": engines, "variants": [], "confluences": [], "gate": []}


def test_base_injoignable():
    assert "pas joignable" in render_modules(None)


def test_moteur_sans_donnees_reste_visible():
    # Seul le moteur tendance a des lignes en base : range et D1 doivent quand même apparaître,
    # avec la mention explicite — jamais d'omission muette.
    out = render_modules(_snap([{"moteur": "trend", "n": 5, "wins": 3, "sum_r": 1.5, "pending": 2}]))
    for label in _ENGINE_FR.values():
        assert label in out
    assert out.count("aucune donnée encore (mesure pas démarrée ou aucun setup)") == 2
    assert "5 résolus · 3 gagnés · 1.5 R · 2 en cours" in out


def test_aucune_ligne_en_base_affiche_les_trois():
    out = render_modules(_snap([]))
    for label in _ENGINE_FR.values():
        assert label in out
    assert out.count("aucune donnée encore") == 3


def test_moteur_inattendu_affiche_quand_meme():
    out = render_modules(_snap([{"moteur": "mystere", "n": 1, "wins": 1, "sum_r": 1.0, "pending": 0}]))
    assert "mystere" in out
    assert "1 résolus · 1 gagnés · 1.0 R" in out


def test_rendu_aere_entre_les_sections():
    """« C'est trop collé » (20/07) : chaque titre de section est encadré de lignes vides."""
    out = render_modules(_snap([{"moteur": "trend", "n": 5, "wins": 3, "sum_r": 1.5, "pending": 2}]))
    for titre in ("— 🚂 MOTEURS —", "— 🎯 VARIANTES DE PLAN", "— ➕ CONFLUENCES EN OBSERVATION",
                  "— ⚖️ VERDICTS DU GATE", "— 🚫 NON MESURÉS"):
        idx = out.index(titre)
        assert out[:idx].endswith("\n\n"), f"pas de ligne vide avant {titre}"
        assert out[idx:].split("\n", 1)[1].startswith("\n"), f"pas de ligne vide après {titre}"


def test_les_trois_horizons_sont_annonces():
    """Contrat K5 : swing (H4), day trading (H1), intraday (M15) — dits explicitement."""
    out = render_modules(_snap([]))
    assert "Swing (zones H4)" in out
    assert "Day trading (zones H1)" in out
    assert "Intraday (zones M15)" in out
