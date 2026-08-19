"""Orchestrateur zone-based (le conducteur) — assemble la séquence des cours pour un symbole.

biais D1→H4 (VETO) → cartographie POI (OB + FVG, sens du biais) → péremption (mitigation/CHoCH) →
filtre premium/discount → annotation liquidité/sweep → confirmation de réaction (order flow crypto /
price-action forex-métaux / direct) → entrée limite (−0.70 ATR, SL distal, TP 1R).

Sortie : (bias, zones, setups). Les zones = carte des POI (feed POI_<SYM>.txt) ; les setups = entrées
armées (l'EA pose les ordres limites sur la démo). zone_id déterministe = dedup.
"""
from __future__ import annotations

import datetime as dt

from . import bias as bias_mod
from . import fusion as fusion_mod
from . import ichimoku as ichimoku_mod
from . import pivots as pivots_mod
from . import retest as retest_mod
from . import shadow as shadow_mod
from .shadow import killzone_session  # Phase B (22/07) — filtre session
from . import synergy as synergy_mod
from . import zones as zones_mod
from .confirm import direct as confirm_direct
from .confirm import orderflow as confirm_of
from .confirm import price_action as confirm_pa
from .confirm.base import Confirmation
from .bars import close_ts_ms, tf_seconds
from .entry import adr, atr, build_breakout, build_entry
from .instruments import Instrument
from .premium_discount import zone_pd_ok
from .liquidity import swept_before_zone, equal_levels, sweep_conforme
from .structure import body_closed_beyond, find_swings, detect_bos, detect_choch
from .types import Bias, Setup, Zone


def make_zone_id(z: Zone, digits: int) -> str:
    return f"{z.symbol}:{z.tf}:{z.kind}:{z.side}:{round(z.proximal, digits)}:{round(z.distal, digits)}"


def _tp_scenarios(entry: float, tp1: float, sl: float, direction: int, pivots: dict | None,
                  cur_price: float | None = None, digits: int = 8) -> list[dict]:
    """Objectifs TECHNIQUES (décision utilisateur 2026-07-19) : ACHAT → R1/R2/R3, VENTE → S1/S2/S3.

    Les TP affichés/mesurés sont les niveaux de structure (pivots support/résistance), PAS des
    multiples du risque : l'ancien tri par proximité mélangeait 1R/PP/R1 et faisait souvent du
    3e TP un simple R1 — plafond artificiel dans une tendance fluide. Le `r` (× le risque) est
    conservé sur chaque niveau à titre d'INFORMATION et de contrôle uniquement.
    Le TP de l'ORDRE exécuté reste le FIX 1R (charte, mesuré) — affiché à part par notify ;
    il ne sert ici de repli que si aucun pivot n'est exploitable.

    BUG CORRIGÉ 20/07 — le filtre se faisait par rapport à l'ENTRÉE. Sur un ordre LIMITE, l'entrée
    est DERRIÈRE le prix courant (on attend un repli) : un palier déjà franchi par le marché passait
    donc le filtre, s'affichait en TP1, et le cycle de vie annonçait un « TP1 atteint » dans la
    seconde. On filtre désormais par rapport au PRIX COURANT (achat : v > max(entrée, prix) ;
    vente : v < min(entrée, prix)) — un objectif doit être devant le marché ET devant le plan.
    Le ratio R, lui, reste calculé depuis l'ENTRÉE : c'est le risque du PLAN, pas du prix du moment.
    """
    risk = abs(entry - sl) or 1e-9
    ref = entry if cur_price is None else (max(entry, cur_price) if direction > 0
                                           else min(entry, cur_price))
    wanted = ("R1", "R2", "R3") if direction > 0 else ("S1", "S2", "S3")
    out: list[dict] = []
    for name in wanted:
        v = (pivots or {}).get(name)
        if v is None:
            continue
        # Un niveau DERRIÈRE le marché (ou derrière l'entrée) ne peut pas être un objectif.
        if (direction > 0 and v <= ref) or (direction < 0 and v >= ref):
            continue
        out.append({"price": round(v, digits), "kind": name,
                    "r": round(abs(v - entry) / risk, 1)})
    if not out:
        # Pivots absents, ou prix déjà au-delà de R3/S3 : on retombe sur l'objectif de
        # l'ordre réel (1R) pour garder un TP1 de suivi (alerte lifecycle comprise).
        out.append({"price": round(tp1, digits), "kind": "1R", "r": 1.0})
    for i, l in enumerate(out, 1):                        # numérotation claire TP1/TP2/TP3
        l["name"] = f"TP{i}"
    return out


def _pp_context(pivots: dict | None, cur_price: float | None, direction: int) -> dict:
    """REPÈRE PP des cours : au-dessus du pivot central on privilégie les ACHATS (objectifs R1/R2),
    en dessous les VENTES (S1/S2). AFFICHÉ en information, JAMAIS bloquant — la règle est enseignée
    mais n'a chez nous aucun n mesuré : on l'annote pour pouvoir la juger plus tard."""
    pp = (pivots or {}).get("PP")
    if pp is None or cur_price is None:
        return {"pp": None, "side": "unknown", "aligned": None}
    side = "above" if cur_price > pp else ("below" if cur_price < pp else "at")
    aligned = (direction > 0 and side == "above") or (direction < 0 and side == "below")
    return {"pp": round(float(pp), 8), "side": side, "aligned": bool(aligned)}


def _quality_raw(confirm_score: float, synergy_conf: float, swept: bool, pd_side: str,
                 has_fvg: bool, direction: str = "long", dist_atr: float | None = None,
                 near_threshold: float = 0.5) -> float:
    """Somme brute 0..5 des confluences — base commune des étoiles ET du score /100.
    Barème (plancher 0, pas 1) :
      - confirmation : ne compte qu'AU-DESSUS de 0.5 (une confirmation molle ne rapporte rien).
      - synergie TC/TV alignée : gros bonus (c'est ce qui est mesuré porteur, et c'est rare).
      - sweep / bon côté premium-discount / FVG : confluences additionnelles.
      - Phase B (22/07) : bonus near=Y — zone proche du prix = actionable (PF 2.04 mesuré).
    Fix 19/07 : le « bon côté » dépend du SENS — achat en discount OU vente en premium
    (l'ancien barème ne récompensait que le discount → biais contre les ventes)."""
    s = 0.0
    s += min(1.5, max(0.0, confirm_score - 0.5) * 3.0)   # confirmation seulement si franche (>0.5)
    s += min(1.5, max(0.0, synergy_conf) * 2.5)          # synergie TC/TV alignée = le gros levier (rare)
    if swept:
        s += 1.0   # sweep : hypothèse des COURS, EN MESURE shadow (jamais loggé avant — pas encore mesuré)
    if (direction == "long" and pd_side == "discount") or (direction == "short" and pd_side == "premium"):
        s += 0.5                                          # bon côté premium/discount SELON le sens
    if has_fvg:
        s += 0.5                                          # imbalance présent
    # Phase B (22/07) : bonus near=Y — zone proche du prix (dist_atr ≤ 0.5 = ACTIONNABLE MAINTENANT).
    # Mesuré PF 2.04 quand near=Y & mit≤1 en shadow 16j. Bonus modeste (+0.5), priorité par le score.
    if dist_atr is not None and dist_atr <= near_threshold:
        s += 0.5
    return s


def _quality_stars(confirm_score: float, synergy_conf: float, swept: bool, pd_side: str,
                   has_fvg: bool, direction: str = "long", dist_atr: float | None = None,
                   near_threshold: float = 0.5) -> int:
    """Note de RARETÉ 0..5. 0 = signal standard SANS étoile (la majorité) — les étoiles se MÉRITENT."""
    return max(0, min(5, round(_quality_raw(confirm_score, synergy_conf, swept, pd_side, has_fvg,
                                           direction, dist_atr=dist_atr, near_threshold=near_threshold))))


def _quality_score100(confirm_score: float, synergy_conf: float, swept: bool, pd_side: str,
                      has_fvg: bool, direction: str = "long", dist_atr: float | None = None,
                      near_threshold: float = 0.5) -> int:
    """Score /100 (même mécanique que les étoiles, échelle fine pour le message court).
    Bandes affichées : 🟢 ≥90 A+ · 🟡 75-89 bon · 🟠 60-74 prudence · 🔴 <60 faible.
    Honnêteté : c'est une note de CONFLUENCE (ce qui s'aligne), pas une probabilité de gain."""
    return max(0, min(100, round(_quality_raw(confirm_score, synergy_conf, swept, pd_side, has_fvg,
                                            direction, dist_atr=dist_atr, near_threshold=near_threshold) * 20)))


def _status(dist_atr: float) -> str:
    if dist_atr <= 0.5:
        return "ACTIONNABLE MAINTENANT"
    if dist_atr <= 2.0:
        return "APPROCHE"
    return "EN ATTENTE (limite loin)"


def _confirm(ins: Instrument, zone: Zone, ltf_bars, of_state, h4,
             of_veto_enabled: bool = False, of_arm_min: int = 25,
             require_choch: bool = False) -> Confirmation:
    """Confirmation primaire (par instrument) OR confirmation Ichimoku (outil des cours, chemin additionnel).
    Phase C (22/07) — require_choch=True : exige un CHoCH intrazone sur les LTF bars (shadow)."""
    if ins.confirm_mode == "order_flow":
        # Un veto OF explicite ne peut pas être annulé par Ichimoku. En Shadow,
        # enforce_veto=False conserve néanmoins le scénario pour mesurer ce veto.
        return confirm_of.check(zone, of_state, arm_min=of_arm_min,
                                enforce_veto=of_veto_enabled)
    elif ins.confirm_mode == "direct":
        c = confirm_direct.check(zone, None)
    else:
        c = confirm_pa.check(zone, ltf_bars, require_choch=require_choch)
    if c.armed:
        return c
    # chemin OR : Ichimoku aligné confirme aussi la réaction (Tenkan/Kijun + nuage)
    if h4 and ichimoku_mod.confirms(h4, zone.dir):
        zone.confirm_mode = (zone.confirm_mode + "+ichimoku") if zone.confirm_mode else "ichimoku"
        zone.confirm_score = max(zone.confirm_score, 0.4)
        return Confirmation(True, zone.confirm_score, "confirmé par Ichimoku")
    return c


# SUPPRIMÉ le 21/07 : `MAX_SETUPS_PER_SYMBOL = 2` — « cap dur d'exposition par symbole/sens ».
# Il n'était LU NULLE PART : une seule occurrence dans tout le dépôt, sa propre définition. Le
# commentaire annonçait donc un garde-fou qui ne gardait rien, et pouvait laisser croire à une
# protection inexistante lors d'une relecture. Les vrais plafonds sont ailleurs et, eux, agissent :
# `risk_guards.evaluate_horizon` côté cerveau, `ZoneMaxPosPerSymbolAllAB` / `ZoneMaxPosPerFluxAB`
# côté EA (qui émettent désormais BLOCK_CAP_SYMBOLE / BLOCK_CAP_HORIZON au lieu de refuser en silence).
MAX_DIST_ATR = 8.0             # au-delà, la zone est trop loin pour être actionnable (malus near=N, souple)

# Horizon/type d'un signal selon son unité de temps de cartographie → (clé de contrat, validité en h).
# La CLÉ ("swing"|"day"|"intraday"|"longterm") est ce que porte meta["horizon"] (contrat K5, lisible par
# l'EA et le bot) ; le libellé humain est calculé à part par horizon_label().
# Le cycle de vie (lifecycle) adapte expiration/clôture à cette durée : intraday≠swing≠long terme.
_HORIZON = {
    "M15": ("intraday", 8),
    "H1":  ("day", 12),
    "H4":  ("swing", 96),
    "D1":  ("longterm", 336),
}
_HORIZON_ICON = {"intraday": "⚡ intraday", "day": "🕐 day-trade",
                 "swing": "📅 swing", "longterm": "🗓️ long terme"}
# Unité de temps de DÉCLENCHEMENT attendue par les cours pour chaque UT de cartographie.
# M15 n'a pas toujours de M1 exporté par l'EA → repli documenté sur M15 lui-même.
TRIGGER_TF = {"H4": "M15", "H1": "M15", "M15": "M1", "D1": "H4"}


def horizon_key(tf: str) -> str:
    return _HORIZON.get(str(tf).upper(), _HORIZON["H4"])[0]


def default_validity_h(tf: str) -> float:
    return float(_HORIZON.get(str(tf).upper(), _HORIZON["H4"])[1])


def _fr_duration(hours: float) -> str:
    h = float(hours or 0)
    if h < 1:
        return "moins d'une heure"
    if h < 24:
        return f"~{int(round(h))} h"
    d = int(round(h / 24.0))
    return f"~{d} jour" + ("s" if d > 1 else "")


def horizon_label(tf: str, validity_h: float | None = None) -> str:
    """Libellé HONNÊTE : la durée annoncée est la validité RÉELLE du signal.

    Correction 20/07 : on affichait « swing (quelques jours) » alors que le runner plafonne la
    validité à strategy_zone_expiry_hours (48 h aujourd'hui). L'utilisateur lisait donc une durée
    que le système ne tenait pas. Le libellé est maintenant dérivé de la validité calculée."""
    key = horizon_key(tf)
    h = default_validity_h(tf) if validity_h is None else validity_h
    return f"{_HORIZON_ICON.get(key, key)} ({_fr_duration(h)})"


def session_note(hour_local: int) -> dict:
    """FILTRE DE SESSION des cours pour les flux COURTS (M15/H1) — ANNOTATION, jamais un veto.

    Les cours privilégient 08h-12h (ouverture Europe, volume), signalent le creux 12h-14h et la
    fin de journée après 19h. Heure LOCALE de l'utilisateur (UTC+1, Bénin, pas de changement
    d'heure) pour qu'elle corresponde à ce qu'il lit sur sa montre. On MESURE cette règle avant
    d'y toucher : aucun setup n'est retiré ici."""
    h = int(hour_local) % 24
    if 8 <= h < 12:
        return {"tag": "prime", "hour_local": h,
                "label": "08h-12h — plage privilégiée par les cours"}
    if 12 <= h < 14:
        return {"tag": "midday", "hour_local": h,
                "label": "12h-14h — creux de milieu de journée (signalé, pas bloquant)"}
    if h >= 19:
        return {"tag": "late", "hour_local": h,
                "label": "après 19h — fin de séance, liquidité plus fine (signalé, pas bloquant)"}
    return {"tag": "normal", "hour_local": h, "label": "hors plage privilégiée (signalé)"}


LOCAL_UTC_OFFSET_H = 1     # heure locale utilisateur (Bénin, UTC+1, sans changement d'heure)


def _dealing_range(swings, h4):
    """Dealing range H4 = dernier swing bas ↔ dernier swing haut (pour le premium/discount des cours)."""
    highs = [s.price for s in swings if s.kind == "high"]
    lows = [s.price for s in swings if s.kind == "low"]
    hi = highs[-1] if highs else max((b.high for b in h4), default=0.0)
    lo = lows[-1] if lows else min((b.low for b in h4), default=0.0)
    if hi <= lo:                                   # sécurité : bornes du range récent
        hi = max((b.high for b in h4), default=hi)
        lo = min((b.low for b in h4), default=lo)
    return lo, hi


def _decision_ts_ms(carto_bars: list, ltf_bars, tf: str) -> int:
    """Ts (ms) de la CLÔTURE la plus fraîche disponible — l'« heure de la décision » DÉRIVÉE DES
    DONNÉES, jamais de l'horloge (contrat test_determinism : deux runs sur les mêmes bougies →
    même mesure shadow ; l'horloge murale datait la killzone de l'heure d'exécution du cerveau).

    En vif, la dernière bougie LTF close est à ≤ 1 bougie LTF du présent ; en backtest/replay,
    c'est la seule heure qui EXISTE. Détails qui comptent :
    - durée de l'UT de carto CONNUE (`tf` → bars.close_ts_ms), pas inférée par delta — le gap de
      week-end rend le delta faux ;
    - pour le LTF (UT inconnue ici), delta borné par la durée de l'UT de carto : au retour du
      week-end on retombe sur l'ouverture, jamais sur une clôture inventée ~50 h plus loin ;
    - `max()` des deux : un LTF périmé peut être plus VIEUX que la carto (bar_health ne bloque
      que D1/H4), et D1-shadow/backtest ne passent pas de LTF du tout."""
    cands = []
    if carto_bars:
        cands.append(close_ts_ms(carto_bars[-1], tf) or int(carto_bars[-1].ts))
    if ltf_bars:
        step = int(ltf_bars[-1].ts - ltf_bars[-2].ts) if len(ltf_bars) >= 2 else 0
        cap = (tf_seconds(tf) or 14_400) * 1000
        cands.append(int(ltf_bars[-1].ts) + (step if 0 < step <= cap else 0))
    return max(cands) if cands else 0


def _annoter_terme3(sweep: dict, bars, swings, direction: int, lookback_pivots: int = 1) -> dict:
    """TERME 3 des cours sur un sweep DÉJÀ constaté (OBSERVATION pure — annote, ne décide rien).

    « Le prix doit ramasser la liquidité PUIS casser la structure avec le corps » : le « PUIS »
    est une exigence de SÉQUENCE (corrigé le 21/07 — un BOS ANTÉRIEUR au balayage validait le
    terme 3). Strictement POSTÉRIEUR (>) : une même bougie peut porter les deux événements mais
    l'OHLC ne dit pas leur ordre intra-bougie — être strict ne coûte que des 3_termes=False
    mesurés. `lookback_pivots` = même fenêtre de pivots que le reste de la carte (k=1 manquait
    95 % des BOS, mesure du 20/07). bos_idx et bar_index restent exposés côte à côte pour
    pouvoir re-trancher >/>= sur données."""
    bos_idx = detect_bos(bars, swings, direction, lookback_pivots=lookback_pivots)
    sweep["bos_idx"] = bos_idx
    sweep["cassure_apres"] = bos_idx is not None and bos_idx > sweep["bar_index"]
    sweep["3_termes"] = bool(sweep["cassure_apres"])
    return sweep


def _liquidity_ctx(direction: int, entry: float, tp: float, eq_highs: list, eq_lows: list,
                   sl: float | None = None) -> dict:
    """Draw-on-liquidity (cours) : pour un ACHAT, les equal highs AU-DESSUS de l'entrée sont des cibles de
    liquidité (le prix "va chercher" ces stops) ; miroir en VENTE. Annotation PURE (mesure/affichage) — n'altère
    ni l'entrée, ni le SL, ni les étoiles (rareté préservée, ancrage honnête : on MESURE avant de gater).

    AJOUT DU 21/07 — LE CÔTÉ RISQUE. Jusqu'ici, pour un ACHAT, cette fonction ne regardait QUE les
    pools au-dessus (côté objectif) : en base, 15 pools listés côté cible et **zéro information
    côté stop**. Or les cours mettent en garde exactement là : « ne jamais entrer sur un niveau
    portant une figure de liquidité évidente… même une zone propre est piégée si un equal low clair
    est dessus » (DEEP_SMART_MONEY_CONCEPTS.md:175), et « SL au-delà du high/low de manipulation »
    (:716). On expose donc aussi les pools SOUS l'entrée (achat) et, surtout, le cas où notre stop
    est posé JUSTE AU-DESSUS d'un aimant — c'est-à-dire là où tout le monde met le sien.
    Reste une ANNOTATION : sur NZDUSD, le marché a bien pris tous les pools sous le stop… puis a
    continué de descendre. Placer le SL plus bas aurait perdu davantage. On mesure, on ne décide pas.
    """
    if direction > 0:
        pool = sorted(l for l in eq_highs if l > entry)
        side = "equal_highs_above"
        pool_risque = sorted((l for l in eq_lows if l < entry), reverse=True)   # sous l'entrée
    else:
        pool = sorted((l for l in eq_lows if l < entry), reverse=True)
        side = "equal_lows_below"
        pool_risque = sorted(l for l in eq_highs if l > entry)                  # au-dessus
    nearest = pool[0] if pool else None
    beyond_tp = bool(nearest is not None and ((direction > 0 and nearest >= tp) or (direction < 0 and nearest <= tp)))
    out = {"pools": len(pool), "side": side,
           "nearest": round(nearest, 8) if nearest is not None else None, "beyond_tp": beyond_tp,
           "pools_risque": len(pool_risque),
           "nearest_risque": round(pool_risque[0], 8) if pool_risque else None}
    if sl is not None and pool_risque:
        proche = pool_risque[0]
        # « Notre stop est-il entre l'entrée et le premier aimant ? » = il sera pris AVANT que le
        # pool ne soit ramassé. C'est la configuration que les cours décrivent comme piégée.
        out["sl_avant_pool"] = bool(sl > proche if direction > 0 else sl < proche)
        out["sl_pool_dist"] = round(abs(sl - proche), 8)
    return out


def map_symbol(ins: Instrument, d1: list, h4: list, ltf_bars=None, of_state=None,
               tf: str = "H4", lb: int = 2, news_flag: float = 0.0,
               pilot_fvg_needs_sweep: bool = True, synergy: dict | None = None,
               abnormal_atr_k: float = 3.5, veto_abnormal: bool = False,
               multi_ob: int = 1, choch_perime: bool = False, pd_dealing_range: bool = False,
               equal_tol_atr: float = 0.0, synergy_veto: bool = False,
               of_veto_enabled: bool = False,
               of_arm_min: int = 25,
               bias_bars: list | None = None,
               bos_lookback_pivots: int = 1,
               sl_buffer_atr: float = 0.15,
               scenario_b: bool = False,
               bias_override: Bias | None = None,
               # Phase B (22/07) — filtres shadow
               fvg_min_imbalance: float = 0.05,
               fvg_dead_zone_enforce: bool = False,
               fvg_min_width_atr: float = 0.05,
               fvg_thin_enforce: bool = False,
               near_threshold: float = 0.5,
               session_veto_list: str = "",
               session_veto_enforce: bool = False,
               # Phase C (22/07) — SL variable + CHoCH intrazone
               sl_variable_enabled: bool = False,
               require_choch: bool = False,
               confirm_min_score: float = 0.0,
               # INJONCTIONS 2026-08-17 — séquence cassure → retest → liquidité (cf. retest.py)
               retest_enforce: bool = False,
               retest_min_body: float = 0.35,
               retest_lookback_ltf: int = 8,
               retest_exiger_reprise: bool = True,
               retest_sl_buffer_atr: float = 0.20,
               retest_min_stop_atr: float = 1.0,
               retest_max_stop_atr: float = 3.5,
               retest_rr: float = 1.0,
               risk_pct_base: float = 1.0) -> tuple[Bias, list[Zone], list[Setup]]:
    """`h4` = bougies de CARTOGRAPHIE (H4 swing, H1 day, M15 intraday — cf. contrat K5).
    `bias_bars` = bougies servant au BIAIS : le VETO reste D1→H4 pour les TROIS horizons (charte),
    donc les passes H1/M15 passent les vraies H4 ici. Absent = biais calculé sur `h4` (ancien
    comportement, conservé pour les passes H4 et le shadow D1).

    `bias_override` = biais IMPOSÉ, qui court-circuite compute_bias. UNIQUE usage prévu : les moteurs
    de MESURE shadow (cf. bias.h4_only_shadow_bias) qui veulent cartographier les mêmes zones sous
    une hypothèse de biais différente SANS dupliquer la séquence des cours. Absent = comportement
    normal strictement inchangé — c'est le chemin de tout ce qui est réellement exécuté."""
    symbol = ins.symbol
    bias = (bias_override if bias_override is not None
            else bias_mod.compute_bias(symbol, d1, bias_bars if bias_bars is not None else h4, lb))
    if bias.veto or bias.direction == "none":
        return bias, [], []

    direction = 1 if bias.direction == "long" else -1
    swings = find_swings(h4, lb)
    range_lo, range_hi = _dealing_range(swings, h4)
    last_close = h4[-1].close if h4 else 0.0

    # Cartographie POI dans le sens du biais. L'OB PILOTE l'entrée (cours : on entre par la ZONE) ;
    # combo sweep+FVG = candidat en MESURE shadow (seuil d'adoption pré-enregistré PF>=1.25,
    # AUCUN résultat encore — le sweep n'était jamais loggé ; cf. PLAN_APPLICATION items D/J).
    atr_val = atr(h4, period=14)

    # ── INJONCTIONS DU 2026-08-17 — la séquence CASSURE → RETEST → LIQUIDITÉ gouverne l'armement ──
    # Quand elle est active, UNE SEULE zone peut porter un ordre : celle que la cassure vient de
    # CRÉER, et seulement si les sept termes du §13/§14 sont réunis. Toute la cartographie continue
    # d'exister (contexte, POI affichés, mesure), mais elle n'arme plus rien par elle-même — c'est
    # exactement ce que le §1 interdisait au moteur historique de faire.
    retest_verdict = None
    if retest_enforce:
        retest_verdict = retest_mod.sequence_retest(
            h4, ltf_bars, direction, atr_val, symbol=symbol, tf=tf, lb=lb,
            min_disp=0.50, lookback_pivots=bos_lookback_pivots,
            equal_tol_atr=equal_tol_atr, sl_buffer_atr=retest_sl_buffer_atr,
            reaction_min_body=retest_min_body, reaction_lookback=retest_lookback_ltf,
            exiger_reprise=retest_exiger_reprise, swings=swings)
        # « Pourquoi il n'y a pas de trade » doit être LISIBLE, pas déduit d'un silence. L'étape
        # atteinte part dans le feed BIAS_<SYM>.txt, donc dans le bot. Séparateur « · » et non
        # « | » : l'EA découpe ce fichier sur les barres verticales.
        if not retest_verdict.ok:
            _note = f"retest {retest_verdict.etape} — {retest_verdict.raison}".replace("|", "/")
            bias.note = f"{bias.note} · {_note}".strip(" ·") if bias.note else _note

    zones: list[Zone] = []
    zones += zones_mod.find_order_blocks(h4, swings, direction, symbol=symbol, tf=tf, max_ob=multi_ob,
                                         bos_lookback_pivots=bos_lookback_pivots)
    zones += zones_mod.find_fvg(h4, direction, symbol=symbol, tf=tf)
    contexte: list[Zone] = []
    if retest_enforce:
        # La carte reste publiée pour le contexte (kept), mais seule la zone du verdict est
        # CANDIDATE à porter un ordre. Aucun verdict → aucune candidate → aucun ordre.
        contexte = list(zones)
        zones = [retest_verdict.zone] if (retest_verdict.ok and retest_verdict.zone is not None) else []
        for zc in contexte:
            zc.status = "contexte_retest"
    adr_val = adr(d1, period=14)                   # amplitude quotidienne moyenne (réalisme TP / contexte)
    # bougie H4 anormale (spike = piège) : amplitude de la dernière close >> k·ATR (garde-fou FUSION)
    abnormal = bool(h4 and atr_val > 0 and h4[-1].amplitude > abnormal_atr_k * atr_val)
    # « MAINTENANT » DÉRIVÉ DES DONNÉES (21/07) : clôture la plus fraîche disponible — sert aux
    # pivots ET à l'heure de décision plus bas. Contrat map_symbol : AUCUNE horloge.
    decision_ts = _decision_ts_ms(h4, ltf_bars, tf)
    # Phase B (22/07) — session UTC de décision pour filtre session (shadow)
    _decision_hour_utc = int((decision_ts // 3_600_000) % 24) if decision_ts > 0 else 0
    _toxic_sessions = set(s.strip() for s in session_veto_list.split(",") if s.strip())
    _decision_session = killzone_session(_decision_hour_utc)[1]  # "asia"|"london"|"overlap"|"newyork"
    # PIVOTS PAR HORIZON (correction 20/07) : journaliers pour intraday/day, HEBDOMADAIRES pour le
    # swing H4, MENSUELS pour le D1 shadow. Un pivot du jour comme objectif d'un plan valable 48 h
    # était franchi avant même le remplissage de l'ordre limite.
    # `now_utc` dérivé des bougies (2e horloge corrigée le 21/07) : datetime.now() dans pivots
    # excluait « la période en cours » selon la date d'EXÉCUTION — sur des données historiques ou
    # périmées, deux runs donnaient des pivots différents. La période en cours est celle de la
    # DERNIÈRE CLÔTURE connue ; les pivots n'orientent aucun ordre (annotation/tp_scenarios).
    _now_utc = (dt.datetime.fromtimestamp(decision_ts / 1000, dt.timezone.utc)
                if decision_ts > 0 else None)
    pivots, pivots_period = pivots_mod.for_horizon(tf, d1, now_utc=_now_utc)
    ichi = ichimoku_mod.state(h4)                  # contexte : état Ichimoku H4
    # PÉREMPTION PAR CHoCH (cours) : la structure OPPOSÉE au biais a-t-elle été cassée par le CORPS ? Si oui
    # APRÈS la formation d'une zone → le postulat de la zone est brisé → on l'invalide (ne fait que RETIRER).
    choch_ts = None
    if choch_perime:
        _ci = detect_choch(h4, swings, direction)
        if _ci is not None:
            choch_ts = h4[_ci].ts
    # LIQUIDITÉ (cours) : equal highs/lows = pools de liquidité (draw-on-liquidity). Tolérance ×ATR.
    _eq_tol = equal_tol_atr * atr_val if (equal_tol_atr > 0 and atr_val > 0) else 0.0
    eq_highs = equal_levels(swings, "high", _eq_tol) if _eq_tol > 0 else []
    eq_lows = equal_levels(swings, "low", _eq_tol) if _eq_tol > 0 else []
    # LE JOUR COMME CONFIRMATION (jamais comme veto) — calculé UNE fois, porté par chaque setup.
    # 1) qualité d'alignement : le Jour confirme-t-il le 4h, ou est-il neutre ? (cf. bias.day_alignment)
    # 2) veille du Jour : un retournement se prépare-t-il sur les bougies D1 ? (CHoCH récent contre le
    #    biais D1). Ces deux informations sont des ANNOTATIONS : elles n'altèrent ni l'entrée, ni le SL,
    #    ni les étoiles, ni l'armement. Elles partent en base pour être jugées comme toute confluence.
    day_align = bias_mod.day_alignment(bias.d1, bias.h4)
    day_wch = bias_mod.day_watch(d1, lb)
    setups: list[Setup] = []
    kept: list[Zone] = []
    kept.extend(contexte)          # POI de contexte : cartographiés et mesurés, jamais armés

    for z in zones:
        # péremption : bougies postérieures à la FIN DE FORMATION (pas de la création) — corrige le off-by-one
        after = [b for b in h4 if b.ts > (z.formed_ts or z.created_ts)]
        zones_mod.refresh_zone_status(z, after)
        # En mode RETEST, « mitigée » ne peut PAS être un motif d'exclusion : le retest EST la
        # touche. Exiger une zone vierge (mit ≤ 1) et exiger le retour du prix sont deux règles
        # contradictoires — les injonctions tranchent pour le retour (§2.5, §5). Seule
        # « invalidated » (clôture franche au-delà du distal, confirmée) reste éliminatoire :
        # c'est le §10, « le prix casse la zone mais réintègre fortement l'ancienne structure ».
        _mortelles = ("invalidated",) if retest_enforce else ("mitigated", "invalidated", "weak_base")
        if z.status in _mortelles:
            kept.append(z)
            continue
        if z.kind == "FVG" and z.mitigations > 1:      # FVG : fraîche, mit ≤ 1
            z.status = "mitigated"
            kept.append(z)
            continue

        # Phase B (22/07) — Filtre FVG morte : mit=1 + imbalance quasi-nulle = zone déjà comblée (SMC:288)
        if (z.kind == "FVG" and z.mitigations == 1
            and z.imbalance_restante is not None
            and z.imbalance_restante < fvg_min_imbalance
            and fvg_dead_zone_enforce):
            z.status = "fvg_dead"
            kept.append(z)
            continue

        # Phase B (22/07) — Filtre FVG trop fine : zone dans le bruit (spread/slippage dominent)
        _zone_w_atr = (z.zone_hi - z.zone_lo) / atr_val if atr_val > 0 else 0.0
        if (z.kind == "FVG" and _zone_w_atr < fvg_min_width_atr
            and fvg_thin_enforce):
            z.status = "fvg_thin"
            kept.append(z)
            continue

        # Phase B (22/07) — Filtre session : veto souple sur sessions toxiques
        if _toxic_sessions and _decision_session in _toxic_sessions and session_veto_enforce:
            z.status = "session_veto"
            kept.append(z)
            continue

        # péremption par CHoCH : une zone formée AVANT un CHoCH contre le biais est invalidée (postulat brisé).
        if choch_ts is not None and choch_ts > (z.formed_ts or z.created_ts):
            z.status = "choch_invalidated"
            kept.append(z)
            continue

        # filtre premium/discount. Défaut = gate SOUPLE sur l'impulsion locale (mesure actuelle) ; si
        # pd_dealing_range=True → gate FIDÈLE aux cours sur le DEALING RANGE H4. Le fib dealing-range reste
        # de toute façon annoté (pd_range_fib) → mesurable en shadow avant de le promouvoir en porte dure.
        pd_ok = zone_pd_ok(z, range_lo, range_hi) if pd_dealing_range else zone_pd_ok(z)
        # En mode RETEST le premium/discount reste ANNOTÉ mais ne bloque plus : une zone née d'une
        # cassure haussière est, par construction, souvent en premium. Le §9 des injonctions fixe
        # l'ordre des conditions et n'y fait pas figurer le premium/discount ; l'y garder en porte
        # dure supprimerait la quasi-totalité des retests sans qu'aucune mesure ne le justifie.
        if not pd_ok and not retest_enforce:
            z.status = "invalidated"
            kept.append(z)
            continue

        # annotation liquidité (sweep) + classification breaker/mitigation-block
        z.swept = swept_before_zone(h4, z.zone_lo, z.zone_hi, direction)
        # SWEEP CONFORME AUX COURS (21/07) — OBSERVATION, aucune conséquence sur l'armement.
        # `z.swept` ci-dessus ne teste que le bord de la zone : il ne dit rien de la liquidité.
        # Ici on teste les VRAIS pools (equal highs/lows) avec les deux premiers termes des cours
        # (traverser + clôturer au-delà), puis le troisième — displacement/CHoCH de réintégration —
        # via `detect_choch`, jusqu'ici utilisé uniquement pour périmer une zone.
        _niveaux = eq_lows if direction > 0 else eq_highs
        sweep_vrai = sweep_conforme(h4, _niveaux, direction)
        if sweep_vrai.get("ok"):
            # TERME 3 — « le prix doit ramasser la liquidité PUIS casser la structure avec le corps
            # → confirmation que la manipulation est finie » (DEEP_SMART_MONEY_CONCEPTS.md:460).
            # C'est donc une cassure DANS LE SENS DU SETUP (detect_bos avec `direction`), pas un
            # CHoCH : après un balayage des creux, la fin de manipulation d'un ACHAT est une
            # cassure HAUSSIÈRE. (Première version fausse : elle cherchait l'inverse.)
            _annoter_terme3(sweep_vrai, h4, swings, direction, bos_lookback_pivots)
        z.sweep_cours = sweep_vrai
        # ÉTIQUETTE HONNÊTE (21/07) : « breaker » désignait toute zone avec z.swept, sans jamais
        # vérifier la cassure de structure que les cours exigent. Le nom promettait plus que le
        # test. Un breaker n'est reconnu que si les TROIS termes sont réunis.
        if sweep_vrai.get("3_termes"):
            z.block_type = "breaker"
        else:
            z.block_type = ("sweep_simple" if z.swept else
                            ("mitigation" if z.kind == "OB" and not z.has_fvg else "ob"))

        # FVG jamais seule : n'arme qu'en confluence sweep (combo mesuré) ; sinon reste contexte
        if z.kind == "FVG" and pilot_fvg_needs_sweep and not z.swept:
            z.status = "context"
            kept.append(z)
            continue

        # distance actuelle prix→zone (malus near=N souple : trop loin = non actionnable)
        dist_atr = abs(last_close - z.proximal) / atr_val if atr_val > 0 else 0.0
        if dist_atr > MAX_DIST_ATR:
            z.status = "far"
            kept.append(z)
            continue

        # confirmation de réaction (primaire OR Ichimoku)
        of_cf = (confirm_of.of_counterfactual(z, of_state, arm_min=of_arm_min)
                 if ins.confirm_mode == "order_flow" else {})
        conf = _confirm(ins, z, ltf_bars, of_state, h4,
                        of_veto_enabled=of_veto_enabled, of_arm_min=of_arm_min,
                        require_choch=require_choch)
        z.armed = conf.armed
        if retest_enforce and retest_verdict is not None:
            # La réaction a DÉJÀ été constatée par la séquence, et plus sévèrement que `_confirm` :
            # rejet de corps franc PUIS reprise de structure sur l'UT d'exécution (§5). On lui fait
            # donc autorité — sinon un rejet mou d'une autre brique pourrait désarmer un retest
            # complet, ou l'inverse.
            _reac = retest_verdict.reaction or {}
            z.armed = bool(retest_verdict.ok)
            z.confirm_mode = "retest_cassure"
            z.confirm_score = float(_reac.get("score") or 0.0)
        # PORTE CONFIRMATION MINIMALE (mesuré 23/07, hors XAU manuel) — PRICE_ACTION UNIQUEMENT : un rejet
        # FAIBLE (confirm_score sous le seuil) n'est pas la vraie confirmation des cours et perd en mesure
        # (confirm<0.5 → -7R ; >=0.5 → +6R, edge porté par CHoCH 0.85 / sweep 0.5 / rejet de corps franc).
        # RESTREINT au forex/métaux : le crypto (order_flow) et le direct posent confirm_score=0.0 PAR
        # DESIGN (armement par défaut, charte) — les gater tuerait ces flux à tort. La zone reste KEPT
        # (cartographiée + mesurée) ; seule la POSE est retenue. Réversible via strategy_confirm_min_score=0.0.
        if (z.armed and confirm_min_score > 0 and ins.confirm_mode == "price_action"
                and not retest_enforce
                and (z.confirm_score or 0.0) < confirm_min_score):
            z.armed = False
            z.status = "confirm_faible"
        kept.append(z)
        if not z.armed:
            continue

        # En shadow, le veto reste un contre-factuel mesurable : il est annoté
        # mais ne supprime le setup que si la porte a été explicitement activée.
        syn = synergy_mod.synergy_verdict(direction, synergy or {})
        if syn["veto"] and synergy_veto:
            z.status = "synergy_veto"
            continue
        if veto_abnormal and abnormal:            # garde-fou FUSION : ne pas armer sur bougie H4 anormale
            z.status = "abnormal_veto"
            continue

        fvg_bounds = (z.zone_lo, z.zone_hi) if z.kind == "FVG" else None
        retest_rejet = ""
        if retest_enforce and retest_verdict is not None:
            # §6 : le SL vient de l'INVALIDATION calculée par la séquence (sous le balayage de
            # liquidité / le creux structurel), jamais du bord de la zone. §11 : l'entrée n'est
            # jamais remontée vers le marché pour être exécutée plus vite.
            _obst = retest_mod.obstacle_structurel(
                swings, direction, max(z.proximal, last_close) if direction > 0
                else min(z.proximal, last_close))
            e = retest_mod.build_entry_retest(
                retest_verdict, atr_val, last_close, direction, rr=retest_rr,
                min_stop_atr=retest_min_stop_atr, max_stop_atr=retest_max_stop_atr,
                swings=swings)
            if e is not None and "rejet" in e:
                retest_rejet = str(e["rejet"])
                z.status = f"retest_{retest_rejet}"
                z.armed = False
                e = None
        else:
            e = build_entry(z, atr_val, sl_buffer_atr=sl_buffer_atr, fvg_bounds=fvg_bounds,
                            sl_variable=sl_variable_enabled)
        if e is None:
            continue
        zid = make_zone_id(z, ins.digits)
        # HEURE DE LA DÉCISION (corrigé le 21/07, DEUX fois). D'abord : l'heure d'OUVERTURE de la
        # dernière bougie de carto pouvait dater de 4 h → killzones inexploitables. Ensuite : la
        # correction par time.gmtime() cassait le contrat « aucune horloge » de map_symbol
        # (test_determinism) — deux runs sur les MÊMES bougies dataient la manipulation de l'heure
        # d'exécution du cerveau, mesure non reproductible. Désormais : clôture la plus fraîche
        # DÉRIVÉE DES DONNÉES (LTF si dispo, sinon carto — voir _decision_ts_ms). L'ancienne
        # valeur d'ouverture reste exposée pour la comparaison historique.
        hour_bougie = int((h4[-1].ts // 3_600_000) % 24) if h4 else 0
        hour_utc = int((decision_ts // 3_600_000) % 24)
        dirn = 1 if e["direction"] == "long" else -1
        rng = (range_hi - range_lo)
        pd_range_fib = round((z.mid - range_lo) / rng, 3) if rng > 0 else 0.5
        # contexte ACTUEL (corrige le « signal en retard ») : prix courant + distance + statut
        # Toujours rester sur l'echelle broker MT5 des niveaux entry/sl/tp. Le prix Binance order-flow
        # peut diverger du CFD broker et fausser distance, type d'ordre et cycle de vie.
        cur_price = last_close
        entry_dist_atr = abs(cur_price - e["entry"]) / atr_val if atr_val > 0 else 0.0
        order_kind = ("limit" if ((dirn > 0 and e["entry"] <= cur_price) or
                                  (dirn < 0 and e["entry"] >= cur_price)) else "stop")
        stars = _quality_stars(z.confirm_score, syn["confidence"], z.swept, z.pd_side, z.has_fvg,
                               e["direction"], dist_atr=entry_dist_atr, near_threshold=near_threshold)
        score100 = _quality_score100(z.confirm_score, syn["confidence"], z.swept, z.pd_side,
                                     z.has_fvg, e["direction"], dist_atr=entry_dist_atr,
                                     near_threshold=near_threshold)
        pp_ctx = _pp_context(pivots, cur_price, dirn)                 # calculé une fois, exposé 2 formes
        meta = {
            "score100": score100,
            "ichimoku_bias": ichi.get("bias"),
            "block_type": z.block_type,
            "dist_atr": round(entry_dist_atr, 2),
            "cur_price": round(cur_price, ins.digits),
            "digits": ins.digits,                                    # décimales de l'instrument (affichage exact)
            "status": _status(entry_dist_atr),
            "order_kind": order_kind,
            # Contrat L1/L2 : scénario A = repli sur zone (limite), B = cassure confirmée (stop).
            "scenario": "A",
            "trigger": 0.0,
            "sl_atr": e.get("sl_atr"),                               # distance du SL en ATR (mesure)
            "sl_buffer_atr": e.get("sl_buffer_atr"),                 # marge anti-mèche appliquée
            # LARGEUR DE LA ZONE, en fraction d'ATR (OBSERVATION — 21/07). C'est la cause racine du
            # SL standard que les cours interdisent : une FVG de 0,4 pip (2,5 % de l'ATR) n'est pas
            # une zone, c'est un point. Son SL structurel s'effondre, le plancher de 1 ATR prend le
            # relais, et on obtient exactement le « SL en distance fixe » que
            # DEEP_GESTION_DU_RISQUE.md:300 condamne. Effet secondaire mesuré : un R minuscule fait
            # passer n'importe quel mouvement normal pour une « chasse de stop ».
            # Aucun filtre n'est posé ici : on MESURE d'abord, l'utilisateur tranchera le seuil.
            # Fraîcheur au sens des COURS : ce qui RESTE de l'imbalance, pas le nombre de touches.
            # Mesuré sur 3 724 FVG : 33 % des zones à UNE touche sont déjà entièrement comblées —
            # nous les armons alors qu'elles sont mortes selon SMC:288. Annotation, pas filtre.
            "imbalance_restante": z.imbalance_restante,
            "zone_width_atr": (round((z.zone_hi - z.zone_lo) / atr_val, 4) if atr_val > 0 else None),
            "zone_width_price": round(z.zone_hi - z.zone_lo, 8),
            # Phase B (22/07) — Filtres en observation (shadow). Annotés, aucune porte dure.
            # fvg_dead_observed : FVG mit=1 avec imbalance quasi-nulle = zone déjà comblée (SMC:288).
            "fvg_dead_observed": bool(z.kind == "FVG" and z.mitigations == 1
                                     and z.imbalance_restante is not None
                                     and z.imbalance_restante < fvg_min_imbalance),
            # fvg_thin : FVG trop fine pour que proximal/distal aient un sens (bruit dominant).
            "fvg_thin": bool(z.kind == "FVG" and _zone_w_atr < fvg_min_width_atr),
            # near_y : zone proche du prix = actionable maintenant (dist_atr ≤ seuil).
            "near_y": bool(entry_dist_atr <= near_threshold),
            # Le SL est-il piloté par la STRUCTURE ou par le plancher ? (sl_atr ≈ min_stop_atr = 1,0
            # signifie « plancher », donc distance standard.) Rend le défaut visible d'un coup d'œil.
            "sl_du_plancher": bool(e.get("sl_atr") is not None
                                   and abs(float(e["sl_atr"]) - 1.0) < 1e-6),
            "stars": stars,
            # contrat K5 : clé canonique ("swing"|"day"|"intraday"|"longterm"), libellé humain à part
            "horizon": horizon_key(tf),
            "horizon_label": horizon_label(tf, default_validity_h(tf)),
            "trigger_tf": TRIGGER_TF.get(str(tf).upper(), "M15"),    # UT de déclenchement (cours)
            "validity_h": default_validity_h(tf),                    # durée de validité (h) → pilote l'expiration
            "synergy": syn["context"], "tc": syn["tc"], "tv": syn["tv"],
            # Instantané immuable des briques externes au moment du signal. Les
            # fichiers peuvent être écrasés ensuite ; sans cette copie, une
            # comparaison TC/IA/news a posteriori serait impossible à reproduire.
            "tc_detail": (synergy or {}).get("tc_detail", {}),
            "macro_dxy": (synergy or {}).get("macro_dxy", {}),
            "external_snapshot": {
                "tc": (synergy or {}).get("tc"),
                "tv": (synergy or {}).get("tv"),
                "macro": (synergy or {}).get("macro"),
                "macro_risk": (synergy or {}).get("macro_risk"),
                "news_risk": (synergy or {}).get("news"),
                "ai_risk": (synergy or {}).get("ai_risk"),
                "ai_reason": (synergy or {}).get("ai_reason"),
                "ai_context": (synergy or {}).get("ai_context"),
            },
            "synergy_veto_observed": bool(syn["veto"]),
            "synergy_veto_enforced": bool(syn["veto"] and synergy_veto),
            "of_verdict": of_cf.get("of_verdict", "not_applicable"),
            "of_score": of_cf.get("score"),
            "of_status": ((of_state or {}).get("_status", "MISSING")
                          if ins.confirm_mode == "order_flow" else "NOT_APPLICABLE"),
            "of_veto_enforced": bool(of_cf.get("of_verdict") == "vetoed" and of_veto_enabled),
            "source_status": syn.get("source_status", {}),
            "pivots": pivots,                                        # PP/R1/S1/R2/S2 (formule user)
            "pivots_period": pivots_period,                          # période ET validité des pivots
            "pp": pp_ctx,                                            # repère PP des cours (info, jamais bloquant)
            # Mêmes données à plat (contrat de mesure) : requêtables directement en base sans
            # déballer le sous-objet — c'est ce qui permettra de juger la règle PP à n>=30.
            "pp_side": pp_ctx["side"],
            "pp_aligned": pp_ctx["aligned"],
            # LE JOUR EN CONFIRMATION (annotations, jamais des portes) : qualité d'alignement du
            # couple Jour/4h + veille d'un retournement en formation sur le Jour. `None` quand il
            # n'y a rien à dire — on n'invente pas une alerte pour remplir un champ.
            "day_alignment": day_align,
            "day_watch": day_wch or None,
            # Mêmes données à plat (contrat de mesure) : requêtables sans déballer le sous-objet,
            # c'est ce qui permettra de juger « le Jour aligné apporte-t-il vraiment quelque chose ? ».
            "day_align_case": day_align.get("case"),
            "day_watch_flag": bool(day_wch.get("flag")),
            # Paliers filtrés par le PRIX COURANT (pas par l'entrée) : un niveau déjà franchi n'est
            # pas un objectif et ne doit pas déclencher un « TP1 atteint » immédiat.
            "tp_scenarios": _tp_scenarios(e["entry"], e["tp"], e["sl"], dirn, pivots,
                                          cur_price=cur_price, digits=ins.digits),
            # Filtre de session des cours : ANNOTÉ, jamais un veto. Étendu au H4 le 21/07 : le
            # corpus se contredit sur les killzones en swing (« pas besoin » ICT:750 contre
            # « uniquement dans la session » SMC:516) — seule la mesure peut trancher, encore
            # faut-il annoter TOUS les horizons.
            "session_course": session_note((hour_utc + LOCAL_UTC_OFFSET_H) % 24),
            # Phase B (22/07) — session UTC + veto shadow (annoté, pas bloquant)
            "session_utc": _decision_session,
            "session_veto_observed": bool(_toxic_sessions and _decision_session in _toxic_sessions),
            "heure_utc": hour_utc,                                   # heure RÉELLE de la décision
            "heure_bougie_utc": hour_bougie,                          # ancienne valeur (comparaison)
            "adr": round(adr_val, 8),                                # amplitude quotidienne moyenne
            "adr_tp_ok": bool(adr_val > 0 and e["risk_dist"] <= adr_val),  # TP 1R atteignable dans l'ADR
            "abnormal_candle": abnormal,                             # spike anormal (garde-fou, mesuré)
            "pd_range_fib": pd_range_fib,
            "liquidity": _liquidity_ctx(dirn, e["entry"], e["tp"], eq_highs, eq_lows,
                                        sl=e["sl"]),   # cibles ET pools sous le stop (cours)
            # Confluences FUSION (OTE / niveaux ronds / W1 / régime EMA50) — OBSERVÉES + mesurées,
            # n'altèrent PAS les étoiles (rareté préservée) ni l'entrée (ancrage honnête : shadow d'abord).
            "fusion": fusion_mod.confluences(dirn, d1, pd_range_fib, e["entry"], ins.klass, ins.digits, atr_val),
            "shadow": shadow_mod.build_variants(
                e["entry"], e["sl"], atr_val, dirn, hour_utc, news_flag,
                current_price=cur_price, proximal=z.proximal),
        }
        if retest_enforce and retest_verdict is not None:
            # Les TROIS objets du §7 restent séparés dans la mesure : la zone, la liquidité, et le
            # niveau d'invalidation. Plus l'étape atteinte, pour pouvoir dire pourquoi ça passe.
            meta.update(retest_verdict.as_meta())
            meta["scenario"] = "RETEST"
            meta["source_cours"] = "INJONCTIONS_2026-08-17"
            meta["sl_base"] = e.get("sl_base")
            meta["sl_mode"] = e.get("sl_mode")
            meta["obstacle_structurel"] = _obst
        setups.append(Setup(
            symbol=symbol, instrument_class=ins.klass, tf=tf, kind=z.kind, side=z.side,
            direction=e["direction"], zone_id=zid, entry=e["entry"], sl=e["sl"], tp=e["tp"],
            rr=e["rr"], atr=round(atr_val, 8), risk_pct=risk_pct_base, bias_d1=bias.d1, bias_h4=bias.h4,
            pd_side=z.pd_side, fib_pos=round(z.fib_pos, 4), swept=z.swept,
            confirm_mode=z.confirm_mode, confirm_score=z.confirm_score, fingerprint=zid, meta=meta,
        ))

        # ── SCÉNARIO B : la MÊME idée jouée en CASSURE CONFIRMÉE (ordre STOP) ─────────────────
        #
        # ⚠️ RECTIFICATION DU 21/07 — CE COMMENTAIRE AFFIRMAIT UNE CHOSE FAUSSE.
        # Il disait : « les cours enseignent DEUX entrées sur une zone : le repli ET la cassure ».
        # Vérifié sur TOUT le corpus : c'est FAUX. Les entrées de zone SMC/ICT enseignées sont
        # EXCLUSIVEMENT des ordres LIMITES (DEEP_STRATEGIE_RENTABLE.md:332,370 ;
        # DEEP_SMART_MONEY_CONCEPTS.md:293,445). Le SEUL ordre stop d'entrée du corpus est le
        # straddle news (DEEP_SMART_MONEY_CONCEPTS.md:561-563) — et là le cours ordonne d'ANNULER
        # la jambe opposée, en nommant le double déclenchement « le danger ».
        # Ce que les cours enseignent bel et bien, c'est DEUX ORDRES LIMITES sur une zone avec le
        # risque RÉPARTI (§8.4, :389/:619/:632 — « 0,5R + 0,5R », « le MÊME SL »).
        #
        # Le scénario B reste produit — le retirer serait un CHOIX DE MÉTHODE, pas une correction,
        # et il doit passer par la mesure comme tout le reste. Mais il est désormais TAGUÉ comme
        # NON ENSEIGNÉ, pour qu'aucune lecture du code ne puisse plus le croire fidèle aux cours.
        # (Écart connu et assumé : nos jumeaux ont des SL DIFFÉRENTS, là où §8.4 dit « même SL ».)
        #
        # Il n'est produit que si sa géométrie est saine — sinon rien : mieux vaut un plan de moins
        # qu'un plan bancal.
        # En mode RETEST, le scénario B est INTERDIT : c'est un ordre STOP posé sur la cassure,
        # c'est-à-dire exactement le « chasser le prix » que le §11 proscrit (« si le prix a déjà
        # effectué une forte impulsion après la cassure, NE PAS acheter au sommet »).
        if not scenario_b or retest_enforce:
            continue
        b = build_breakout(z, atr_val, cur_price, sl_buffer_atr=sl_buffer_atr)
        if b is None:
            continue
        b_dist_atr = abs(cur_price - b["entry"]) / atr_val if atr_val > 0 else 0.0
        meta_b = dict(meta)
        meta_b.update({
            "scenario": "B",
            "order_kind": "stop",
            # Tag d'honnêteté (21/07) : cette jambe n'a AUCUNE source dans les cours. Elle est
            # mesurée comme toutes les autres briques, mais elle ne doit jamais être présentée
            # comme « conforme à la méthode » dans un message ou un rapport.
            "source_cours": "NON_ENSEIGNE",
            "trigger": b["trigger"],
            "break_level": b["level"],
            "break_confirm_rule": "clôture de corps au-delà du niveau (UT du setup)",
            # Une cassure DÉJÀ actée par une clôture de corps est notée : c'est la confirmation des
            # cours. On ne la fabrique pas — on l'observe sur les bougies closes de l'UT du setup.
            "break_confirmed": body_closed_beyond(h4, b["level"], dirn,
                                                  since_ts=int(z.formed_ts or z.created_ts or 0)),
            "dist_atr": round(b_dist_atr, 2),
            "status": _status(b_dist_atr),
            "sl_atr": b.get("sl_atr"),
            "sl_buffer_atr": b.get("sl_buffer_atr"),
            "tp_scenarios": _tp_scenarios(b["entry"], b["tp"], b["sl"], dirn, pivots,
                                          cur_price=cur_price, digits=ins.digits),
            "liquidity": _liquidity_ctx(dirn, b["entry"], b["tp"], eq_highs, eq_lows,
                                        sl=b["sl"]),
            "shadow": shadow_mod.build_variants(b["entry"], b["sl"], atr_val, dirn, hour_utc,
                                                news_flag, current_price=cur_price,
                                                proximal=z.proximal),
        })
        zid_b = f"{zid}:B"
        # UNE IDÉE = UNE POSITION (leçon du 21/07 04h13 : les deux scénarios USDCHF de la MÊME zone
        # se sont remplis à 11 min d'intervalle → risque DOUBLÉ sur une seule idée, même stop, même
        # invalidant). Les cours enseignent de diviser le risque sur DEUX ZONES, pas sur deux fois la
        # même. Deux garde-fous : chacun porte l'identifiant de son JUMEAU (l'EA retire l'autre dès
        # qu'un est rempli) et les deux se PARTAGENT le risque de l'idée.
        meta["twin"] = zid_b
        meta_b["twin"] = zid
        setups[-1].risk_pct = risk_pct_base / 2.0   # A : moitié du risque de l'idée
        setups.append(Setup(
            symbol=symbol, instrument_class=ins.klass, tf=tf, kind=z.kind, side=z.side,
            direction=b["direction"], zone_id=zid_b, entry=b["entry"], sl=b["sl"], tp=b["tp"],
            rr=b["rr"], atr=round(atr_val, 8), risk_pct=0.5, bias_d1=bias.d1, bias_h4=bias.h4,
            pd_side=z.pd_side, fib_pos=round(z.fib_pos, 4), swept=z.swept,
            confirm_mode=z.confirm_mode, confirm_score=z.confirm_score, fingerprint=zid_b,
            meta=meta_b,
        ))

    # dedup : 1 SEUL setup par (SENS, SCÉNARIO) = le plus proche/actionnable. Évite les doublons
    # (OB + FVG du même sens qui produisaient 2 signaux quasi identiques, ex. USTECm/JP225m).
    # La dimension SCÉNARIO est indispensable depuis le LOT 4 : A (repli) et B (cassure) sont deux
    # plans distincts de la même idée — sans elle, le plan B serait silencieusement écrasé.
    seen_key: set[tuple[str, str]] = set()
    seen_id: set[str] = set()
    uniq: list[Setup] = []
    for s in sorted(setups, key=lambda s: abs(last_close - s.entry)):
        key = (s.direction, str((s.meta or {}).get("scenario", "A")))
        if s.zone_id in seen_id or key in seen_key:
            continue
        seen_id.add(s.zone_id)
        seen_key.add(key)
        uniq.append(s)

    # JUMEAUX ORPHELINS (22/07) — bug d'exécution corrigé.
    # Le dedup garde UN A et UN B par sens, mais ils peuvent venir de DEUX ZONES DIFFÉRENTES :
    # le A de la zone 1 (twin → zone1:B) survit, le B de la zone 2 (twin → zone2:A) survit, et
    # leurs jumeaux respectifs (zone1:B, zone2:A) sont écartés par le dedup. Résultat : deux idées
    # DIFFÉRENTES, chacune à demi-risque, portant un lien « jumeau » vers un plan JAMAIS publié.
    # L'EA cherche à annuler ce jumeau quand l'autre se remplit (OmniZoneExec.mqh:1048), ne le
    # trouve pas → l'annulation ne se déclenche jamais, et les deux peuvent se remplir.
    # On COUPE tout lien jumeau qui ne pointe pas vers un plan RÉELLEMENT publié : un setup dont le
    # jumeau a disparu redevient un plan autonome propre (twin vide), et l'EA ne court plus après un
    # fantôme. Il garde son demi-risque — c'est CONSERVATEUR (sous-risqué, jamais sur-risqué) : on
    # ne restaure pas le plein risque à chaud sur du code d'exécution, on sécurise d'abord.
    publies = {s.zone_id for s in uniq}
    for s in uniq:
        tw = (s.meta or {}).get("twin", "")
        if tw and tw not in publies:
            s.meta["twin"] = ""
            s.meta["twin_orphelin_coupe"] = True     # tracé pour la mesure : combien de fois ça arrive
    return bias, kept, uniq
