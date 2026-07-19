from orderflow.strategy import liquidity as lq
from tests._bars import series


def test_detect_sweep_of_low_then_reintegration():
    # niveau 10 : une bougie plonge sous 10 (low 9) puis clôture au-dessus (11) → sweep haussier
    bars = series([
        (12, 13, 11, 12),
        (12, 12, 9, 11),      # mèche sous 10, close 11
        (11, 12, 10.5, 11.5),
    ])
    assert lq.detect_sweep(bars, level=10, direction=1) is True
    assert lq.detect_sweep(bars, level=10, direction=-1) is False


def test_no_sweep_when_level_untouched():
    bars = series([(12, 13, 11, 12), (12, 13, 11.5, 12.5)])
    assert lq.detect_sweep(bars, level=10, direction=1) is False
