"""SÉQUENCE CASSURE → RETEST → LIQUIDITÉ → RÉACTION — PUR (aucune I/O, aucune horloge).

Applique les INJONCTIONS DE CORRECTION de l'utilisateur (2026-08-17). Ce module existe parce que le
moteur historique faisait exactement ce que ces injonctions interdisent : il armait une limite dès
qu'une zone du bon sens existait et que le prix s'en approchait — **avant** toute cassure, sans
jamais exiger de prise de liquidité, et avec un stop calé sur le bord de la zone.

Les quinze règles, et où elles vivent ici :

  §1  jamais de limite avant cassure CONFIRMÉE PAR CLÔTURE ......... `cassure_confirmee`
  §2  attendre la vraie cassure de structure ....................... `cassure_confirmee`
  §3  la liquidité est une condition OBLIGATOIRE ................... `liquidite_balayee`
  §4  ne pas confondre zone cassée et zone d'entrée ................ `zone_apres_cassure`
  §5  le retest doit être CONFIRMÉ (retour + balayage + rejet) ..... `retest_atteint`, `reaction_confirmee`
  §6  le SL jamais sur la zone cassée .............................. `invalidation`
  §7  zone ≠ liquidité ≠ invalidation (trois objets distincts) ..... trois champs séparés du verdict
  §8  Fibonacci = confluence, jamais un déclencheur ................ ABSENT de ce module, par construction
  §9  ordre prioritaire des conditions ............................. `sequence_retest` (ordre littéral)
  §10 annulation automatique du setup .............................. `RAISONS_ANNULATION` + `build_entry_retest`
  §11 ne pas chasser le prix ....................................... `build_entry_retest` (jamais d'entrée au-dessus du marché)
  §12 validation multi-timeframe ................................... `bars` = UT de cassure, `ltf_bars` = UT d'exécution
  §13 règle fondamentale BUY LIMIT ................................. `sequence_retest` (les 7 termes)
  §14 règle fondamentale SELL LIMIT ................................ idem, en miroir
  §15 « ne pas prédire le retest, attendre sa confirmation » ....... aucun terme n'est supposé : tous sont CONSTATÉS

HONNÊTETÉ (charte, section « ancrage honnête »). Cette séquence est FIDÈLE aux injonctions reçues.
Elle n'est PAS mesurée : au 2026-08-19 aucun chiffre ne dit qu'elle gagne. Ce qui est mesuré, c'est
que l'ancienne règle ne gagnait pas (−0,013 R sur 1 339 trades résolus, et −0,167 R sur les 12
trades XAUUSD). Durcir les conditions RÉDUIT mécaniquement le nombre de trades ; cela ne crée pas
un avantage par soi-même. Le seul verdict viendra de la mesure.

Toutes les fonctions sont pures et déterministes : mêmes bougies → même verdict. C'est ce qui rend
la règle testable et la mesure reproductible.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .structure import _alt, _break_index, detect_bos, displacement_ratio, find_swings
from .types import Bar, Swing, Zone
from .zones import find_fvg


# ── §10 : les raisons d'annulation, nommées une fois pour toutes ────────────────────────────────
# Chacune est un ÉTAT CONSTATÉ, jamais une supposition. Le libellé part tel quel dans le journal et
# dans le message Telegram : l'utilisateur doit pouvoir lire POURQUOI un plan n'existe pas.
RAISONS_ANNULATION: dict[str, str] = {
    "cassure_absente":      "aucune cassure de structure confirmée par une clôture de corps",
    "cassure_non_confirmee": "le niveau a été dépassé en mèche seulement — pas de clôture au-delà",
    "reintegration_forte":  "le prix a cassé puis RÉINTÉGRÉ franchement l'ancienne structure",
    "zone_absente":         "aucune zone n'a été créée par la cassure (pas de bougie de base)",
    "retest_absent":        "le prix n'est pas revenu sur la zone créée par la cassure",
    "liquidite_non_prise":  "la liquidité attendue n'a pas été balayée (condition obligatoire §3)",
    "reaction_absente":     "le prix est dans la zone mais n'a montré ni rejet ni reprise de structure",
    "structure_opposee":    "la structure opposée est apparue avant l'entrée",
    "invalidation_atteinte": "le niveau d'invalidation a déjà été atteint",
    "tp_sans_retest":       "le prix a atteint l'objectif sans jamais déclencher le retest",
    "rr_insuffisant":       "le rapport risque/rendement est devenu insuffisant",
    "prix_devant_zone":     "le prix a dépassé la zone : entrer maintenant serait chasser le prix (§11)",
    "stop_absurde":         "la distance d'invalidation est hors des bornes de prudence",
    "marche_en_range":      "le marché est en range, sans direction claire",
}


@dataclass(slots=True)
class Cassure:
    """§2 : une cassure CONSTATÉE. Elle n'existe que si une bougie a CLÔTURÉ son corps au-delà d'un
    pivot de structure. `niveau` est le pivot cassé — c'est lui l'« ancienne résistance/support »
    du §4, celui qu'il est INTERDIT d'utiliser comme niveau d'entrée."""
    niveau: float
    bar_idx: int
    ts: int
    close: float
    displacement: float
    pivot_idx: int

    def as_dict(self) -> dict:
        return {"niveau": round(self.niveau, 8), "bar_idx": self.bar_idx, "ts": self.ts,
                "close": round(self.close, 8), "displacement": round(self.displacement, 3),
                "pivot_idx": self.pivot_idx}


@dataclass(slots=True)
class Verdict:
    """Le résultat complet de la séquence. `ok` n'est vrai que si les SEPT termes du §13/§14 sont
    réunis. `etape` dit jusqu'où on est allé — c'est ce qui permet de raconter honnêtement à
    l'utilisateur ce qui manque, au lieu d'un simple « aucun signal »."""
    ok: bool = False
    etape: str = "biais"
    raison: str = ""
    cassure: dict | None = None
    zone: Zone | None = None
    niveau_casse: float | None = None
    liquidite: dict | None = None
    invalidation: dict | None = None
    reaction: dict | None = None
    retest: dict | None = None
    termes: dict = field(default_factory=dict)

    def as_meta(self) -> dict:
        """Ce qui part en base et dans le message. Les TROIS objets du §7 restent SÉPARÉS :
        la zone (où le prix peut réagir), la liquidité (où le marché va chercher les ordres),
        l'invalidation (où le scénario devient faux). Jamais fusionnés."""
        return {
            "retest_ok": self.ok,
            "retest_etape": self.etape,
            "retest_raison": self.raison,
            "retest_cassure": self.cassure,
            "retest_niveau_casse": (round(self.niveau_casse, 8)
                                    if self.niveau_casse is not None else None),
            "retest_liquidite": self.liquidite,
            "retest_invalidation": self.invalidation,
            "retest_reaction": self.reaction,
            "retest_retest": self.retest,
            "retest_termes": self.termes,
        }


# ── §1 / §2 — LA CASSURE ────────────────────────────────────────────────────────────────────────

def cassure_confirmee(bars: list[Bar], swings: list[Swing], direction: int,
                      min_disp: float = 0.50, lookback_pivots: int = 3) -> Cassure | None:
    """La cassure la PLUS RÉCENTE, confirmée par une CLÔTURE DE CORPS au-delà d'un pivot.

    direction 1 = on cherche la cassure d'un pivot HAUT (scénario d'achat) ; -1 = d'un pivot BAS.

    `min_disp` = part du dépassement dans l'amplitude de la bougie (displacement des cours) : une
    bougie qui ne dépasse que d'un cheveu n'est pas une cassure, c'est du bruit. `lookback_pivots`
    = nombre de derniers pivots examinés (mesure du 20/07 : k=1 ratait 95 % des cassures réelles,
    un pivot n'étant validé qu'après quelques bougies).

    Retourne None quand rien n'a cassé — c'est le cas NORMAL, et c'est ce qui interdit au moteur de
    poser quoi que ce soit (§1 : « NE JAMAIS placer un BUY LIMIT avant que la zone ciblée ait été
    clairement cassée »).
    """
    seq = _alt(swings)
    want = "high" if direction > 0 else "low"
    refs = [s for s in seq if s.kind == want]
    if not refs:
        return None
    meilleure: Cassure | None = None
    for ref in refs[-max(1, int(lookback_pivots)):]:
        idx = _break_index(bars, ref, direction, min_disp)
        if idx is None:
            continue
        if meilleure is not None and idx <= meilleure.bar_idx:
            continue                      # la cassure la plus RÉCENTE gouverne
        b = bars[idx]
        meilleure = Cassure(niveau=ref.price, bar_idx=idx, ts=int(b.ts), close=b.close,
                            displacement=displacement_ratio(b, ref.price, direction),
                            pivot_idx=ref.idx)
    return meilleure


def reintegration_forte(bars: list[Bar], zone: Zone, depuis_idx: int, direction: int) -> bool:
    """§10 : « le prix casse la zone mais réintègre FORTEMENT l'ancienne structure » → annulation.

    ⚠️ CORRIGÉ PAR LES TESTS. Première version : « une clôture repassée de l'autre côté du NIVEAU
    CASSÉ ». C'était faux, et les tests l'ont dit tout de suite — revenir clôturer sous une
    résistance cassée, c'est **la définition même du retest**. Cette version annulait donc tous les
    retests, c'est-à-dire exactement ce que les injonctions demandent d'attendre.

    La bonne frontière est la ZONE, pas la ligne : la cassure est démentie quand le prix clôture
    au-delà du DISTAL de la zone créée par l'impulsion — là, le postulat n'existe plus.

    Une seule clôture ne suffit pas : les cours (et le §5) décrivent la manipulation comme une
    sortie suivie d'une réintégration immédiate. Si la bougie suivante revient dans la zone, c'est
    un balayage, pas une invalidation — la zone SURVIT.
    """
    lo, hi = zone.zone_lo, zone.zone_hi
    for i in range(max(0, depuis_idx + 1), len(bars)):
        b = bars[i]
        dehors = (b.close < lo) if direction > 0 else (b.close > hi)
        if not dehors:
            continue
        nxt = bars[i + 1] if i + 1 < len(bars) else None
        if nxt is None:
            return False                      # cassure pas encore confirmée : on attend
        revenu = (nxt.close >= lo) if direction > 0 else (nxt.close <= hi)
        if not revenu:
            return True
    return False


# ── §4 — LA NOUVELLE ZONE CRÉÉE PAR LA CASSURE ──────────────────────────────────────────────────

def zone_apres_cassure(bars: list[Bar], cassure: Cassure, direction: int,
                       symbol: str = "", tf: str = "",
                       base_body_max: float = 0.50) -> Zone | None:
    """§2.4 / §4 : la zone d'entrée est celle que la CASSURE a CRÉÉE, pas l'ancienne ligne.

    C'est la « bougie de base » : la dernière bougie de sens OPPOSÉ juste avant l'impulsion qui a
    cassé. Pour un achat, la dernière bougie baissière avant la poussée haussière — l'endroit d'où
    les ordres sont réellement partis.

      proximal = bord du CORPS de la base (le premier prix que le retour touche) → niveau d'entrée
      distal   = mèche extrême de la base (au-delà = la zone n'a plus de sens)

    L'ancienne ligne cassée (`cassure.niveau`) n'entre PAS dans le calcul de l'entrée. Elle est
    conservée à part, comme repère du retest, exactement comme l'exige le §4 (« NE JAMAIS utiliser
    automatiquement l'ancienne ligne de résistance/support comme niveau d'entrée »).

    Retourne None si aucune bougie de base n'existe (cassure partie de nulle part) : mieux vaut pas
    de plan qu'un plan bâti sur une zone inventée.
    """
    base_idx = None
    for i in range(cassure.bar_idx - 1, -1, -1):
        b = bars[i]
        if direction > 0 and b.bearish:
            base_idx = i
            break
        if direction < 0 and b.bullish:
            base_idx = i
            break
    if base_idx is None:
        return None
    base = bars[base_idx]
    leg = bars[base_idx:cassure.bar_idx + 1]
    hi = max(x.high for x in leg)
    lo = min(x.low for x in leg)
    has_fvg = bool(find_fvg(bars[max(0, base_idx - 1):cassure.bar_idx + 2], direction))
    if direction > 0:
        side, proximal, distal = "demand", max(base.open, base.close), base.low
    else:
        side, proximal, distal = "supply", min(base.open, base.close), base.high
    z = Zone(symbol, tf, "OB", side, proximal=proximal, distal=distal,
             impulse_hi=hi, impulse_lo=lo, created_ts=int(base.ts),
             formed_ts=int(bars[cassure.bar_idx].ts), has_fvg=has_fvg, broke_opposite=True)
    if base.body_ratio >= base_body_max:
        z.status = "weak_base"            # corps trop gros : ce n'est pas une vraie base
    return z


# ── §5 — LE RETOUR DU PRIX SUR LA ZONE ──────────────────────────────────────────────────────────

def retest_atteint(bars: list[Bar], zone: Zone, depuis_idx: int) -> dict:
    """§2.5 / §5 : le prix est-il REVENU dans la zone après la cassure ?

    Constaté sur les bougies closes postérieures à la cassure : une seule mèche entrant dans la
    zone suffit à dire « le prix est revenu ». Tant que c'est faux, il n'y a rien à confirmer et
    rien à poser — c'est le §15 (« ne pas prédire le retest, attendre sa confirmation »).
    """
    for i in range(max(0, depuis_idx + 1), len(bars)):
        b = bars[i]
        if b.low <= zone.zone_hi and b.high >= zone.zone_lo:
            return {"ok": True, "bar_idx": i, "ts": int(b.ts),
                    "bougies_depuis_cassure": i - depuis_idx}
    return {"ok": False, "bar_idx": None, "ts": None, "bougies_depuis_cassure": None}


# ── §3 — LA LIQUIDITÉ, CONDITION OBLIGATOIRE ────────────────────────────────────────────────────

def niveaux_liquidite(swings: list[Swing], direction: int, avant_idx: int | None = None,
                      tol: float = 0.0, max_niveaux: int = 12) -> list[dict]:
    """§3 : les pools de liquidité PERTINENTS, listés avant toute entrée.

    Pour un ACHAT (direction 1) ce sont les CREUX : anciens creux structurels et equal lows (deux
    creux à moins de `tol` l'un de l'autre — les stops s'y empilent). Miroir pour une vente.

    ⚠️ CORRIGÉ À L'ÉCRITURE DES TESTS : une première version ne gardait que les pivots ANTÉRIEURS à
    la cassure. C'était faux au regard du §5, qui parle de « liquidité LOCALE » : le creux que le
    marché balaie pendant un retest est le plus souvent celui du premier repli, donc POSTÉRIEUR à
    la cassure. On garde donc tous les pivots ; la causalité (« le niveau existait avant d'être
    balayé ») est vérifiée bougie par bougie dans `liquidite_balayee`, ce qui est le bon endroit.
    `avant_idx=None` = tous les pivets connus.
    """
    want = "low" if direction > 0 else "high"
    pivots = [s for s in swings if s.kind == want
              and (avant_idx is None or s.idx <= avant_idx)]
    out: list[dict] = []
    for s in pivots:
        out.append({"prix": float(s.price), "type": "creux_structurel" if direction > 0
                    else "sommet_structurel", "idx": s.idx})
    if tol > 0:
        for i in range(len(pivots)):
            for j in range(i + 1, len(pivots)):
                if abs(pivots[i].price - pivots[j].price) <= tol:
                    out.append({"prix": (pivots[i].price + pivots[j].price) / 2.0,
                                "type": "equal_lows" if direction > 0 else "equal_highs",
                                "idx": max(pivots[i].idx, pivots[j].idx)})
    # les plus récents d'abord : ce sont les pools que le marché a encore en vue
    out.sort(key=lambda d: d["idx"], reverse=True)
    return out[:max_niveaux]


def liquidite_balayee(bars: list[Bar], niveaux: list[dict], direction: int,
                      depuis_idx: int) -> dict:
    """§3 / §5 : la liquidité a-t-elle été RAMASSÉE, puis rejetée ?

    Un balayage = la mèche TRAVERSE le niveau et la bougie CLÔTURE de l'autre côté (réintégration).
    C'est le seul motif que les cours acceptent comme « le marché a pris les stops puis est
    reparti ». Une clôture au-delà du niveau n'est pas un balayage : c'est une cassure.

    On retient le balayage le PLUS PROFOND : c'est celui qui a ramassé le plus d'ordres, et son
    extrême (`extreme`) est le point sous lequel le scénario devient faux — la base du §6.

    `ok=False` = pas d'entrée. Le §3 est explicite : « Une entrée sans analyse de la liquidité doit
    être considérée comme INVALIDE ».
    """
    vide = {"ok": False, "niveau": None, "type": None, "extreme": None, "bar_idx": None,
            "profondeur": 0.0, "bougies_depuis": None}
    if not niveaux:
        return vide
    meilleur = None
    for i in range(max(0, depuis_idx + 1), len(bars)):
        b = bars[i]
        for niv in niveaux:
            # CAUSALITÉ : un niveau ne peut être balayé que s'il EXISTAIT déjà. Sans ce test, un
            # creux formé par la bougie de balayage elle-même se « balaierait » lui-même.
            if niv["idx"] >= i:
                continue
            lvl = niv["prix"]
            traverse = (b.low < lvl) if direction > 0 else (b.high > lvl)
            reintegre = (b.close > lvl) if direction > 0 else (b.close < lvl)
            if not (traverse and reintegre):
                continue
            profondeur = (lvl - b.low) if direction > 0 else (b.high - lvl)
            if meilleur is None or profondeur > meilleur["profondeur"]:
                meilleur = {"ok": True, "niveau": round(float(lvl), 8), "type": niv["type"],
                            "extreme": round(float(b.low if direction > 0 else b.high), 8),
                            "bar_idx": i, "profondeur": round(float(profondeur), 8),
                            "bougies_depuis": len(bars) - 1 - i}
    return meilleur or vide


# ── §5 — LA RÉACTION, SUR L'UT D'EXÉCUTION ──────────────────────────────────────────────────────

def reaction_confirmee(ltf_bars: list[Bar] | None, zone: Zone, direction: int,
                       lookback: int = 8, min_body: float = 0.35,
                       exiger_reprise: bool = True) -> dict:
    """§5 / §12 : le prix a-t-il REJETÉ la zone, puis REPRIS la structure sur l'UT d'exécution ?

    Deux termes, tous deux constatés sur bougies closes :
      1. REJET   — une bougie touche la zone et clôture dans le sens du trade, corps ≥ `min_body`
                   de son amplitude (un doji qui traîne dans la zone ne rejette rien) ;
      2. REPRISE — une cassure de structure sur l'UT d'exécution, dans le sens du trade, APRÈS le
                   rejet. C'est le « le marché montre qu'il a absorbé la liquidité » du §3.

    Le §12 est respecté par construction : cette fonction ne voit QUE l'UT basse et ne peut donc
    jamais contredire la structure haute — elle ne fait qu'affiner l'entrée.
    """
    vide = {"ok": False, "rejet": False, "reprise": False, "score": 0.0, "bar_idx": None,
            "raison": "pas de bougies d'exécution"}
    if not ltf_bars:
        return vide
    recent = ltf_bars[-lookback:] if lookback > 0 else list(ltf_bars)
    base = len(ltf_bars) - len(recent)
    rejet_idx = None
    score = 0.0
    for i, b in enumerate(recent):
        touche = b.low <= zone.zone_hi and b.high >= zone.zone_lo
        if not touche:
            continue
        if direction > 0 and b.bullish and b.close > zone.zone_lo and b.body_ratio >= min_body:
            rejet_idx, score = base + i, round(b.body_ratio, 3)
            break
        if direction < 0 and b.bearish and b.close < zone.zone_hi and b.body_ratio >= min_body:
            rejet_idx, score = base + i, round(b.body_ratio, 3)
            break
    if rejet_idx is None:
        return {**vide, "raison": "aucun rejet franc de la zone sur l'UT d'exécution"}
    if not exiger_reprise:
        return {"ok": True, "rejet": True, "reprise": False, "score": score,
                "bar_idx": rejet_idx, "raison": "rejet franc (reprise non exigée)"}
    apres = ltf_bars[rejet_idx:]
    bos = detect_bos(apres, find_swings(apres), direction, lookback_pivots=3)
    if bos is None:
        return {"ok": False, "rejet": True, "reprise": False, "score": score,
                "bar_idx": rejet_idx,
                "raison": "rejet constaté mais la structure n'a pas encore repris"}
    return {"ok": True, "rejet": True, "reprise": True, "score": score,
            "bar_idx": rejet_idx, "bos_ltf_idx": rejet_idx + bos,
            "raison": "rejet + reprise de structure sur l'UT d'exécution"}


# ── §6 / §7 — L'INVALIDATION (≠ la zone, ≠ la liquidité) ────────────────────────────────────────

def invalidation(zone: Zone, liq: dict, bars: list[Bar], swings: list[Swing], direction: int,
                 atr_val: float, buffer_atr: float = 0.20, depuis_idx: int = 0) -> dict:
    """§6 / §7 : OÙ le scénario devient RÉELLEMENT faux — jamais « quelques points sous la zone ».

    Pour un ACHAT, l'invalidation est le plus BAS des points suivants, puis on descend encore d'un
    tampon anti-mèche :
      - l'extrême du balayage de liquidité (§6 : « sous la liquidité ayant été balayée ») ;
      - le dernier creux structurel pertinent postérieur à la cassure (§6) ;
      - le distal de la zone (borne de dernier recours : sous la zone, le postulat n'existe plus).

    Le tampon est calculé sur l'ATR de l'UT d'exécution (§6 : « le buffer peut être calculé
    dynamiquement avec l'ATR »), jamais en points fixes.

    Retourne le prix ET sur quoi il s'appuie : l'utilisateur doit pouvoir lire « mon stop est sous
    le balayage » et non « mon stop est sous la zone ». Ce sont deux objets différents (§7).
    """
    candidats: list[tuple[str, float]] = [("zone_distal", float(zone.distal))]
    if liq.get("ok") and liq.get("extreme") is not None:
        candidats.append(("liquidite_balayee", float(liq["extreme"])))
    want = "low" if direction > 0 else "high"
    struct = [s for s in swings if s.kind == want and s.idx >= depuis_idx]
    if struct:
        ref = min(struct, key=lambda s: s.price) if direction > 0 else max(struct, key=lambda s: s.price)
        candidats.append(("creux_structurel" if direction > 0 else "sommet_structurel",
                          float(ref.price)))
    if direction > 0:
        base, prix = min(candidats, key=lambda c: c[1])
    else:
        base, prix = max(candidats, key=lambda c: c[1])
    buf = max(0.0, float(buffer_atr)) * max(0.0, float(atr_val))
    sl = prix - buf if direction > 0 else prix + buf
    return {"prix": round(sl, 8), "reference": round(prix, 8), "base": base,
            "buffer": round(buf, 8), "buffer_atr": round(float(buffer_atr), 3)}


def invalidation_deja_atteinte(bars: list[Bar], prix_invalidation: float, direction: int,
                               depuis_idx: int) -> bool:
    """§10 : « le niveau d'invalidation est atteint » → le plan n'existe plus. Constaté sur les
    CLÔTURES (une mèche qui perce n'invalide pas : c'est précisément la chasse aux stops que le
    tampon du §6 est censé absorber)."""
    for i in range(max(0, depuis_idx), len(bars)):
        b = bars[i]
        if direction > 0 and b.close < prix_invalidation:
            return True
        if direction < 0 and b.close > prix_invalidation:
            return True
    return False


# ── §9 — L'ORDRE PRIORITAIRE DES CONDITIONS ─────────────────────────────────────────────────────

def sequence_retest(bars: list[Bar], ltf_bars: list[Bar] | None, direction: int,
                    atr_val: float, symbol: str = "", tf: str = "",
                    lb: int = 2, min_disp: float = 0.50, lookback_pivots: int = 3,
                    equal_tol_atr: float = 0.10, sl_buffer_atr: float = 0.20,
                    reaction_min_body: float = 0.35, reaction_lookback: int = 8,
                    exiger_reprise: bool = True,
                    swings: list[Swing] | None = None) -> Verdict:
    """La séquence complète, DANS L'ORDRE DU §9. Un terme manquant arrête tout et dit lequel.

        1-2. biais et structure ......... fournis par l'appelant (`direction`)
        3-4. zone importante, liquidité . `cassure_confirmee`, `niveaux_liquidite`
        5-6. cassure + confirmation ..... `cassure_confirmee` (clôture de corps, displacement)
        7.   nouvelle zone .............. `zone_apres_cassure`
        8.   retest ..................... `retest_atteint`
        9.   prise de liquidité ......... `liquidite_balayee`
        10.  réaction du prix ........... `reaction_confirmee`
        11.  SL derrière l'invalidation . `invalidation`
        12-14. TP / R:R / pose .......... `build_entry_retest`, chez l'appelant

    Retourne toujours un `Verdict` : jamais None, jamais une exception. Quand `ok` est faux,
    `etape` et `raison` disent exactement où la séquence s'est arrêtée — c'est ce qui permet de
    répondre « pourquoi il n'y a pas de trade » sans deviner.
    """
    v = Verdict()
    if direction not in (1, -1):
        v.etape, v.raison = "biais", RAISONS_ANNULATION["marche_en_range"]
        return v
    if not bars or len(bars) < (2 * lb + 3) or atr_val <= 0:
        v.etape, v.raison = "structure", "pas assez de bougies pour lire la structure"
        return v

    sw = swings if swings is not None else find_swings(bars, lb)

    # 5-6 — LA CASSURE, confirmée par une clôture de corps
    cassure = cassure_confirmee(bars, sw, direction, min_disp=min_disp,
                                lookback_pivots=lookback_pivots)
    if cassure is None:
        v.etape, v.raison = "cassure", RAISONS_ANNULATION["cassure_absente"]
        return v
    v.cassure, v.niveau_casse = cassure.as_dict(), cassure.niveau
    v.termes["cassure_confirmee"] = True

    # 7 — LA NOUVELLE ZONE créée par la cassure (surtout pas l'ancienne ligne)
    zone = zone_apres_cassure(bars, cassure, direction, symbol=symbol, tf=tf)
    if zone is None:
        v.etape, v.raison = "zone", RAISONS_ANNULATION["zone_absente"]
        return v
    v.zone = zone
    v.termes["zone_retest_identifiee"] = True

    # §10 — la cassure a-t-elle été DÉMENTIE depuis ? (frontière = la zone, pas la ligne cassée)
    if reintegration_forte(bars, zone, cassure.bar_idx, direction):
        v.etape, v.raison = "cassure", RAISONS_ANNULATION["reintegration_forte"]
        return v

    # 8 — LE RETEST : le prix est-il revenu ?
    ret = retest_atteint(bars, zone, cassure.bar_idx)
    v.retest = ret
    if not ret["ok"]:
        v.etape, v.raison = "retest", RAISONS_ANNULATION["retest_absent"]
        return v

    # 3-4 / 9 — LA LIQUIDITÉ : identifiée, puis RAMASSÉE
    tol = max(0.0, float(equal_tol_atr)) * atr_val
    niveaux = niveaux_liquidite(sw, direction, avant_idx=None, tol=tol)
    v.termes["liquidite_identifiee"] = bool(niveaux)
    liq = liquidite_balayee(bars, niveaux, direction, depuis_idx=cassure.bar_idx)
    v.liquidite = {**liq, "niveaux_suivis": len(niveaux)}
    if not liq["ok"]:
        v.etape, v.raison = "liquidite", RAISONS_ANNULATION["liquidite_non_prise"]
        return v
    v.termes["scenario_liquidite_valide"] = True

    # 10 — LA RÉACTION sur l'UT d'exécution
    reac = reaction_confirmee(ltf_bars, zone, direction, lookback=reaction_lookback,
                              min_body=reaction_min_body, exiger_reprise=exiger_reprise)
    v.reaction = reac
    if not reac["ok"]:
        v.etape, v.raison = "reaction", reac.get("raison") or RAISONS_ANNULATION["reaction_absente"]
        return v
    v.termes["reaction_confirmee"] = True

    # 11 — L'INVALIDATION (le SL s'y appuie, pas sur la zone)
    inval = invalidation(zone, liq, bars, sw, direction, atr_val,
                         buffer_atr=sl_buffer_atr, depuis_idx=cassure.bar_idx)
    v.invalidation = inval
    v.termes["invalidation_identifiee"] = True
    if invalidation_deja_atteinte(bars, inval["prix"], direction, depuis_idx=cassure.bar_idx):
        v.etape, v.raison = "invalidation", RAISONS_ANNULATION["invalidation_atteinte"]
        return v

    v.ok = True
    v.etape = "prete"
    v.raison = "les sept termes du §13/§14 sont réunis"
    return v


# ── §11 / §12 / §13 — L'ENTRÉE ──────────────────────────────────────────────────────────────────

def build_entry_retest(verdict: Verdict, atr_val: float, cur_price: float, direction: int,
                       rr: float = 1.0, min_stop_atr: float = 1.0, max_stop_atr: float = 3.5,
                       gap_atr: float = 0.05, swings: list[Swing] | None = None) -> dict | None:
    """Construit entry / SL / TP à partir d'un verdict COMPLET. None si le plan n'est pas sain.

    - ENTRÉE : le proximal de la NOUVELLE zone (§4). Si le marché est déjà passé sous ce niveau
      (achat), on ne remonte JAMAIS l'entrée pour être exécuté — on la descend juste sous le prix,
      et si cela sort de la zone on renonce (§11 : « une opportunité manquée vaut mieux qu'une
      entrée anticipée »).
    - SL : le prix d'INVALIDATION du verdict (§6), élargi au plancher `min_stop_atr` si la structure
      donne un stop plus serré (les cours refusent un stop collé ; mesuré : SL large domine).
      Jamais le bord de la zone.
    - TP : `rr` × le risque. FIX 1R par défaut — c'est ce que la mesure retient (runner/partiel/BE
      mesurés perdants). Le §13 exige un R:R « acceptable » : si un obstacle de structure se trouve
      AVANT l'objectif, le plan est refusé plutôt qu'affiché comme atteignable.
    """
    if verdict.zone is None or verdict.invalidation is None or atr_val <= 0 or cur_price <= 0:
        return None
    zone = verdict.zone
    entry = zone.proximal
    gap = max(0.0, float(gap_atr)) * atr_val
    # §13 — « R:R ACCEPTABLE ». L'obstacle se mesure par rapport au prix que le marché N'A PAS
    # ENCORE dépassé : après une cassure haussière, l'ancienne résistance est SOUS le prix, elle
    # n'obstrue plus rien. Compter un niveau déjà franchi comme un mur refuserait tous les retests.
    ref_obstacle = max(entry, cur_price) if direction > 0 else min(entry, cur_price)
    obstacle = obstacle_structurel(swings or [], direction, ref_obstacle)

    if direction > 0:
        if entry >= cur_price:                       # §11 : jamais d'entrée au-dessus du marché
            entry = cur_price - gap
            if entry < zone.zone_lo:
                return {"rejet": "prix_devant_zone"}
        sl = float(verdict.invalidation["prix"])
        if entry - sl < min_stop_atr * atr_val:      # plancher : jamais de stop collé
            sl = entry - min_stop_atr * atr_val
        risk = entry - sl
        if risk <= 0:
            return None
        if risk > max_stop_atr * atr_val:
            return {"rejet": "stop_absurde"}
        tp = entry + rr * risk
        if cur_price >= tp:                          # §10 : objectif atteint sans retest
            return {"rejet": "tp_sans_retest"}
        if obstacle is not None and obstacle > entry and (obstacle - entry) < risk:
            return {"rejet": "rr_insuffisant"}
    else:
        if entry <= cur_price:
            entry = cur_price + gap
            if entry > zone.zone_hi:
                return {"rejet": "prix_devant_zone"}
        sl = float(verdict.invalidation["prix"])
        if sl - entry < min_stop_atr * atr_val:
            sl = entry + min_stop_atr * atr_val
        risk = sl - entry
        if risk <= 0:
            return None
        if risk > max_stop_atr * atr_val:
            return {"rejet": "stop_absurde"}
        tp = entry - rr * risk
        if cur_price <= tp:
            return {"rejet": "tp_sans_retest"}
        if obstacle is not None and obstacle < entry and (entry - obstacle) < risk:
            return {"rejet": "rr_insuffisant"}

    return {
        "entry": round(entry, 8), "sl": round(sl, 8), "tp": round(tp, 8),
        "rr": round(float(rr), 2), "direction": "long" if direction > 0 else "short",
        "risk_dist": round(abs(risk), 8), "order_kind": "limit", "trigger": 0.0,
        "scenario": "RETEST",
        "sl_atr": round(abs(risk) / atr_val, 3),
        "sl_base": verdict.invalidation["base"],
        "sl_buffer_atr": verdict.invalidation["buffer_atr"],
        "sl_mode": "invalidation_structurelle",
    }


def obstacle_structurel(swings: list[Swing], direction: int, entry: float) -> float | None:
    """Le premier obstacle de structure DEVANT l'entrée : dernier sommet au-dessus (achat), dernier
    creux en dessous (vente). Sert au contrôle de R:R du §13 — un objectif situé derrière un mur de
    structure n'est pas « acceptable », il est décoratif."""
    want = "high" if direction > 0 else "low"
    cands = [s.price for s in swings if s.kind == want
             and ((s.price > entry) if direction > 0 else (s.price < entry))]
    if not cands:
        return None
    return min(cands) if direction > 0 else max(cands)
