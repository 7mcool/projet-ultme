"""Régressions de l'audit indépendant 2026-07-19 (2e passe adversariale).

Chaque test ÉCHOUE sur le code d'avant le correctif — c'est ce qui verrouille le fix.
"""
import time

from orderflow.strategy import macro as macro_mod
from orderflow.strategy import notify
from orderflow.strategy import regime_report
from orderflow.strategy import runner


# --- #4 : le win% du digest porte sur l'échantillon MESURABLE (result_r non NULL) ---
def test_digest_winrate_uses_measurable_sample():
    # 10 clôturés dont 4 seulement mesurables (auto-heal sans entry/sl => result_r NULL), 3 gagnants.
    st = {"n": 10, "n_measured": 4, "wins": 3, "avg_r": 0.2, "total_r": 0.8,
          "gross_win": 1.4, "gross_loss": 0.6, "profit": 12.0}
    m = notify.format_digest(st, 7)
    assert "75.0%" in m                 # 3/4 mesurables, PAS 3/10 (=30%) comme avant le fix
    assert "3/4" in m
    assert "non mesurable" in m         # transparence sur les 6 non mesurables


def test_digest_winrate_falls_back_when_field_absent():
    # Repli sûr si n_measured pas encore publié par storage (compat ascendante)
    st = {"n": 4, "wins": 2, "gross_win": 1.0, "gross_loss": 1.0}
    assert "50.0%" in notify.format_digest(st, 1)


# --- #6 : la baseline du curseur exclut une dernière ligne INCOMPLÈTE ---
def test_zone_events_end_excludes_incomplete_last_line(tmp_path):
    p = tmp_path / "ZONE_EVENTS.csv"
    p.write_text("a;b\nc;d\n", encoding="utf-8")          # 2 lignes complètes
    assert runner._zone_events_end(str(tmp_path)) == 2
    p.write_text("a;b\nc;d\ne;f", encoding="utf-8")       # 3e ligne INCOMPLÈTE (pas de \n)
    assert runner._zone_events_end(str(tmp_path)) == 2    # exclue -> pas de faux « tronqué/rotate »
    assert runner._zone_events_end(str(tmp_path / "absent")) == 0


# --- #7 : le verdict régime annonce la VRAIE fenêtre, pas « 48h » en dur ---
def test_regime_report_verdict_uses_real_window():
    st = {"hours": 12,
          "engines": {"trend": {"n": 5, "expectancy_r": 0.10},
                      "range": {"n": 5, "expectancy_r": 0.30}},
          "pending": {}}
    m = regime_report.format_bilan(st)
    assert "12h" in m
    assert "48h" not in m               # avant le fix : « Échantillon 48h » contredisait l'en-tête


# --- #3 : dxy_state mesure l'âge depuis la CLÔTURE de la bougie, pas son ouverture ---
def _write_dxy_h4(dirpath, last_open_epoch_s, n=60):
    """BARS_DXY_H4.csv : n bougies H4, la dernière OUVRANT à last_open_epoch_s."""
    step = 4 * 3600
    lines = ["ts;open;high;low;close;volume"]
    for i in range(n - 1, -1, -1):
        ts_ms = int((last_open_epoch_s - i * step) * 1000)
        px = 100.0 + (n - i) * 0.1                        # tendance douce -> EMA50 exploitable
        lines.append(f"{ts_ms};{px:.3f};{px + 0.2:.3f};{px - 0.2:.3f};{px:.3f};1000")
    (dirpath / "BARS_DXY_H4.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_dxy_state_ages_from_bar_close_not_open(tmp_path):
    # Dernière H4 OUVERTE il y a 7 h => CLÔTURÉE il y a 3 h. Avec un seuil de 6 h elle est LÉGITIME.
    _write_dxy_h4(tmp_path, time.time() - 7 * 3600)
    st = macro_mod.dxy_state(str(tmp_path), max_age_hours=6.0)
    assert st["status"] == "OK"          # avant le fix : age=7h > 6h -> "STALE" (macro neutralisé à tort)
    assert st["age_h"] < 6.0

    # Vraiment périmée (ouverte il y a 20 h => close il y a 16 h) : doit rester STALE.
    _write_dxy_h4(tmp_path, time.time() - 20 * 3600)
    assert macro_mod.dxy_state(str(tmp_path), max_age_hours=6.0)["status"] == "STALE"
