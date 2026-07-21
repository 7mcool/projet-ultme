"""Moteur RANGE **fidèle aux cours** — OBSERVATION PURE, jamais armé, jamais notifié, jamais au feed.

POURQUOI CE MODULE EXISTE
-------------------------
Quand le Jour est en range, `bias.compute_bias` pose un VETO et l'instrument devient muet : zéro zone
cartographiée, zéro setup. Cette porte **n'est enseignée nulle part** — le code l'admet lui-même
(`bias.py:44-47`). Elle coûte aujourd'hui le silence de 4 instruments sur 16.

Les cours, eux, ne disent pas « ne rien faire ». Ils décrivent une méthode en 8 étapes, et elle
**DESCEND d'unité de temps, elle ne monte pas** :

 1. **Borner le range sur le TF supérieur** — « le range se définit TOUJOURS sur le TF supérieur […]
    on le divise 0 % / 25 % / 50 % / 75 % / 100 % » (`DEEP_SMART_MONEY_CONCEPTS.md:327`). Les bornes
    sont de la liquidité EXTERNE (`:200`).
 2. **Renoncer au biais** — §3.6 s'intitule littéralement « Trader SANS biais » : « quand on n'arrive
    pas à déterminer la direction, on renonce à la prédire et on se rabat sur une chose fiable : une
    zone qui peut faire réagir le prix » (`:129`).
 3. **Attendre le prix À UNE BORNE** — « on attend le prix à la borne basse du range avant d'aller en
    M15 chercher la confirmation » (`:331`).
 4. **Descendre d'unité de temps** — « si le HTF ne montre pas de manipulation dans la zone,
    descendre en TF inférieur (H1/M15/M5) pour trouver la manipulation locale » (`:174`) ;
    « on descend progressivement H4 → H1 → M30 → M15 » (`DEEP_FORMATION_SMC_ICT.md:634-639`).
 5. **Sweep de la borne PUIS cassure de structure** — « ramasser la liquidité PUIS casser la
    structure avec le corps → confirmation que la manipulation est finie » (`SMC:460`) ; « une casse
    n'est valide QUE si c'est un displacement » (`ICT:175`).
 6. **Entrer, SL au-delà du sweep, TP à l'equilibrium** (`SMC:725` ; `ICT:544` « viser le DOL le plus
    PROCHE, l'equilibrium »).
 7. **Pilotage mode range** : risque très faible, PAS de breakeven, arrêt après ~3 pertes
    (`DEEP_ALTI_DAYTRADER_PRO.md:492-501`, `:344`).
 8. Ce que le corpus **interdit** : prédire de quel côté ça casse (`SMC:186`,
    `LA_METHODE_FORMATIONS.md:492`). On ne code donc PAS un prédicteur : on code un **détecteur
    d'événement** — le sweep a-t-il eu lieu, la structure a-t-elle cassé.

CONTRADICTION ASSUMÉE, NON MASQUÉE
----------------------------------
`DEEP_ALTI_DAYTRADER_PRO.md:513` dit l'inverse de `SMC:331` : « zone de trade = MILIEU du range,
éviter d'entrer près des bornes ». Deux formateurs, deux doctrines. Aucune autorité ne tranche —
seule la mesure le peut. C'est pourquoi ce module produit **deux bras comparables** (`A_bornes` et
`C_obstacle`) au lieu de choisir à la place de l'utilisateur.

CE MODULE NE DÉCIDE RIEN. Les setups produits portent leur propre tag, ne sont jamais armés, ne
partent jamais dans un feed POI ni sur Telegram : ils existent pour qu'on puisse répondre, dans
quelques semaines et avec des chiffres, à « ce veto coûte-t-il ou rapporte-t-il ? ».
"""
from __future__ import annotations

from .entry import atr as _atr
from .structure import detect_bos, find_swings, market_bias
from .types import Setup

#: Tag des setups produits ici — distinct de RANGE_SHADOW (l'ancien moteur, gardé comme référence).
RANGE_COURS_TAG = "RANGE_COURS_SHADOW"

#: Les deux bras comparés. `A_bornes` = séquence complète des cours (sweep + cassure confirmés).
#: `C_obstacle` = §3.6 « trader sans biais » : le prix est à une borne, on note la réaction possible
#: sans exiger la manipulation. Ils répondent à la contradiction SMC:331 / DTP:513.
BRAS_BORNES = "A_bornes"
BRAS_OBSTACLE = "C_obstacle"

#: Largeur des quartiles extrêmes du découpage 0/25/50/75/100 des cours (SMC:327).
QUARTILE = 0.25


#: Nombre de bougies du TF supérieur servant à borner le range.
#: ⚠️ CE CHIFFRE N'EST PAS DANS LES COURS — le corpus dit « le range se définit sur le TF supérieur »
#: (SMC:327) sans jamais donner de profondeur. C'est donc un CHOIX DE MISE EN ŒUVRE, assumé et
#: exposé, pas une règle. Il a été posé après mesure : sur 400 bougies D1 (466 jours), le « range »
#: de XAUUSD couvrait **61,7 % du prix** — ce n'est plus une consolidation, c'est tout l'historique,
#: et la « position dans le range » n'y voulait plus rien dire. Mesuré le 21/07 :
#:   fenêtre 400 → 61,7 % | 120 → 32,3 % | 60 → 16,3 % | 30 → 7,0 %.
#: 60 bougies D1 ≈ 3 mois : assez long pour contenir une vraie consolidation, assez court pour que
#: les bornes soient encore d'actualité. À rejuger par la mesure, comme tout le reste.
FENETRE_RANGE_DEFAUT = 60


def borner_range(bars: list, lb: int = 2, fenetre: int = FENETRE_RANGE_DEFAUT) -> dict | None:
    """Étape 1 — bornes du range sur le TF supérieur, avec son découpage en quartiles. PURE.

    Le range est délimité par les pivots : plus haut et plus bas des swings **validés**, sur les
    `fenetre` dernières bougies (cf. FENETRE_RANGE_DEFAUT : ce n'est pas une règle des cours).
    On refuse de rendre un range dégénéré (hauteur nulle) plutôt que de fabriquer des bornes.
    Rend {lo, hi, mid, hauteur, q25, q75} ou None."""
    if fenetre and fenetre > 0:
        bars = bars[-fenetre:]
    swings = find_swings(bars, lb)
    hauts = [s.price for s in swings if s.kind == "high"]
    bas = [s.price for s in swings if s.kind == "low"]
    if not hauts or not bas:
        return None
    hi, lo = max(hauts), min(bas)
    hauteur = hi - lo
    if hauteur <= 0:
        return None
    return {"lo": round(lo, 8), "hi": round(hi, 8), "mid": round((hi + lo) / 2.0, 8),
            "hauteur": round(hauteur, 8),
            "q25": round(lo + QUARTILE * hauteur, 8), "q75": round(hi - QUARTILE * hauteur, 8)}


def position_dans_range(prix: float, rng: dict) -> float:
    """Position du prix dans le range, 0 = borne basse, 1 = borne haute. PURE.
    Bornée à [0, 1] : un prix sorti du range n'a pas de « position » au-delà de ses extrêmes."""
    h = rng["hi"] - rng["lo"]
    if h <= 0:
        return 0.5
    return max(0.0, min(1.0, (prix - rng["lo"]) / h))


def borne_atteinte(prix: float, rng: dict) -> str | None:
    """Étape 3 — le prix est-il DANS un quartile extrême ? 'bas' / 'haut' / None. PURE.

    C'est la condition d'attente des cours : « on attend le prix à la borne basse du range AVANT
    d'aller en M15 chercher la confirmation » (SMC:331). Tant qu'on est au milieu, il n'y a rien à
    faire — et c'est précisément là que DTP:513 dit le contraire, d'où les deux bras."""
    if prix <= rng["q25"]:
        return "bas"
    if prix >= rng["q75"]:
        return "haut"
    return None


def manipulation_terminee(ltf_bars: list, niveau: float, direction: int,
                          lb: int = 2, lookback: int = 8) -> dict:
    """Étapes 4+5 — sur l'UT INFÉRIEURE : la borne a-t-elle été balayée, puis la structure a-t-elle
    cassé dans notre sens ? PURE.

    Les deux termes des cours, dans l'ordre :
      1. le prix TRAVERSE le niveau puis CLÔTURE au-delà (« la clôture doit être AU-DELÀ du niveau,
         pas en-deçà », ICT:446) ;
      2. il CASSE ensuite la structure avec le corps (SMC:460), ce que `detect_bos` mesure déjà avec
         son exigence de displacement (ICT:175 : « une casse n'est valide QUE si c'est un
         displacement »).

    `direction` = sens du setup envisagé (1 achat après balayage des bas, -1 vente après balayage
    des hauts). Rend {sweep, extreme, cassure, complet} — jamais un booléen nu : c'est le niveau
    réellement balayé qui donne son sens à la mesure."""
    out = {"sweep": False, "extreme": None, "cassure": False, "complet": False}
    if not ltf_bars:
        return out
    recentes = ltf_bars[-lookback:]
    for b in recentes:
        traverse = (b.low < niveau) if direction > 0 else (b.high > niveau)
        reintegre = (b.close > niveau) if direction > 0 else (b.close < niveau)
        if traverse and reintegre:
            out["sweep"] = True
            ext = b.low if direction > 0 else b.high
            if out["extreme"] is None or (direction > 0 and ext < out["extreme"]) \
                    or (direction < 0 and ext > out["extreme"]):
                out["extreme"] = round(float(ext), 8)
    if out["sweep"]:
        out["cassure"] = detect_bos(ltf_bars, find_swings(ltf_bars, lb), direction) is not None
    out["complet"] = bool(out["sweep"] and out["cassure"])
    return out


def _setup(ins, bras: str, direction: str, entry: float, sl: float, tp: float, atr_val: float,
           rng: dict, bd: str, bh: str, ltf_tf: str, extra: dict,
           fenetre: int = FENETRE_RANGE_DEFAUT) -> Setup | None:
    """Fabrique un setup d'OBSERVATION. None si la géométrie n'est pas saine (jamais de plan bancal)."""
    risque = abs(entry - sl)
    if risque <= 0 or abs(tp - entry) <= 0:
        return None
    fp = f"RC:{bras}:{ins.symbol}:{direction}:{round(entry, ins.digits)}:{round(sl, ins.digits)}"
    meta = {
        "engine": "range_cours", "bras": bras, "shadow_only": True,
        "range_lo": rng["lo"], "range_hi": rng["hi"], "range_mid": rng["mid"],
        "range_hauteur": rng["hauteur"], "ltf": ltf_tf,
        # Hauteur du range rapportée à l'ATR : un « range » de 30 ATR n'est pas une consolidation,
        # c'est une tendance mal étiquetée. ANNOTÉ, jamais filtré — c'est la mesure qui dira si ce
        # ratio sépare les bons ranges des mauvais (« range dangereux », DTP:522-523).
        "range_hauteur_atr": (round(rng["hauteur"] / atr_val, 2) if atr_val > 0 else None),
        "range_fenetre_bougies": fenetre,
        # Pilotage mode range des cours (DTP:492-501, :344) : annoté ici, jamais appliqué —
        # ce moteur ne pose aucun ordre. C'est la consigne qu'il faudrait suivre s'il était armé.
        "pilotage_cours": {"risque": "tres faible", "breakeven": "INTERDIT en range (DTP:344)",
                           "arret_apres_pertes": 3},
    }
    meta.update(extra)
    return Setup(
        symbol=ins.symbol, instrument_class=ins.klass, tf="H4", kind="RANGE", side=(
            "demand" if direction == "long" else "supply"),
        direction=direction, zone_id=fp, entry=round(entry, 8), sl=round(sl, 8), tp=round(tp, 8),
        rr=round(abs(tp - entry) / risque, 3), atr=round(atr_val, 8), risk_pct=1.0,
        bias_d1=bd, bias_h4=bh,
        pd_side=("discount" if direction == "long" else "premium"),
        fib_pos=round(position_dans_range(entry, rng), 4),
        swept=bool(extra.get("sweep")), confirm_mode=f"range_cours:{bras}",
        confirm_score=(1.0 if extra.get("complet") else 0.0), guard_reason="",
        fingerprint=fp, tag=RANGE_COURS_TAG, meta=meta)


def setups_range_cours(ins, d1: list, htf: list, ltf: list, ltf_tf: str = "M15",
                       lb: int = 2, sl_buffer_atr: float = 0.25,
                       fenetre: int = FENETRE_RANGE_DEFAUT) -> list[Setup]:
    """Les 8 étapes des cours, dans l'ordre. Rend des setups d'OBSERVATION (0, 1 ou 2).

    `htf` = unité de temps qui porte le range (D1 pour un instrument dont le Jour est en range).
    `ltf` = unité inférieure où l'on va chercher la manipulation locale (M15 par défaut).

    Rend [] si : pas de range bornable, prix au milieu du range (rien à faire — c'est la méthode,
    pas un échec), ou géométrie non saine. Aucun setup n'est produit « pour en produire »."""
    rng = borner_range(htf, lb, fenetre)
    if not rng or not htf:
        return []
    prix = htf[-1].close
    borne = borne_atteinte(prix, rng)
    if borne is None:
        return []                      # étape 3 non franchie : on attend, et c'est normal
    a = _atr(htf, 14)
    if a <= 0:
        return []
    bd = market_bias(find_swings(d1, lb)) if d1 else "range"
    bh = market_bias(find_swings(htf, lb))
    direction = "long" if borne == "bas" else "short"
    dirn = 1 if borne == "bas" else -1
    niveau = rng["lo"] if borne == "bas" else rng["hi"]
    manip = manipulation_terminee(ltf, niveau, dirn, lb)
    commun = {"borne": borne, "niveau_borne": niveau,
              "pos_in_range": round(position_dans_range(prix, rng), 4),
              "sweep": manip["sweep"], "cassure_apres": manip["cassure"],
              "complet": manip["complet"], "extreme_sweep": manip["extreme"]}
    out: list[Setup] = []

    # ── BRAS A — la séquence COMPLÈTE des cours : sweep de la borne PUIS cassure de structure.
    # SL au-delà de la mèche de manipulation (SMC:716 « SL au-delà du high/low de manipulation »),
    # TP à l'EQUILIBRIUM du range (ICT:544 « viser le DOL le plus PROCHE »), pas 1R.
    if manip["complet"] and manip["extreme"] is not None:
        sl = manip["extreme"] - sl_buffer_atr * a if dirn > 0 else manip["extreme"] + sl_buffer_atr * a
        s = _setup(ins, BRAS_BORNES, direction, prix, sl, rng["mid"], a, rng, bd, bh, ltf_tf,
                   dict(commun, tp_kind="equilibrium"), fenetre)
        if s:
            out.append(s)

    # ── BRAS C — « trader SANS biais » (SMC:129) : le prix est à une borne, on note la réaction
    # possible SANS exiger que la manipulation soit constatée. C'est l'autre lecture du corpus, et
    # c'est elle qui répond à la contradiction DTP:513. SL sous la borne, TP à l'equilibrium.
    sl_c = niveau - sl_buffer_atr * a if dirn > 0 else niveau + sl_buffer_atr * a
    s_c = _setup(ins, BRAS_OBSTACLE, direction, prix, sl_c, rng["mid"], a, rng, bd, bh, ltf_tf,
                 dict(commun, tp_kind="equilibrium"), fenetre)
    if s_c:
        out.append(s_c)
    return out
