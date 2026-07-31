"""🩺 /sources doit DIRE LA VÉRITÉ : relevé fichier du cerveau (contrat K1), repli base,
lecture tolérante (absent / cassé / complet) et drapeau de rafraîchissement TC (contrat K3)."""
import datetime as dt
import json
import os
import pathlib

from bot import sources_index

NOW = 1784536000.0

FULL = {
    "updated": int(NOW) - 180,                       # relevé écrit il y a 3 min
    "sources": {
        "tc": {"status": "OK", "age_h": 0.7, "detail": "16/16 clés"},
        "tv": {"status": "OK", "age_h": 0.3, "detail": "11 symboles (indices non couverts)"},
        "macro": {"status": "OK", "age_h": 0.2, "value": 0.8},
        "news": {"status": "OK", "age_h": 0.1, "value": 1.0},
        "dxy": {"status": "STALE", "age_h": 8.0, "detail": "dernier tick 08:00"},
        "ia": {"status": "MISSING", "age_h": 30.0},
    },
    "symbols": {
        "EURUSDm": {"tc": "OK", "tv": "OK", "bars_h4": "OK", "bars_h1": "OK", "bars_m15": "OK"},
        "BTCUSDm": {"tc": "MISSING", "tv": "OK", "bars_h4": "OK", "bars_h1": "STALE",
                    "bars_m15": "OK"},
    },
}


def _write(tmp_path, payload, monkeypatch):
    (tmp_path / sources_index.FILENAME).write_text(payload, encoding="utf-8")
    monkeypatch.setattr(sources_index.settings, "mt5_files_dir", str(tmp_path))


# ---------------------------------------------------------------- lecture tolérante

def test_missing_file_is_empty_not_an_exception(tmp_path, monkeypatch):
    monkeypatch.setattr(sources_index.settings, "mt5_files_dir", str(tmp_path / "nowhere"))
    assert sources_index.load() == {}
    assert sources_index.updated_ts() == 0


def test_corrupted_json_is_empty_not_an_exception(tmp_path, monkeypatch):
    _write(tmp_path, '{"updated": 1784536000, "sources": {"tc": {"sta', monkeypatch)
    assert sources_index.load() == {}


def test_unexpected_shapes_are_ignored(tmp_path, monkeypatch):
    _write(tmp_path, json.dumps([1, 2, 3]), monkeypatch)
    assert sources_index.load() == {}
    _write(tmp_path, json.dumps({"sources": "pas-un-dict", "symbols": 42}), monkeypatch)
    assert sources_index.load() == {}
    # une entrée mal formée est écartée, les bonnes restent
    _write(tmp_path, json.dumps({"updated": 1, "sources": {"tc": "cassé",
                                                          "tv": {"status": "OK", "age_h": 1}}}),
           monkeypatch)
    data = sources_index.load()
    assert set(data["sources"]) == {"tv"}


def test_complete_file_is_normalized(tmp_path, monkeypatch):
    _write(tmp_path, json.dumps(FULL), monkeypatch)
    data = sources_index.load()
    assert data["updated"] == FULL["updated"]
    assert sources_index.updated_ts() == FULL["updated"]
    assert data["sources"]["tc"] == {"status": "OK", "age_h": 0.7,
                                     "detail": "16/16 clés", "value": None}
    assert data["sources"]["macro"]["value"] == 0.8
    assert data["symbols"]["BTCUSDm"]["bars_h1"] == "STALE"


def test_unknown_status_falls_back_to_missing(tmp_path, monkeypatch):
    _write(tmp_path, json.dumps({"sources": {"tc": {"status": "n'importe quoi"}}}), monkeypatch)
    assert sources_index.load()["sources"]["tc"]["status"] == "MISSING"


def test_public_non_coverage_and_waiting_statuses_are_preserved(tmp_path, monkeypatch):
    payload = {
        "sources": {"tc": {"status": "OK"}},
        "symbols": {"XPTUSDm": {"tc": "N/A", "bars_h1": "WAITING"}},
    }
    _write(tmp_path, json.dumps(payload), monkeypatch)

    data = sources_index.load()

    assert data["symbols"]["XPTUSDm"] == {"tc": "N/A", "bars_h1": "WAITING"}


# ---------------------------------------------------------------- âges lisibles

def test_human_age_is_readable():
    assert sources_index.human_age(0.7) == "il y a 42 min"
    assert sources_index.human_age(0.0) == "à l'instant"
    assert sources_index.human_age(8.0) == "il y a 8 h"
    assert sources_index.human_age(72.0) == "il y a 3 j"
    assert sources_index.human_age(None) == ""
    assert sources_index.human_age("pas-un-nombre") == ""


# ---------------------------------------------------------------- rendu /sources

def test_render_says_the_truth_source_by_source(tmp_path, monkeypatch):
    _write(tmp_path, json.dumps(FULL), monkeypatch)
    out = sources_index.render(sources_index.load(), now=NOW, can_refresh=True)

    # nom français + état en clair, jamais un code brut
    assert "Trading Central" in out and "à jour" in out
    assert "périmée" in out and "absente" in out
    assert "STALE" not in out and "MISSING" not in out
    # âge lisible et détail du contrat
    assert "il y a 42 min" in out and "il y a 8 h" in out
    assert "16/16 clés" in out
    assert "valeur 0.8" in out                       # source sans "detail" : on montre la valeur
    # explication quand c'est périmé / absent
    assert "Dollar de référence" in out and "dégradée" in out
    assert "Rafraîchir TC" in out
    # ligne par symbole pour les bougies
    assert "EURUSDm" in out and "BTCUSDm" in out
    assert "H4" in out and "H1" in out and "M15" in out
    # fraîcheur du relevé lui-même
    assert "Relevé du cerveau : il y a 3 min." in out


def test_render_is_aerated_and_fits_telegram(tmp_path, monkeypatch):
    _write(tmp_path, json.dumps(FULL), monkeypatch)
    out = sources_index.render(sources_index.load(), now=NOW, can_refresh=True)
    assert "\n\n" in out                              # lignes vides entre les blocs
    assert out.count("\n\n") >= 6
    assert not out.endswith("\n")
    assert len(out) < 4000


def test_render_distinguishes_operational_flow_from_market_waiting():
    index = {
        "updated": int(NOW),
        "sources": {"tc": {"status": "OK"}, "tv": {"status": "OK"}},
        "symbols": {
            "XPTUSDm": {"tc": "N/A", "tv": "OK", "bars_h1": "WAITING"},
        },
    }

    out = sources_index.render(index, now=NOW)

    assert "Flux opérationnels : 2/2" in out
    assert "➖" in out and "non couverte" in out
    assert "⏳" in out and "attend une cotation" in out


def test_render_without_anything_is_honest():
    out = sources_index.render({}, [])
    assert "Aucun relevé disponible" in out
    assert "SOURCES_STATUS.json" in out
    assert "\n\n" in out


def test_render_falls_back_to_database_rows():
    rows = [{"symbol": "XAUUSDm",
             "created_at": dt.datetime(2026, 7, 20, 9, 30),
             "sources": {"tc": {"status": "OK"}, "dxy": {"status": "STALE"}}}]
    out = sources_index.render({}, rows)
    assert "Relevé de secours" in out
    assert "XAUUSDm" in out and "20/07 09:30" in out
    assert "Trading Central" in out


def test_render_decodes_json_text_rows():
    """asyncpg rend souvent le json en TEXTE : le repli doit le décoder, pas tout dire absent."""
    rows = [{"symbol": "GBPUSDm", "created_at": None,
             "sources": json.dumps({"tc": {"status": "OK"}, "news": {"status": "OK"}})}]
    out = sources_index.render({}, rows)
    assert out.count("✅") >= 2


def test_render_survives_garbage_database_rows():
    out = sources_index.render({}, [{"symbol": "EURUSDm", "created_at": None, "sources": "cassé"}])
    assert "EURUSDm" in out                           # aucune exception, la ligne existe


def test_render_caps_the_symbol_list():
    index = {"updated": int(NOW), "sources": {},
             "symbols": {f"SYM{i:02d}m": {"bars_h4": "OK"} for i in range(30)}}
    out = sources_index.render(index, now=NOW)
    assert "et 10 autre(s) symbole(s)" in out


# ---------------------------------------------------------------- requête de REPLI

def test_database_fallback_query_is_the_corrected_one():
    """Garde-fou anti-régression : la requête de repli lisait le MAUVAIS chemin JSON.

    (sqlalchemy n'est pas installé pour les tests → on vérifie le SQL en TEXTE, ce qui
    suffit à empêcher le retour du bug qui rendait /sources vide en permanence.)
    """
    src = (pathlib.Path(__file__).resolve().parents[1] / "bot" / "trading.py").read_text(
        encoding="utf-8")
    query = src.split("async def source_health", 1)[1]
    assert "shadow #> '{synergy,source_status}'" not in query      # l'ancien chemin, faux
    assert "shadow->'source_status'" in query                      # le chemin du cerveau
    assert "interval '24 hours'" in query                          # fenêtre temporelle
    assert "ORDER BY created_at DESC" in query                     # les plus RÉCENTS, pas A→Z


def test_day_realized_lit_les_vrais_trades_fermes_du_jour():
    """« Réalisé du jour » doit compter les trades RÉELLEMENT fermés aujourd'hui.

    HISTORIQUE — ce test gardait l'invariant INVERSE et il était devenu FAUX. Il datait du
    journal legacy `forward_trades`, où `dt` était du TEXTE (« YYYY.MM.DD HH:MM ») : comparer
    `dt >= date_trunc('day', now())` levait 42883 (text contre timestamptz), l'except avalait
    l'erreur et le chiffre n'apparaissait JAMAIS. Le test interdisait donc `date_trunc`.
    Le 23/07, `day_realized` a été repointé sur `omni_trades`, dont `closed_at` est un VRAI
    timestamptz : `date_trunc` y est correct, et c'est le filtre texte qui serait un bug.
    Le garde-fou survivait à ce qu'il gardait — il criait au loup sur du code sain.

    Ce qui est verrouillé maintenant : la bonne table, la bonne colonne de temps, et le fait
    qu'on ne compte que des trades effectivement CLOS (un trade ouvert n'a pas de réalisé)."""
    src = (pathlib.Path(__file__).resolve().parents[1] / "bot" / "trading.py").read_text(
        encoding="utf-8")
    query = src.split("async def day_realized", 1)[1].split("async def", 1)[0]
    assert "FROM omni_trades" in query                             # plus le journal legacy
    assert "closed_at IS NOT NULL" in query                        # un trade ouvert n'a pas de réalisé
    assert "date_trunc('day', now() AT TIME ZONE 'UTC')" in query  # borne du jour, en UTC
    assert "FROM forward_trades" not in query      # le journal mort du 28/06 (cité en docstring, pas lu)


# ---------------------------------------------------------------- drapeau TC (K3)

def test_tc_refresh_writes_the_flag(tmp_path, monkeypatch):
    monkeypatch.setattr(sources_index.settings, "mt5_cmd_dir", str(tmp_path))
    ok, msg = sources_index.request_tc_refresh(now=NOW)
    assert ok is True
    assert "sous 2 minutes" in msg
    assert "vraie nouvelle collecte" in msg
    flag = tmp_path / sources_index.TC_FLAG_FILENAME
    assert flag.read_text(encoding="ascii").strip() == str(int(NOW))
    assert not os.path.exists(str(flag) + ".tmp")     # aucun .tmp orphelin


def test_tc_refresh_failure_is_explained_never_raised(tmp_path, monkeypatch):
    monkeypatch.setattr(sources_index.settings, "mt5_cmd_dir", str(tmp_path / "absent"))
    ok, msg = sources_index.request_tc_refresh(now=NOW)
    assert ok is False
    assert "Impossible" in msg and "Rien n'a été envoyé" in msg
