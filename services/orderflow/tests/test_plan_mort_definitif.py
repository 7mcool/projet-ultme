"""PLAN MORT DÉFINITIVEMENT (31/07) — un plan dont le stop a été franchi ne doit plus se réarmer.

Défaut mesuré : `plan_already_dead` est recalculé à chaque cycle depuis le prix courant, alors que le
cycle de vie clôture le signal DÉFINITIVEMENT. Le prix touche le stop → signal clôturé « invalidé » ;
le prix revient → la zone se réarme et l'EA repose l'ordre, qui peut se remplir des heures plus tard
sur un plan officiellement mort et hors mesure (US500m 30/07 : clôturé 04h41, REMPLI 09h14).
749 setups étaient dans ce cas.
"""
from __future__ import annotations

import json

from orderflow.strategy import runner as runner_mod


def test_mort_persistee_et_relue(tmp_path):
    """La mort survit au redémarrage : c'est ce qui la rend définitive."""
    f = str(tmp_path / "plans_morts.json")
    runner_mod._save_morts(f, {"US500m:H4:OB:supply:7325.08:7358.16": 1785400000.0})

    relu = runner_mod._load_morts(f)

    assert relu == {"US500m:H4:OB:supply:7325.08:7358.16": 1785400000.0}


def test_fichier_absent_ou_corrompu_ne_casse_rien(tmp_path):
    """Un état illisible ne doit jamais empêcher le cerveau de démarrer (il oublie, il ne plante pas)."""
    assert runner_mod._load_morts(str(tmp_path / "absent.json")) == {}
    mauvais = tmp_path / "mauvais.json"
    mauvais.write_text("[1, 2, 3]", encoding="utf-8")      # une liste, pas un dict
    assert runner_mod._load_morts(str(mauvais)) == {}
    casse = tmp_path / "casse.json"
    casse.write_text("{ceci n'est pas du json", encoding="utf-8")
    assert runner_mod._load_morts(str(casse)) == {}


def test_ecriture_atomique(tmp_path):
    """Écriture atomique : le cerveau ne doit jamais relire un fichier à moitié écrit."""
    f = str(tmp_path / "plans_morts.json")
    runner_mod._save_morts(f, {"A": 1.0, "B": 2.0})

    assert json.loads(open(f, encoding="utf-8").read()) == {"A": 1.0, "B": 2.0}
    assert not (tmp_path / "plans_morts.json.tmp").exists()   # le temporaire a bien été renommé


def test_le_registre_module_existe_et_est_un_dict():
    """Verrou de contrat : le filtrage du feed lit `_plans_morts` — s'il disparaît, le défaut revient."""
    assert isinstance(runner_mod._plans_morts, dict)
