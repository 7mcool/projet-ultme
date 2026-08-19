"""Les INJONCTIONS DE CORRECTION du 2026-08-17, article par article.

Chaque test porte le numéro du paragraphe qu'il défend. Un test qui casse = une injonction violée.
Les scénarios sont écrits à la main (pas de données de marché) pour que la géométrie soit lisible :
on doit pouvoir vérifier à l'œil que la cassure, la zone, le balayage et l'invalidation sont bien
là où on croit qu'ils sont.
"""
from __future__ import annotations

import pytest

from orderflow.strategy import retest as R
from orderflow.strategy.entry import atr
from orderflow.strategy.structure import find_swings
from orderflow.strategy.types import Bar


def _bars(rows: list[tuple[float, float, float, float]]) -> list[Bar]:
    return [Bar(ts=i * 3_600_000, open=o, high=h, low=l, close=c, volume=1.0)
            for i, (o, h, l, c) in enumerate(rows)]


# ── Le scénario d'ACHAT de référence ────────────────────────────────────────────────────────────
#
#   idx 5  : sommet à 110  → c'est LA résistance, le « niveau important » du §2.1
#   idx 13 : CASSURE — clôture 117 au-dessus de 110, displacement 7/8 (§2.3)
#   idx 11 : bougie de base baissière → NOUVELLE zone de demande [104,0 ; 105,4] (§2.4)
#   idx 16 : creux local à 106 → la liquidité (§3)
#   idx 19 : le prix REVIENT dans la zone (104,3) et BALAIE le creux 106 en clôturant à 107 (§5)
#
ACHAT = _bars([
    (100, 101, 99, 100),        # 0
    (100, 102, 98, 101),        # 1
    (101, 103, 97, 99),         # 2   creux ancien = 97
    (99, 104, 99, 103),         # 3
    (103, 107, 102, 106),       # 4
    (106, 110, 105, 109),       # 5   SOMMET = 110  (la résistance)
    (109, 108, 104, 105),       # 6
    (105, 106, 101, 102),       # 7
    (102, 103, 99, 100),        # 8   creux = 99
    (100, 104, 100, 103),       # 9
    (103, 106, 102, 105),       # 10
    (105.4, 106, 104, 104.9),   # 11  BASE CANDLE baissière, corps fin → la zone
    (105, 112, 105, 111),       # 12  impulsion (clôture au-dessus de 110 mais displacement 0,14)
    (111, 118, 110, 117),       # 13  CASSURE CONFIRMÉE (displacement 0,875)
    (117, 118, 112, 113),       # 14
    (113, 114, 109, 110),       # 15
    (110, 111, 106, 107),       # 16  creux local = 106  → la liquidité du retest
    (107, 109, 106.5, 108),     # 17
    (108, 110, 107, 109),       # 18
    (108, 109, 104.3, 107),     # 19  RETEST + BALAYAGE du 106, clôture 107 au-dessus
    (107, 109, 106.8, 108.5),   # 20
])

# UT d'exécution : le prix touche la zone, rejette franchement, puis la structure repart.
LTF_REACTION = _bars([
    (106.0, 106.5, 105.0, 105.4),   # 0
    (105.4, 105.6, 104.2, 104.4),   # 1
    (104.4, 105.0, 104.0, 104.2),   # 2
    (104.2, 107.0, 104.1, 106.6),   # 3  REJET franc : touche la zone, gros corps haussier
    (106.6, 107.2, 106.0, 106.4),   # 4
    (106.4, 107.5, 106.2, 107.2),   # 5  sommet local = 107,5
    (107.2, 107.4, 106.0, 106.3),   # 6
    (106.3, 106.8, 105.9, 106.5),   # 7
    (106.5, 107.0, 106.2, 106.8),   # 8
    (106.8, 110.0, 106.7, 109.5),   # 9  REPRISE : casse 107,5 avec displacement
])


def _atr():
    return atr(ACHAT, period=14)


# ── §1 / §2 — PAS DE LIMITE AVANT UNE CASSURE CONFIRMÉE PAR CLÔTURE ─────────────────────────────

def test_p1_pas_de_cassure_pas_de_setup():
    """§1 : sans cassure, la séquence s'arrête à l'étape « cassure » et ne produit RIEN."""
    plat = _bars([(100, 101, 99, 100)] * 20)
    v = R.sequence_retest(plat, LTF_REACTION, 1, 1.0)
    assert v.ok is False
    assert v.etape == "cassure"
    assert v.raison == R.RAISONS_ANNULATION["cassure_absente"]


def test_p2_la_meche_seule_ne_casse_pas():
    """§1 : « NE JAMAIS considérer qu'un simple contact avec une zone constitue une cassure. »
    Ici le prix dépasse 110 en mèche (118) mais CLÔTURE dessous → aucune cassure."""
    meche = list(ACHAT[:13]) + [Bar(ts=13 * 3_600_000, open=105, high=118, low=104,
                                    close=106, volume=1.0)]
    v = R.sequence_retest(meche, LTF_REACTION, 1, _atr())
    assert v.ok is False
    assert v.etape == "cassure"


def test_p2_cassure_exige_le_displacement():
    """§2.3 : la clôture doit CONFIRMER la cassure. Une clôture qui dépasse d'un cheveu (bougie 12,
    displacement 0,14) n'est pas retenue ; c'est la 13 (0,875) qui fait foi."""
    sw = find_swings(ACHAT, 2)
    c = R.cassure_confirmee(ACHAT, sw, 1)
    assert c is not None
    assert c.bar_idx == 13
    assert c.niveau == pytest.approx(110.0)
    assert c.displacement >= 0.50


# ── §4 — LA ZONE D'ENTRÉE N'EST PAS LA LIGNE CASSÉE ─────────────────────────────────────────────

def test_p4_la_zone_est_celle_creee_par_la_cassure():
    """§4 : « NE JAMAIS utiliser automatiquement l'ancienne ligne de résistance comme niveau
    d'entrée. » La zone doit être la bougie de base (104,0-105,4), PAS le niveau 110."""
    sw = find_swings(ACHAT, 2)
    c = R.cassure_confirmee(ACHAT, sw, 1)
    z = R.zone_apres_cassure(ACHAT, c, 1, symbol="XAUUSDm", tf="H1")
    assert z is not None
    assert z.side == "demand"
    assert z.proximal == pytest.approx(105.4)
    assert z.distal == pytest.approx(104.0)
    assert z.proximal != c.niveau          # l'entrée n'est PAS l'ancienne résistance
    assert z.zone_hi < c.niveau            # et elle est bien en-dessous


def test_p4_zone_et_niveau_casse_restent_deux_objets():
    """§7 : zone, liquidité et invalidation ne doivent JAMAIS être confondues."""
    v = R.sequence_retest(ACHAT, LTF_REACTION, 1, _atr())
    m = v.as_meta()
    assert m["retest_niveau_casse"] == pytest.approx(110.0)
    assert m["retest_liquidite"]["niveau"] == pytest.approx(106.0)
    assert m["retest_invalidation"]["prix"] < m["retest_liquidite"]["niveau"]
    assert m["retest_invalidation"]["prix"] != v.zone.distal   # tampon appliqué


# ── §3 — LA LIQUIDITÉ EST OBLIGATOIRE ───────────────────────────────────────────────────────────

def test_p3_sans_balayage_aucune_entree():
    """§3 : « Une entrée sans analyse de la liquidité doit être considérée comme INVALIDE. »
    Ici le prix revient sur la zone mais ne balaie aucun creux → refus."""
    sans_sweep = list(ACHAT[:19]) + [
        Bar(ts=19 * 3_600_000, open=108, high=109, low=105.0, close=105.2, volume=1.0),
        Bar(ts=20 * 3_600_000, open=105.2, high=106, low=105.0, close=105.5, volume=1.0),
    ]
    v = R.sequence_retest(sans_sweep, LTF_REACTION, 1, _atr())
    assert v.ok is False
    assert v.etape == "liquidite"
    assert v.raison == R.RAISONS_ANNULATION["liquidite_non_prise"]


def test_p3_le_balayage_exige_la_reintegration():
    """§3/§5 : traverser ne suffit pas — il faut CLÔTURER de l'autre côté (« absorbé/rejeté »).
    Une bougie qui casse le creux et clôture dessous n'est pas un balayage, c'est une cassure."""
    niveaux = [{"prix": 106.0, "type": "creux_structurel", "idx": 16}]
    casse = _bars([(108, 109, 104, 104.5)] * 20)
    assert R.liquidite_balayee(casse, niveaux, 1, depuis_idx=0)["ok"] is False
    rejet = _bars([(108, 109, 104, 107.0)] * 20)
    assert R.liquidite_balayee(rejet, niveaux, 1, depuis_idx=0)["ok"] is True


def test_p3_un_niveau_ne_peut_pas_se_balayer_lui_meme():
    """Causalité : le creux doit EXISTER avant la bougie qui le balaie."""
    niveaux = [{"prix": 106.0, "type": "creux_structurel", "idx": 9}]
    b = _bars([(108, 109, 104, 107.0)] * 6)
    assert R.liquidite_balayee(b, niveaux, 1, depuis_idx=0)["ok"] is False


# ── §5 — LE RETEST DOIT ÊTRE CONFIRMÉ ───────────────────────────────────────────────────────────

def test_p5_sans_retour_du_prix_rien():
    """§2.5 / §15 : « NE PAS PRÉDIRE LE RETEST. ATTENDRE SA CONFIRMATION. »"""
    sans_retour = list(ACHAT[:14]) + [
        Bar(ts=i * 3_600_000, open=117 + i, high=120 + i, low=116 + i, close=119 + i, volume=1.0)
        for i in range(14, 20)]
    v = R.sequence_retest(sans_retour, LTF_REACTION, 1, _atr())
    assert v.ok is False
    assert v.etape == "retest"


def test_p5_reaction_exige_rejet_ET_reprise():
    """§5 : retour + balayage ne suffisent pas — il faut le REJET puis la REPRISE de structure."""
    sw = find_swings(ACHAT, 2)
    c = R.cassure_confirmee(ACHAT, sw, 1)
    z = R.zone_apres_cassure(ACHAT, c, 1)
    mou = _bars([(105, 105.5, 104.5, 105.0)] * 8)          # traîne dans la zone, aucun corps
    assert R.reaction_confirmee(mou, z, 1)["ok"] is False
    assert R.reaction_confirmee(LTF_REACTION, z, 1)["ok"] is True


def test_p5_rejet_sans_reprise_ne_suffit_pas():
    """Le rejet seul laisse la séquence incomplète tant que la structure n'a pas repris."""
    sw = find_swings(ACHAT, 2)
    c = R.cassure_confirmee(ACHAT, sw, 1)
    z = R.zone_apres_cassure(ACHAT, c, 1)
    rejet_seul = _bars([
        (106, 106.5, 105.0, 105.4),
        (105.4, 105.6, 104.2, 104.4),
        (104.2, 106.6, 104.1, 106.4),      # rejet franc
        (106.4, 106.5, 106.0, 106.1),      # ... puis plus rien
        (106.1, 106.3, 105.9, 106.0),
    ])
    r = R.reaction_confirmee(rejet_seul, z, 1)
    assert r["rejet"] is True
    assert r["reprise"] is False
    assert r["ok"] is False


# ── §6 — LE STOP DERRIÈRE L'INVALIDATION, JAMAIS SUR LA ZONE ────────────────────────────────────

def test_p6_le_sl_est_sous_le_balayage_pas_sur_la_zone():
    """§6 : « INTERDICTION de placer le SL exactement sur la ligne cassée » et « le SL doit se
    trouver sous la liquidité ayant été balayée », avec un tampon calculé sur l'ATR."""
    v = R.sequence_retest(ACHAT, LTF_REACTION, 1, _atr())
    assert v.ok is True
    inval = v.invalidation
    assert inval["prix"] < v.zone.distal            # STRICTEMENT au-delà du distal
    assert inval["prix"] < v.liquidite["extreme"]   # et sous l'extrême du balayage
    assert inval["buffer"] > 0                      # tampon anti-mèche réellement appliqué
    assert inval["prix"] != 110.0                   # surtout pas la ligne cassée


def test_p6_le_tampon_suit_l_atr():
    """§6 : « Le buffer peut être calculé dynamiquement avec l'ATR. » Deux ATR → deux tampons."""
    v1 = R.sequence_retest(ACHAT, LTF_REACTION, 1, 2.0)
    v2 = R.sequence_retest(ACHAT, LTF_REACTION, 1, 8.0)
    assert v2.invalidation["buffer"] > v1.invalidation["buffer"]


def test_p6_stop_jamais_colle():
    """Plancher : même si la structure donne un stop très serré, on ne pose pas un stop collé."""
    v = R.sequence_retest(ACHAT, LTF_REACTION, 1, _atr())
    e = R.build_entry_retest(v, _atr(), 107.0, 1, min_stop_atr=1.0,
                             swings=find_swings(ACHAT, 2))
    assert e is not None and "rejet" not in e
    assert e["sl_atr"] >= 1.0


# ── §10 / §11 — ANNULATION ET « NE PAS CHASSER LE PRIX » ────────────────────────────────────────

def test_p11_jamais_d_entree_au_dessus_du_marche():
    """§11 : « NE PAS déplacer artificiellement l'entrée pour être exécuté plus rapidement. »
    Un achat se pose SOUS le marché, jamais au-dessus."""
    v = R.sequence_retest(ACHAT, LTF_REACTION, 1, _atr())
    e = R.build_entry_retest(v, _atr(), 107.0, 1, swings=find_swings(ACHAT, 2))
    assert e["entry"] <= 107.0


def test_p11_prix_deja_sous_la_zone_on_renonce():
    """§11 : « Une opportunité manquée vaut mieux qu'une entrée anticipée. » Si le marché est
    passé sous la zone, on ne descend pas l'entrée hors zone pour se faire remplir."""
    v = R.sequence_retest(ACHAT, LTF_REACTION, 1, _atr())
    e = R.build_entry_retest(v, _atr(), 100.0, 1, swings=find_swings(ACHAT, 2))
    assert e == {"rejet": "prix_devant_zone"}


def test_p10_objectif_atteint_sans_retest_annule():
    """§10 : « Le prix atteint directement le TP sans déclencher le retest » → annulation."""
    v = R.sequence_retest(ACHAT, LTF_REACTION, 1, _atr())
    e = R.build_entry_retest(v, _atr(), 400.0, 1, swings=find_swings(ACHAT, 2))
    assert e == {"rejet": "tp_sans_retest"}


def test_p10_reintegration_forte_annule():
    """§10 : « le prix casse la zone mais réintègre fortement l'ancienne structure ».
    Deux clôtures consécutives SOUS la zone : le postulat de la cassure n'existe plus."""
    revenu = list(ACHAT[:14]) + [
        Bar(ts=14 * 3_600_000, open=117, high=118, low=100, close=102, volume=1.0),
        Bar(ts=15 * 3_600_000, open=102, high=103, low=99, close=101, volume=1.0),
    ] + list(ACHAT[16:])
    v = R.sequence_retest(revenu, LTF_REACTION, 1, _atr())
    assert v.ok is False
    assert v.raison == R.RAISONS_ANNULATION["reintegration_forte"]


def test_p10_un_simple_retour_sur_la_ligne_n_annule_pas():
    """LE PIÈGE QUI A ÉTÉ PAYÉ À L'ÉCRITURE DES TESTS : revenir clôturer SOUS la résistance cassée
    (110), c'est la définition même du retest. Si ça annulait, aucun retest ne survivrait jamais.
    La frontière d'annulation est la ZONE, pas la ligne."""
    sw = find_swings(ACHAT, 2)
    c = R.cassure_confirmee(ACHAT, sw, 1)
    z = R.zone_apres_cassure(ACHAT, c, 1)
    assert min(b.close for b in ACHAT[14:]) < c.niveau      # le prix REPASSE bien sous 110
    assert R.reintegration_forte(ACHAT, z, c.bar_idx, 1) is False


def test_p10_sortie_de_zone_puis_reintegration_immediate_survit():
    """Une sortie suivie d'un retour immédiat est une manipulation, pas une invalidation (§5)."""
    sw = find_swings(ACHAT, 2)
    c = R.cassure_confirmee(ACHAT, sw, 1)
    z = R.zone_apres_cassure(ACHAT, c, 1)
    manip = list(ACHAT[:19]) + [
        Bar(ts=19 * 3_600_000, open=106, high=107, low=101, close=103, volume=1.0),  # clôture SOUS
        Bar(ts=20 * 3_600_000, open=103, high=108, low=103, close=107, volume=1.0),  # ... et revient
    ]
    assert R.reintegration_forte(manip, z, c.bar_idx, 1) is False


def test_p10_invalidation_deja_atteinte():
    """§10 : « Le niveau d'invalidation est atteint » → le plan n'existe plus."""
    assert R.invalidation_deja_atteinte(ACHAT, 108.0, 1, depuis_idx=13) is True
    assert R.invalidation_deja_atteinte(ACHAT, 50.0, 1, depuis_idx=13) is False


# ── §13 — LA RÈGLE FONDAMENTALE : LES SEPT TERMES ───────────────────────────────────────────────

def test_p13_les_sept_termes_sont_reunis():
    """§13 : un BUY LIMIT n'est autorisé que si les sept conditions sont réunies. On vérifie
    qu'elles le sont TOUTES, nommément — pas qu'un booléen global vaut vrai."""
    v = R.sequence_retest(ACHAT, LTF_REACTION, 1, _atr())
    assert v.ok is True
    for terme in ("cassure_confirmee", "zone_retest_identifiee", "liquidite_identifiee",
                  "scenario_liquidite_valide", "reaction_confirmee", "invalidation_identifiee"):
        assert v.termes.get(terme) is True, terme
    e = R.build_entry_retest(v, _atr(), 107.0, 1, swings=find_swings(ACHAT, 2))
    assert e["order_kind"] == "limit"            # 7e terme : R:R acceptable → le plan existe
    assert e["scenario"] == "RETEST"
    assert e["sl"] < e["entry"] < e["tp"]


def test_p14_miroir_en_vente():
    """§14 : la logique inverse doit tenir sans code séparé (symétrie stricte)."""
    # Miroir autour de 300 : la géométrie est retournée mais les prix restent positifs (un prix
    # négatif ferait sortir par le garde-fou de validité, pas par la logique testée).
    def mir(bs):
        return [Bar(ts=b.ts, open=300 - b.open, high=300 - b.low, low=300 - b.high,
                    close=300 - b.close, volume=1.0) for b in bs]

    inverse, ltf_inv = mir(ACHAT), mir(LTF_REACTION)
    v = R.sequence_retest(inverse, ltf_inv, -1, _atr())
    assert v.ok is True
    assert v.zone.side == "supply"
    e = R.build_entry_retest(v, _atr(), 300 - 107.0, -1, swings=find_swings(inverse, 2))
    assert e["direction"] == "short"
    assert e["sl"] > e["entry"] > e["tp"]


def test_p9_l_ordre_des_etapes_est_respecte():
    """§9 : l'ordre prioritaire des conditions. Une étape tardive ne peut JAMAIS être atteinte sans
    que les précédentes le soient — c'est ce qui interdit, par exemple, de valider une liquidité
    sans cassure. On vérifie l'ordre en coupant la série de plus en plus tôt."""
    ordre = ["biais", "structure", "cassure", "zone", "retest", "liquidite", "reaction", "prete"]
    atteintes = []
    for n in range(0, len(ACHAT) + 1):
        v = R.sequence_retest(ACHAT[:n], LTF_REACTION, 1, _atr())
        atteintes.append(ordre.index(v.etape))
    # jamais de saut en arrière une fois la cassure acquise, et la séquence finit bien « prête »
    assert atteintes[-1] == ordre.index("prete")
    assert atteintes[14] == ordre.index("retest")      # cassure faite, prix pas encore revenu
    assert max(atteintes[:14]) < ordre.index("retest")  # rien de tardif avant la cassure


def test_p9_pas_de_liquidite_validee_sans_cassure():
    """Le point dur du §9 : la liquidité ne peut pas être « validée » avant qu'une cassure existe."""
    plat = _bars([(100, 101, 99, 100)] * 20)
    v = R.sequence_retest(plat, LTF_REACTION, 1, 1.0)
    assert v.termes.get("scenario_liquidite_valide") is None
    assert v.liquidite is None


def test_determinisme():
    """Mêmes bougies → même verdict. Sans ça la mesure n'est pas reproductible."""
    a = R.sequence_retest(ACHAT, LTF_REACTION, 1, _atr()).as_meta()
    b = R.sequence_retest(ACHAT, LTF_REACTION, 1, _atr()).as_meta()
    assert a == b


def test_aucune_exception_sur_donnees_pauvres():
    """Robustesse : le cerveau ne doit jamais tomber sur des données courtes ou vides — il doit
    répondre « pas de plan », ce qui est une réponse, pas une panne."""
    for bars in ([], ACHAT[:3], ACHAT[:8]):
        v = R.sequence_retest(bars, None, 1, 1.0)
        assert v.ok is False and v.raison
    v = R.sequence_retest(ACHAT, None, 1, _atr())
    assert v.ok is False and v.etape == "reaction"


# ── INTÉGRATION : la règle doit tenir À TRAVERS le moteur, pas seulement dans son module ─────────

def _ins():
    from orderflow.strategy.instruments import get
    return get("XAUUSDm")


def _map(bars, ltf, **kw):
    from orderflow.strategy.types import Bias
    from orderflow.strategy.zone_registry import map_symbol
    biais = Bias(symbol="XAUUSDm", d1="long", h4="long", direction="long", veto=False)
    return map_symbol(_ins(), bars, bars, ltf_bars=ltf, tf="H1", bias_override=biais,
                      equal_tol_atr=0.10, bos_lookback_pivots=3, **kw)


def test_integration_le_moteur_arme_le_retest_complet():
    """Bout en bout : séquence complète → UN ordre LIMITE, SL sous l'invalidation, scénario RETEST."""
    _, _, setups = _map(ACHAT, LTF_REACTION, retest_enforce=True)
    assert len(setups) == 1
    s = setups[0]
    assert s.direction == "long"
    assert s.meta["scenario"] == "RETEST"
    assert s.meta["order_kind"] == "limit"
    assert s.sl < s.entry < s.tp
    assert s.meta["retest_ok"] is True
    assert s.meta["retest_niveau_casse"] == pytest.approx(110.0)
    assert s.sl < s.meta["retest_liquidite"]["extreme"]     # §6 : sous le balayage
    assert s.meta["sl_mode"] == "invalidation_structurelle"


def test_integration_aucune_cassure_aucun_ordre():
    """§1 — LA RÉGRESSION QU'ON NE VEUT PLUS JAMAIS : le moteur historique armait ici. Plus jamais.
    Mêmes bougies, mêmes zones, mais aucune cassure → zéro ordre."""
    # La cassure a eu lieu (bougie 13) mais le prix N'EST PAS ENCORE REVENU : c'est exactement le
    # moment où l'ancien moteur posait sa limite « en avance » sur la zone.
    avant_retest = ACHAT[:16]
    _, _, setups = _map(avant_retest, LTF_REACTION, retest_enforce=True)
    assert setups == [], "poser avant le retour du prix = front-runner la zone (§1)"
    # Et la preuve que c'est bien la RÈGLE qui a changé, pas les données : sur ces mêmes bougies,
    # l'ancienne règle, elle, arme.
    _, _, ancien = _map(avant_retest, LTF_REACTION, retest_enforce=False)
    assert len(ancien) >= 1, "l'ancien moteur armait bien ici — c'est le défaut corrigé"


def test_integration_les_poi_de_contexte_restent_cartographies():
    """La carte des POI continue d'exister (contexte, mesure, affichage) — elle n'arme simplement
    plus rien par elle-même. Perdre la carte reviendrait à devenir aveugle."""
    _, kept, _ = _map(ACHAT, LTF_REACTION, retest_enforce=True)
    assert any(z.status == "contexte_retest" for z in kept)


def test_integration_pas_de_scenario_b_en_mode_retest():
    """§11 : l'ordre STOP sur cassure, c'est chasser le prix. Interdit en mode retest."""
    _, _, setups = _map(ACHAT, LTF_REACTION, retest_enforce=True, scenario_b=True)
    assert all((s.meta or {}).get("scenario") != "B" for s in setups)
    assert all((s.meta or {}).get("order_kind") == "limit" for s in setups)


def test_integration_la_zone_mitigee_ne_tue_plus_le_retest():
    """Contradiction résolue : « zone vierge » et « attendre le retour du prix » ne peuvent pas être
    vraies en même temps. Le retest EST la touche — sinon la règle s'annulerait elle-même."""
    _, _, setups = _map(ACHAT, LTF_REACTION, retest_enforce=True)
    assert setups, "une zone touchée par son propre retest doit rester armable"


def test_integration_la_raison_du_silence_est_dite():
    """« Pourquoi il n'y a pas de trade » doit être LISIBLE dans le biais publié, pas déduit."""
    plat = _bars([(100, 101, 99, 100)] * 25)
    bias, _, setups = _map(plat, LTF_REACTION, retest_enforce=True)
    assert setups == []
    assert "retest" in bias.note
    assert "|" not in bias.note      # l'EA découpe BIAS_<SYM>.txt sur les barres verticales


# ── OBJECTIF JOURNALIER : le réglage doit VRAIMENT être pilotable (défaut trouvé le 19/08) ──────

def test_objectif_journalier_est_reellement_chargeable(tmp_path, monkeypatch):
    """RÉGRESSION : `strategy_daily_target_pct` était lu par le runner mais jamais chargé par
    _brain_overrides — le réglage « pilotable à chaud » retombait toujours sur 1 %, en silence.
    Avec 2 % de risque par trade, UN SEUL gain suffisait alors à éteindre la journée."""
    import json
    import os
    from orderflow.config import settings
    from orderflow.strategy import runner

    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    os.makedirs(tmp_path / "tg_bridge", exist_ok=True)
    (tmp_path / "tg_bridge" / "BRAIN_OVERRIDES.json").write_text(
        json.dumps({"strategy_daily_target_pct": 20.0}), encoding="utf-8")
    runner._brain_ov_cache["ts"] = 0.0
    assert runner._brain_overrides().get("strategy_daily_target_pct") == 20.0

    # hors bornes → IGNORÉ, on retombe sur le défaut (jamais un réglage absurde par accident)
    (tmp_path / "tg_bridge" / "BRAIN_OVERRIDES.json").write_text(
        json.dumps({"strategy_daily_target_pct": 0.01}), encoding="utf-8")
    runner._brain_ov_cache["ts"] = 0.0
    assert "strategy_daily_target_pct" not in runner._brain_overrides()


def test_la_porte_objectif_du_jour_bloque_bien_a_son_seuil():
    """La porte elle-même : +2 % de gain avec un objectif à 1 % coupe la journée ; à 20 % non."""
    from orderflow.strategy import risk_guards
    assert risk_guards.evaluate_zone(0.0, 2.0, 0, daily_target_pct=1.0) == (True, "BLOCK_DAILY_TARGET")
    assert risk_guards.evaluate_zone(0.0, 2.0, 0, daily_target_pct=20.0) == (False, "")


def test_perte_du_jour_est_reellement_pilotable(tmp_path, monkeypatch):
    """SYMÉTRIQUE du défaut d'objectif : la perte du jour était en DUR à 2 %. Avec 2 % de risque
    par trade, UNE SEULE perte fermait la journée — l'échelle progressive n'aurait jamais pu
    redescendre d'un palier après une mauvaise journée, elle serait restée bloquée."""
    import json
    import os
    from orderflow.config import settings
    from orderflow.strategy import runner, risk_guards

    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    os.makedirs(tmp_path / "tg_bridge", exist_ok=True)
    (tmp_path / "tg_bridge" / "BRAIN_OVERRIDES.json").write_text(
        json.dumps({"strategy_daily_stop_pct": 6.0, "strategy_risk_pct_base": 2.0}),
        encoding="utf-8")
    runner._brain_ov_cache["ts"] = 0.0
    ov = runner._brain_overrides()
    assert ov["strategy_daily_stop_pct"] == 6.0
    assert ov["strategy_risk_pct_base"] == 2.0

    # la porte : -2 % ne ferme plus la journée quand le plafond vaut 6 % (= 3 pertes, charte)
    assert risk_guards.evaluate_zone(2.0, 0.0, 0, daily_stop_pct=2.0) == (True, "BLOCK_DAILY_LOSS")
    assert risk_guards.evaluate_zone(2.0, 0.0, 0, daily_stop_pct=6.0) == (False, "")
    assert risk_guards.evaluate_zone(6.0, 0.0, 0, daily_stop_pct=6.0) == (True, "BLOCK_DAILY_LOSS")


def test_risque_hors_bornes_est_ignore(tmp_path, monkeypatch):
    """Un risque absurde ne doit JAMAIS passer par accident : hors bornes = défaut config."""
    import json
    import os
    from orderflow.config import settings
    from orderflow.strategy import runner

    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    os.makedirs(tmp_path / "tg_bridge", exist_ok=True)
    for absurde in (0.0, 50.0, -3.0, True):
        (tmp_path / "tg_bridge" / "BRAIN_OVERRIDES.json").write_text(
            json.dumps({"strategy_risk_pct_base": absurde}), encoding="utf-8")
        runner._brain_ov_cache["ts"] = 0.0
        assert "strategy_risk_pct_base" not in runner._brain_overrides(), absurde
