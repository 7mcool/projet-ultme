"""Tests du résolveur de setups (ferme la boucle mesure→gate). Fonction PURE resolve_on_bars."""
from orderflow.strategy.omni_setups_resolve import resolve_on_bars
from tests._bars import mkbar

# LONG de référence : entrée 100, SL 95 (risque 5), TP 105 (=1R)
L = dict(direction="long", entry=100.0, sl=95.0, tp=105.0)
# SHORT miroir : entrée 100, SL 105, TP 95
S = dict(direction="short", entry=100.0, sl=105.0, tp=95.0)


def test_long_tp_hit():
    bars = [mkbar(101, 101, 99, 100, 0),      # touche 100 → rempli
            mkbar(101, 106, 100, 105, 1)]     # atteint le TP
    r = resolve_on_bars(**L, bars=bars)
    assert r["status"] == "TP_HIT" and abs(r["result_r"] - 1.0) < 1e-9
    assert r["fill_ts"] == bars[0].ts


def test_long_sl_hit():
    bars = [mkbar(101, 101, 99, 100, 0),
            mkbar(100, 100, 94, 96, 1)]       # casse le SL
    r = resolve_on_bars(**L, bars=bars)
    assert r["status"] == "SL_HIT" and abs(r["result_r"] + 1.0) < 1e-9


def test_short_tp_hit():
    bars = [mkbar(99, 101, 99, 100, 0),       # touche 100 (high>=entry) → rempli
            mkbar(99, 99, 94, 95, 1)]         # descend au TP
    r = resolve_on_bars(**S, bars=bars)
    assert r["status"] == "TP_HIT" and abs(r["result_r"] - 1.0) < 1e-9


def test_short_sl_hit():
    bars = [mkbar(99, 101, 99, 100, 0),
            mkbar(100, 106, 100, 105, 1)]     # remonte au SL
    r = resolve_on_bars(**S, bars=bars)
    assert r["status"] == "SL_HIT" and abs(r["result_r"] + 1.0) < 1e-9


def test_both_hit_same_bar_is_conservative_loss():
    bars = [mkbar(101, 106, 94, 100, 0)]      # remplit ET touche SL et TP dans la même bougie
    r = resolve_on_bars(**L, bars=bars)
    assert r["status"] == "BOTH_HIT_SAME_BAR" and r["result_r"] < 0   # tranché en perte (pessimiste)


def test_never_filled_is_cancelled_not_a_zero_r_trade():
    """Jamais rempli = AUCUN trade → CANCELLED, result_r None — même mot que le résolveur M1 du
    VPS (test_resolver du VPS l'assert aussi). L'ancien EXPIRED 0R donnait au même statut deux
    sens opposés dans la même table et faisait entrer des non-trades dans l'échantillon du juge."""
    bars = [mkbar(110, 112, 108, 111, i) for i in range(3)]
    r = resolve_on_bars(**L, bars=bars, horizon=3)
    assert r["status"] == "CANCELLED" and r["result_r"] is None


# --- Type d'ordre (corrigé 21/07 : tout était simulé en LIMITE) -------------------------------

def test_buy_stop_nest_pas_rempli_par_une_bougie_sous_le_declencheur():
    """LE CAS RÉGRESSION : BUY-stop à 100, prix sous le déclencheur. En sémantique limite,
    low<=100 « remplissait » immédiatement puis le SL écrivait −1R pour un trade impossible."""
    bars = [mkbar(96, 98, 94, 96.0, 0),        # sous le déclencheur : ne DOIT PAS remplir
            mkbar(96, 97, 94.5, 95.0, 1)]      # touche même le SL (95) : sans trade, sans effet
    r = resolve_on_bars(**L, bars=bars, order_kind="stop", horizon=10)
    assert r["status"] == "PENDING_MORE_BARS" and r["fill_ts"] is None


def test_buy_stop_rempli_par_la_cassure_puis_tp():
    bars = [mkbar(96, 101, 96, 100.5, 0),      # casse 100 → rempli
            mkbar(100, 106, 100, 105, 1)]      # atteint le TP
    r = resolve_on_bars(**L, bars=bars, order_kind="stop")
    assert r["status"] == "TP_HIT" and r["fill_ts"] == bars[0].ts


def test_annulation_coupe_le_remplissage():
    """lifecycle_closed_at honoré : une bougie OUVERTE après l'annulation ne peut plus remplir."""
    bars = [mkbar(110, 112, 108, 111, 0),      # pas de fill avant l'annulation
            mkbar(101, 101, 99, 100, 1)]       # aurait rempli… mais l'ordre n'existe plus
    r = resolve_on_bars(**L, bars=bars, cancel_ms=bars[0].ts, horizon=10)
    assert r["status"] == "CANCELLED" and r["result_r"] is None and r["fill_ts"] is None


def test_fill_avant_annulation_reste_un_trade():
    """L'annulation tue l'ORDRE, pas la position : un fill antérieur se résout normalement."""
    bars = [mkbar(101, 101, 99, 100, 0),       # rempli AVANT l'annulation
            mkbar(100, 106, 100, 105, 1)]      # TP après l'annulation : le trade existe
    r = resolve_on_bars(**L, bars=bars, cancel_ms=bars[0].ts, horizon=10)
    assert r["status"] == "TP_HIT"


# --- Bougie de remplissage : le côté d'où vient le prix est indémontrable ---------------------

def test_tp_sur_la_bougie_de_fill_d_une_limite_nest_pas_credite():
    """Pour une LIMITE, le prix arrive du côté du TP : sur la bougie de fill, high>=tp a pu se
    produire AVANT le remplissage → pas de +1R intra-bougie ; la bougie suivante tranche."""
    bars = [mkbar(104, 106, 99, 104, 0)]       # remplit (low 99<=100) ET high 106>=tp 105
    r = resolve_on_bars(**L, bars=bars, horizon=10)
    assert r["status"] == "PENDING_MORE_BARS"                     # pas de TP fantôme
    r2 = resolve_on_bars(**L, bars=bars + [mkbar(104, 106, 103, 105, 1)], horizon=10)
    assert r2["status"] == "TP_HIT"                               # la bougie suivante, elle, prouve


def test_sl_sur_la_bougie_de_fill_d_un_stop_nest_pas_credite():
    """Miroir pour un STOP : le prix arrive du côté du SL — un low<=sl sur la bougie de cassure
    a pu précéder la cassure. BOTH reste tranché en perte (conservateur), inchangé."""
    bars = [mkbar(96, 101, 94, 100.5, 0)]      # casse 100 (fill) ET low 94<=sl 95
    r = resolve_on_bars(**L, bars=bars, order_kind="stop", horizon=10)
    assert r["status"] == "PENDING_MORE_BARS"


def test_filled_but_open_stays_pending():
    bars = [mkbar(101, 101, 99, 100, 0),      # rempli, ni SL ni TP ensuite
            mkbar(100, 102, 99, 101, 1)]
    r = resolve_on_bars(**L, bars=bars, horizon=10)
    assert r["status"] == "PENDING_MORE_BARS" and r["result_r"] is None


def test_mfe_mae_measured_after_fill():
    bars = [mkbar(101, 101, 99, 100, 0),      # rempli à 100
            mkbar(100, 104, 97, 103, 1),      # va jusqu'à +0.8R et -0.6R
            mkbar(103, 106, 103, 105, 2)]     # TP
    r = resolve_on_bars(**L, bars=bars)
    assert r["status"] == "TP_HIT"
    assert r["mfe_r"] >= 1.0        # a atteint au moins +1R (le TP)
    assert r["mae_r"] <= -0.6       # a creusé à -0.6R
