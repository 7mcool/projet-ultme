import math

from orderflow.strategy import longterm as lt


# ---- drawdown ----

def test_max_drawdown_r_simple():
    # +1, +1, -1, -1, -1 : pic à +2, creux à -1 => DD = 3R
    assert lt.max_drawdown_r([1, 1, -1, -1, -1]) == 3.0


def test_max_drawdown_r_monotone_up_is_zero():
    assert lt.max_drawdown_r([1, 1, 1]) == 0.0


def test_max_drawdown_pct():
    # 100 -> 120 -> 90 : DD = (120-90)/120 = 0.25
    assert abs(lt.max_drawdown_pct([100, 120, 90, 110]) - 0.25) < 1e-9


# ---- compounding : fixe vs composé ----

def test_fixed_curve_is_additive():
    eq = lt.equity_curve_fixed([1, 1, -1], start=1000.0, risk_frac=0.01)
    # unité = 10 $ ; +10, +10, -10
    assert eq == [1000.0, 1010.0, 1020.0, 1010.0]


def test_compound_curve_multiplies():
    eq = lt.equity_curve_compound([1, 1], start=1000.0, risk_frac=0.01)
    assert abs(eq[1] - 1010.0) < 1e-9
    assert abs(eq[2] - 1020.10) < 1e-9  # composé : 1010 * 1.01


def test_compound_beats_fixed_on_positive_edge():
    seq = [1, 1, 1, -1, 1, 1, -1, 1] * 20   # edge positif net
    fixed = lt.equity_curve_fixed(seq, start=1000.0, risk_frac=0.01)
    comp = lt.equity_curve_compound(seq, start=1000.0, risk_frac=0.01)
    assert comp[-1] > fixed[-1]             # le compounding accélère sur un edge positif


def test_compound_ruin_floor():
    # une fraction énorme + une perte => facteur (1 - f) peut ruiner ; jamais négatif
    eq = lt.equity_curve_compound([-1], start=1000.0, risk_frac=1.0)
    assert eq[-1] > 0


# ---- CAGR ----

def test_cagr_doubling_in_one_year():
    eq = [1000.0, 2000.0]
    # 1 pas, 1 pas/an => +100 %/an
    assert abs(lt.cagr(eq, periods_per_year=1) - 1.0) < 1e-9


def test_cagr_invalid_is_nan():
    assert math.isnan(lt.cagr([1000.0, -5.0], periods_per_year=1))


# ---- Kelly / croissance géométrique ----

def test_geo_growth_ruin_returns_neg_inf():
    assert lt.geo_growth_rate([-1], risk_frac=1.0) == float("-inf")


def test_kelly_optimum_between_zero_and_one():
    # jeu à edge positif : wr=0.5, gain +2R / perte -1R
    seq = [2, -1] * 500
    f, g = lt.kelly_fraction_search(seq, lo=0.001, hi=0.9, steps=2000)
    assert 0.0 < f < 0.9
    assert g > 0                                    # croissance positive au f optimal
    # Kelly théorique pour (p=.5, b=2) = (p*b-(1-p))/b = (1-0.5)/2 = 0.25
    assert abs(f - 0.25) < 0.02


def test_implied_wr_rr():
    # PF=1.16 à R:R=1 => wr = 1.16/2.16 ~ 0.537
    assert abs(lt.implied_wr_rr(1.16, 1.0) - 0.537) < 0.005


# ---- classification de clôture ----

def test_classify_target():
    # long : entry 100, sl 99, tp 101 ; sortie à 100.98 ~ TP
    assert lt.classify_close(100.98, 100, 99, 101) == "TARGET"


def test_classify_stop():
    assert lt.classify_close(99.02, 100, 99, 101) == "STOP"


def test_classify_other_midway():
    assert lt.classify_close(100.4, 100, 99, 101) == "OTHER"


def test_classify_none_when_missing():
    assert lt.classify_close(None, 100, 99, 101) is None
