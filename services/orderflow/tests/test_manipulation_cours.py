"""SWEEP AU SENS DES COURS, LARGEUR DE ZONE, POOLS CÔTÉ RISQUE — tout en OBSERVATION.

Mesure du 21/07 : notre `swept` ne teste que le BORD DE LA ZONE, jamais un niveau de liquidité.
Le `swept=True` de NZDUSD venait d'une bougie H4 de la veille sur le distal de la FVG : il ne
portait sur aucune liquidité réelle. Les cours exigent trois termes enchaînés :

  « Pour valider une liquidité comme manipulation : (1) laisser le prix TRAVERSER le niveau, puis
    (2) CLÔTURER AU-DELÀ ; (3) chercher le displacement/CHoCH de réintégration. »
  — DEEP_FORMATION_SMC_ICT.md:452
  « le prix doit ramasser la liquidité PUIS casser la structure avec le corps → confirmation que
    la manipulation est finie. » — DEEP_SMART_MONEY_CONCEPTS.md:460

Rien de tout cela ne bloque quoi que ce soit : `swept` historique est inchangé, la porte
`strategy_fvg_needs_sweep` reste OFF (la mesure penche à l'inverse : swept=False fait mieux).
"""
from orderflow.strategy.liquidity import sweep_conforme, swept_before_zone
from orderflow.strategy.types import Bar, Swing
from orderflow.strategy.zone_registry import _annoter_terme3


def _b(ts, o, h, l, c):
    return Bar(ts=ts, open=o, high=h, low=l, close=c, volume=1.0)


# --- 1. Le sweep des cours porte sur un NIVEAU, pas sur le bord de la zone ----------------------

def test_sweep_conforme_exige_traversee_ET_cloture_au_dela():
    """Terme 1 seul (mèche qui traverse mais clôture EN DESSOUS) ne suffit pas."""
    niveau = 100.0
    traverse_sans_reintegrer = [_b(1, 101, 101, 98.0, 98.5)]      # clôture SOUS le niveau
    assert sweep_conforme(traverse_sans_reintegrer, [niveau], 1)["ok"] is False

    traverse_et_reintegre = [_b(1, 101, 102, 98.0, 101.0)]        # mèche dessous, clôture dessus
    r = sweep_conforme(traverse_et_reintegre, [niveau], 1)
    assert r["ok"] is True and r["niveau"] == 100.0
    assert r["depassement"] == 2.0                                # 100.0 − 98.0


def test_sweep_conforme_ne_regarde_pas_le_bord_de_la_zone():
    """La différence de fond avec l'ancien test : sans niveau de liquidité, il n'y a PAS de sweep."""
    bars = [_b(1, 101, 102, 98.0, 101.0)]
    assert sweep_conforme(bars, [], 1)["ok"] is False             # aucun pool → rien à balayer
    # ...alors que l'ancien test, lui, répond « oui » sur le simple bord de zone
    assert swept_before_zone(bars, 100.0, 103.0, 1) is True


def test_sweep_conforme_retient_le_balayage_le_plus_profond():
    bars = [_b(1, 101, 102, 99.5, 101.0), _b(2, 101, 102, 97.0, 101.5)]
    r = sweep_conforme(bars, [100.0], 1)
    assert r["depassement"] == 3.0 and r["bougies_depuis"] == 0    # la 2e bougie, plus profonde


def test_sweep_conforme_en_vente_est_le_miroir():
    bars = [_b(1, 99, 103.0, 98, 99.0)]                            # mèche AU-DESSUS, clôture dessous
    r = sweep_conforme(bars, [100.0], -1)
    assert r["ok"] is True and r["depassement"] == 3.0


def test_sweep_conforme_ne_rend_jamais_un_booleen_nu():
    """Le niveau balayé donne son sens à la mesure : sans lui, « swept=True » ne veut rien dire —
    c'est exactement l'erreur qu'on répare."""
    r = sweep_conforme([], [100.0], 1)
    assert set(r) >= {"ok", "niveau", "depassement", "bougies_depuis", "bar_index"}
    assert r["niveau"] is None


def test_sweep_conforme_donne_l_index_absolu_de_la_bougie_de_sweep():
    """`bar_index` = index dans `bars` COMPLET (pas dans la fenêtre lookback) : c'est lui qui
    permet d'ordonner sweep et BOS. Ici 8 bougies, fenêtre de 5, sweep sur l'avant-dernière."""
    calmes = [_b(i, 101, 102, 100.5, 101.0) for i in range(6)]
    bars = calmes + [_b(6, 101, 102, 98.0, 101.0), _b(7, 101, 102, 100.5, 101.0)]
    r = sweep_conforme(bars, [100.0], 1)
    assert r["ok"] is True
    assert r["bar_index"] == 6 and r["bougies_depuis"] == 1
    # série plus courte que la fenêtre : l'index reste absolu
    r2 = sweep_conforme(bars[5:], [100.0], 1, lookback=5)
    assert r2["bar_index"] == 1


# --- 1bis. TERME 3 : « ramasser la liquidité PUIS casser la structure » — le PUIS est un ordre ---

def _uptrend_avec(sweep_a, bos_a, swing_price=105.0, swing_idx=None):
    """Série de 8 bougies calmes ; une bougie de SWEEP (mèche sous 95, clôture au-dessus) à
    l'index `sweep_a` et une bougie de BOS (corps > swing_price, displacement fort) à `bos_a`."""
    bars = [_b(i, 101, 104, 100.5, 101.0) for i in range(8)]
    if sweep_a is not None:
        bars[sweep_a] = _b(sweep_a, 101, 104, 93.0, 96.0)          # traverse 95 puis réintègre
    if bos_a is not None:
        bars[bos_a] = _b(bos_a, 104, 111, 103.0, 110.0)            # corps casse 105, ratio 0.71
    return bars


def test_terme3_un_bos_anterieur_au_sweep_ne_compte_pas():
    """LE CAS RÉGRESSION : cassure haussière à l'index 2, balayage du pool à l'index 6, aucune
    cassure ENSUITE. L'ancien test (`detect_bos is not None`) disait « 3 termes réunis » ; la
    séquence des cours dit non — la manipulation n'a jamais été confirmée finie."""
    bars = _uptrend_avec(sweep_a=6, bos_a=2)
    sw = [Swing(idx=1, ts=1, price=105.0, kind="high")]
    r = _annoter_terme3(sweep_conforme(bars, [95.0], 1), bars, sw, 1)
    assert r["ok"] is True and r["bar_index"] == 6
    assert r["bos_idx"] == 2                                       # le BOS existe bien…
    assert r["cassure_apres"] is False and r["3_termes"] is False  # …mais AVANT le sweep


def test_terme3_sweep_puis_cassure_est_reconnu():
    """Le cas nominal des cours : balayage (index 3) PUIS cassure par le corps (index 5)."""
    bars = _uptrend_avec(sweep_a=3, bos_a=5)
    sw = [Swing(idx=1, ts=1, price=105.0, kind="high")]
    r = _annoter_terme3(sweep_conforme(bars, [95.0], 1), bars, sw, 1)
    assert r["bar_index"] == 3 and r["bos_idx"] == 5
    assert r["cassure_apres"] is True and r["3_termes"] is True


def test_terme3_meme_bougie_ne_suffit_pas():
    """Une seule bougie englobante qui balaie ET clôture au-delà du swing : l'OHLC ne prouve pas
    l'ordre intra-bougie (le prix a pu casser PUIS balayer) → strictement postérieur exigé."""
    bars = [_b(i, 101, 104, 100.5, 101.0) for i in range(8)]
    bars[6] = _b(6, 101, 118.0, 93.0, 118.0)   # sweep du pool 95 + corps casse 105 (ratio 0.52)
    sw = [Swing(idx=1, ts=1, price=105.0, kind="high")]
    r = _annoter_terme3(sweep_conforme(bars, [95.0], 1), bars, sw, 1)
    assert r["bar_index"] == 6 and r["bos_idx"] == 6
    assert r["3_termes"] is False


# --- 2. Largeur de zone : la cause racine du SL standard ----------------------------------------

def test_la_largeur_de_zone_est_annotee_et_le_sl_du_plancher_signale():
    """Une FVG de 0,4 pip (2,5 % de l'ATR) n'est pas une zone, c'est un point : son SL structurel
    s'effondre, le plancher de 1 ATR prend le relais, et on obtient le « SL en distance fixe » que
    DEEP_GESTION_DU_RISQUE.md:300 interdit. On l'ANNOTE — le seuil reste à trancher."""
    from tests.test_horizons import UPTREND_OB          # jeu de bougies haussier partagé
    from orderflow.strategy.instruments import get
    from orderflow.strategy.zone_registry import map_symbol

    _, _, setups = map_symbol(get("BTCUSDm"), UPTREND_OB, UPTREND_OB, tf="H4",
                              of_state={"score": 45, "absorption_buy": 2, "absorption_sell": 0})
    assert setups
    m = setups[0].meta
    assert m["zone_width_atr"] is not None and m["zone_width_atr"] >= 0
    assert m["zone_width_price"] >= 0
    assert isinstance(m["sl_du_plancher"], bool)       # « ce SL vient-il de la structure ou du plancher ? »


# --- 3. Pools de liquidité DU CÔTÉ DU RISQUE ---------------------------------------------------

def test_les_pools_sous_le_stop_sont_enfin_regardes():
    """Avant : pour un ACHAT, seuls les pools AU-DESSUS (côté objectif) étaient listés — 15 pools
    côté cible, zéro information côté stop. Les cours mettent pourtant en garde exactement là."""
    from orderflow.strategy.zone_registry import _liquidity_ctx

    ctx = _liquidity_ctx(1, entry=100.0, tp=102.0, eq_highs=[103.0, 105.0],
                         eq_lows=[99.0, 97.0], sl=99.5)
    assert ctx["pools"] == 2                       # cibles au-dessus (inchangé)
    assert ctx["pools_risque"] == 2                # ...et enfin les aimants en dessous
    assert ctx["nearest_risque"] == 99.0
    # notre stop (99,5) est ENTRE l'entrée et l'aimant (99,0) : il sera pris AVANT le pool
    assert ctx["sl_avant_pool"] is True
    assert ctx["sl_pool_dist"] == 0.5


def test_un_stop_place_au_dela_du_pool_n_est_pas_signale():
    from orderflow.strategy.zone_registry import _liquidity_ctx

    ctx = _liquidity_ctx(1, entry=100.0, tp=102.0, eq_highs=[103.0],
                         eq_lows=[99.0], sl=98.5)    # stop SOUS l'aimant
    assert ctx["sl_avant_pool"] is False


def test_sans_sl_le_contexte_reste_compatible():
    """Rétro-compatibilité : les appelants qui ne passent pas de SL ne doivent rien casser."""
    from orderflow.strategy.zone_registry import _liquidity_ctx

    ctx = _liquidity_ctx(1, 100.0, 102.0, [103.0], [99.0])
    assert "sl_avant_pool" not in ctx and ctx["pools_risque"] == 1


# --- 4. Fraîcheur au sens des cours : l'imbalance RESTANTE, pas le compteur de touches ----------

def test_l_imbalance_restante_est_calculee():
    """« L'imbalance se RÉTRÉCIT à mesure que des bougies la comblent ; comblée entièrement → plus
    d'imbalance » (SMC:288). Mesuré sur 3 724 FVG : 33 % des zones à UNE touche sont déjà
    entièrement comblées — et nous les armons."""
    from orderflow.strategy.zones import find_fvg

    # gap haussier entre 10 (haut de a) et 12 (bas de c), puis des bougies qui le comblent à moitié
    bars = [_b(1, 9, 10, 9, 10), _b(2, 10, 13, 10, 13), _b(3, 12, 14, 12, 13),
            _b(4, 13, 13.5, 11.0, 12.0)]                 # descend à 11 → la moitié du gap comblée
    z = [x for x in find_fvg(bars, 1) if x.kind == "FVG"]
    assert z, "un gap haussier doit être détecté"
    assert abs(z[0].imbalance_restante - 0.5) < 1e-9     # (11 − 10) / (12 − 10)


def test_une_zone_intacte_rend_1_et_une_zone_comblee_rend_0():
    from orderflow.strategy.zones import find_fvg

    intacte = [_b(1, 9, 10, 9, 10), _b(2, 10, 13, 10, 13), _b(3, 12, 14, 12, 13),
               _b(4, 13, 14, 12.5, 13)]                  # ne redescend jamais dans le gap
    assert find_fvg(intacte, 1)[0].imbalance_restante == 1.0

    comblee = [_b(1, 9, 10, 9, 10), _b(2, 10, 13, 10, 13), _b(3, 12, 14, 12, 13),
               _b(4, 13, 13.5, 9.5, 10)]                 # retraverse tout le gap
    assert find_fvg(comblee, 1)[0].imbalance_restante == 0.0


def test_le_calcul_est_le_miroir_en_vente():
    from orderflow.strategy.zones import find_fvg

    # gap baissier entre 12 (bas de a) et 10 (haut de c) ; remonte à 11 → moitié comblée
    bars = [_b(1, 13, 13, 12, 12), _b(2, 11, 11, 9, 9), _b(3, 10, 10, 8, 9),
            _b(4, 9, 11.0, 9, 10)]
    z = find_fvg(bars, -1)
    assert z and abs(z[0].imbalance_restante - 0.5) < 1e-9
