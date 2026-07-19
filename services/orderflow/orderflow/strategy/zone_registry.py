"""Orchestrateur zone-based (le conducteur) — assemble la séquence des cours pour un symbole.

biais D1→H4 (VETO) → cartographie POI (OB + FVG, sens du biais) → péremption (mitigation/CHoCH) →
filtre premium/discount → annotation liquidité/sweep → confirmation de réaction (order flow crypto /
price-action forex-métaux / direct) → entrée limite (−0.70 ATR, SL distal, TP 1R).

Sortie : (bias, zones, setups). Les zones = carte des POI (feed POI_<SYM>.txt) ; les setups = entrées
armées (l'EA pose les ordres limites sur la démo). zone_id déterministe = dedup.
"""
from __future__ import annotations

from . import bias as bias_mod
from . import fusion as fusion_mod
from . import ichimoku as ichimoku_mod
from . import pivots as pivots_mod
from . import shadow as shadow_mod
from . import synergy as synergy_mod
from . import zones as zones_mod
from .confirm import direct as confirm_direct
from .confirm import orderflow as confirm_of
from .confirm import price_action as confirm_pa
from .confirm.base import Confirmation
from .entry import adr, atr, build_entry
from .instruments import Instrument
from .premium_discount import zone_pd_ok
from .liquidity import swept_before_zone, equal_levels
from .structure import find_swings, detect_choch
from .types import Bias, Setup, Zone


def make_zone_id(z: Zone, digits: int) -> str:
    return f"{z.symbol}:{z.tf}:{z.kind}:{z.side}:{round(z.proximal, digits)}:{round(z.distal, digits)}"


def _tp_scenarios(entry: float, tp1: float, sl: float, direction: int, pivots: dict | None) -> list[dict]:
    """Objectifs TECHNIQUES (décision utilisateur 2026-07-19) : ACHAT → R1/R2/R3, VENTE → S1/S2/S3.

    Les TP affichés/mesurés sont les niveaux de structure (pivots support/résistance), PAS des
    multiples du risque : l'ancien tri par proximité mélangeait 1R/PP/R1 et faisait souvent du
    3e TP un simple R1 — plafond artificiel dans une tendance fluide. Le `r` (× le risque) est
    conservé sur chaque niveau à titre d'INFORMATION et de contrôle uniquement.
    Le TP de l'ORDRE exécuté reste le FIX 1R (charte, mesuré) — affiché à part par notify ;
    il ne sert ici de repli que si aucun pivot n'est exploitable."""
    risk = abs(entry - sl) or 1e-9
    wanted = ("R1", "R2", "R3") if direction > 0 else ("S1", "S2", "S3")
    out: list[dict] = []
    for name in wanted:
        v = (pivots or {}).get(name)
        if v is None:
            continue
        # Un niveau DERRIÈRE l'entrée ne peut pas être un objectif (le prix l'a déjà dépassé).
        if (direction > 0 and v <= entry) or (direction < 0 and v >= entry):
            continue
        out.append({"price": round(v, 8), "kind": name,
                    "r": round(abs(v - entry) / risk, 1)})
    if not out:
        # Pivots absents, ou prix déjà au-delà de R3/S3 : on retombe sur l'objectif de
        # l'ordre réel (1R) pour garder un TP1 de suivi (alerte lifecycle comprise).
        out.append({"price": round(tp1, 8), "kind": "1R", "r": 1.0})
    for i, l in enumerate(out, 1):                        # numérotation claire TP1/TP2/TP3
        l["name"] = f"TP{i}"
    return out


def _quality_raw(confirm_score: float, synergy_conf: float, swept: bool, pd_side: str,
                 has_fvg: bool, direction: str = "long") -> float:
    """Somme brute 0..5 des confluences — base commune des étoiles ET du score /100.
    Barème (plancher 0, pas 1) :
      - confirmation : ne compte qu'AU-DESSUS de 0.5 (une confirmation molle ne rapporte rien).
      - synergie TC/TV alignée : gros bonus (c'est ce qui est mesuré porteur, et c'est rare).
      - sweep / bon côté premium-discount / FVG : confluences additionnelles.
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
    return s


def _quality_stars(confirm_score: float, synergy_conf: float, swept: bool, pd_side: str,
                   has_fvg: bool, direction: str = "long") -> int:
    """Note de RARETÉ 0..5. 0 = signal standard SANS étoile (la majorité) — les étoiles se MÉRITENT."""
    return max(0, min(5, round(_quality_raw(confirm_score, synergy_conf, swept, pd_side, has_fvg, direction))))


def _quality_score100(confirm_score: float, synergy_conf: float, swept: bool, pd_side: str,
                      has_fvg: bool, direction: str = "long") -> int:
    """Score /100 (même mécanique que les étoiles, échelle fine pour le message court).
    Bandes affichées : 🟢 ≥90 A+ · 🟡 75-89 bon · 🟠 60-74 prudence · 🔴 <60 faible.
    Honnêteté : c'est une note de CONFLUENCE (ce qui s'aligne), pas une probabilité de gain."""
    return max(0, min(100, round(_quality_raw(confirm_score, synergy_conf, swept, pd_side, has_fvg, direction) * 20)))


def _status(dist_atr: float) -> str:
    if dist_atr <= 0.5:
        return "ACTIONNABLE MAINTENANT"
    if dist_atr <= 2.0:
        return "APPROCHE"
    return "EN ATTENTE (limite loin)"


def _confirm(ins: Instrument, zone: Zone, ltf_bars, of_state, h4,
             of_veto_enabled: bool = False, of_arm_min: int = 25) -> Confirmation:
    """Confirmation primaire (par instrument) OR confirmation Ichimoku (outil des cours, chemin additionnel)."""
    if ins.confirm_mode == "order_flow":
        # Un veto OF explicite ne peut pas être annulé par Ichimoku. En Shadow,
        # enforce_veto=False conserve néanmoins le scénario pour mesurer ce veto.
        return confirm_of.check(zone, of_state, arm_min=of_arm_min,
                                enforce_veto=of_veto_enabled)
    elif ins.confirm_mode == "direct":
        c = confirm_direct.check(zone, None)
    else:
        c = confirm_pa.check(zone, ltf_bars)
    if c.armed:
        return c
    # chemin OR : Ichimoku aligné confirme aussi la réaction (Tenkan/Kijun + nuage)
    if h4 and ichimoku_mod.confirms(h4, zone.dir):
        zone.confirm_mode = (zone.confirm_mode + "+ichimoku") if zone.confirm_mode else "ichimoku"
        zone.confirm_score = max(zone.confirm_score, 0.4)
        return Confirmation(True, zone.confirm_score, "confirmé par Ichimoku")
    return c


MAX_SETUPS_PER_SYMBOL = 2      # cap dur d'exposition par symbole/sens (anti sur-exposition, finding review)
MAX_DIST_ATR = 8.0             # au-delà, la zone est trop loin pour être actionnable (malus near=N, souple)

# Horizon/type d'un signal selon son timeframe → (libellé, durée de validité en heures).
# Le cycle de vie (lifecycle) adapte expiration/clôture à cette durée : intraday≠swing≠long terme.
_HORIZON = {
    "M15": ("⚡ intraday (quelques heures)", 8),
    "H1":  ("🕐 day-trade (la journée)", 12),
    "H4":  ("📅 swing (quelques jours)", 96),
    "D1":  ("🗓️ long terme (semaines)", 336),
}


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


def _liquidity_ctx(direction: int, entry: float, tp: float, eq_highs: list, eq_lows: list) -> dict:
    """Draw-on-liquidity (cours) : pour un ACHAT, les equal highs AU-DESSUS de l'entrée sont des cibles de
    liquidité (le prix "va chercher" ces stops) ; miroir en VENTE. Annotation PURE (mesure/affichage) — n'altère
    ni l'entrée, ni le SL, ni les étoiles (rareté préservée, ancrage honnête : on MESURE avant de gater)."""
    if direction > 0:
        pool = sorted(l for l in eq_highs if l > entry)
        side = "equal_highs_above"
    else:
        pool = sorted((l for l in eq_lows if l < entry), reverse=True)
        side = "equal_lows_below"
    nearest = pool[0] if pool else None
    beyond_tp = bool(nearest is not None and ((direction > 0 and nearest >= tp) or (direction < 0 and nearest <= tp)))
    return {"pools": len(pool), "side": side,
            "nearest": round(nearest, 8) if nearest is not None else None, "beyond_tp": beyond_tp}


def map_symbol(ins: Instrument, d1: list, h4: list, ltf_bars=None, of_state=None,
               tf: str = "H4", lb: int = 2, news_flag: float = 0.0,
               pilot_fvg_needs_sweep: bool = True, synergy: dict | None = None,
               abnormal_atr_k: float = 3.5, veto_abnormal: bool = False,
               multi_ob: int = 1, choch_perime: bool = False, pd_dealing_range: bool = False,
               equal_tol_atr: float = 0.0, synergy_veto: bool = False,
               of_veto_enabled: bool = False,
               of_arm_min: int = 25) -> tuple[Bias, list[Zone], list[Setup]]:
    symbol = ins.symbol
    bias = bias_mod.compute_bias(symbol, d1, h4, lb)
    if bias.veto or bias.direction == "none":
        return bias, [], []

    direction = 1 if bias.direction == "long" else -1
    swings = find_swings(h4, lb)
    range_lo, range_hi = _dealing_range(swings, h4)
    last_close = h4[-1].close if h4 else 0.0

    # Cartographie POI dans le sens du biais. L'OB PILOTE l'entrée (cours : on entre par la ZONE) ;
    # combo sweep+FVG = candidat en MESURE shadow (seuil d'adoption pré-enregistré PF>=1.25,
    # AUCUN résultat encore — le sweep n'était jamais loggé ; cf. PLAN_APPLICATION items D/J).
    zones: list[Zone] = []
    zones += zones_mod.find_order_blocks(h4, swings, direction, symbol=symbol, tf=tf, max_ob=multi_ob)
    zones += zones_mod.find_fvg(h4, direction, symbol=symbol, tf=tf)

    atr_val = atr(h4, period=14)
    adr_val = adr(d1, period=14)                   # amplitude quotidienne moyenne (réalisme TP / contexte)
    # bougie H4 anormale (spike = piège) : amplitude de la dernière close >> k·ATR (garde-fou FUSION)
    abnormal = bool(h4 and atr_val > 0 and h4[-1].amplitude > abnormal_atr_k * atr_val)
    pivots = pivots_mod.from_prev_day(d1)          # contexte : niveaux pivots du jour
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
    setups: list[Setup] = []
    kept: list[Zone] = []

    for z in zones:
        # péremption : bougies postérieures à la FIN DE FORMATION (pas de la création) — corrige le off-by-one
        after = [b for b in h4 if b.ts > (z.formed_ts or z.created_ts)]
        zones_mod.refresh_zone_status(z, after)
        if z.status in ("mitigated", "invalidated", "weak_base"):
            kept.append(z)
            continue
        if z.kind == "FVG" and z.mitigations > 1:      # FVG : fraîche, mit ≤ 1
            z.status = "mitigated"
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
        if not pd_ok:
            z.status = "invalidated"
            kept.append(z)
            continue

        # annotation liquidité (sweep) + classification breaker/mitigation-block
        z.swept = swept_before_zone(h4, z.zone_lo, z.zone_hi, direction)
        z.block_type = "breaker" if z.swept else ("mitigation" if z.kind == "OB" and not z.has_fvg else "ob")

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
                        of_veto_enabled=of_veto_enabled, of_arm_min=of_arm_min)
        z.armed = conf.armed
        kept.append(z)
        if not conf.armed:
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
        e = build_entry(z, atr_val, fvg_bounds=fvg_bounds)
        if e is None:
            continue
        zid = make_zone_id(z, ins.digits)
        hour_utc = int((h4[-1].ts // 3_600_000) % 24) if h4 else 0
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
                               e["direction"])
        score100 = _quality_score100(z.confirm_score, syn["confidence"], z.swept, z.pd_side,
                                     z.has_fvg, e["direction"])
        meta = {
            "score100": score100,
            "ichimoku_bias": ichi.get("bias"),
            "block_type": z.block_type,
            "dist_atr": round(entry_dist_atr, 2),
            "cur_price": round(cur_price, 8),
            "status": _status(entry_dist_atr),
            "order_kind": order_kind,
            "stars": stars,
            "horizon": _HORIZON.get(tf, _HORIZON["H4"])[0],          # type/durée du signal (intraday/swing/long)
            "validity_h": _HORIZON.get(tf, _HORIZON["H4"])[1],       # durée de validité (h) → pilote l'expiration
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
            "tp_scenarios": _tp_scenarios(e["entry"], e["tp"], e["sl"], dirn, pivots),
            "adr": round(adr_val, 8),                                # amplitude quotidienne moyenne
            "adr_tp_ok": bool(adr_val > 0 and e["risk_dist"] <= adr_val),  # TP 1R atteignable dans l'ADR
            "abnormal_candle": abnormal,                             # spike anormal (garde-fou, mesuré)
            "pd_range_fib": pd_range_fib,
            "liquidity": _liquidity_ctx(dirn, e["entry"], e["tp"], eq_highs, eq_lows),  # equal highs/lows (cours)
            # Confluences FUSION (OTE / niveaux ronds / W1 / régime EMA50) — OBSERVÉES + mesurées,
            # n'altèrent PAS les étoiles (rareté préservée) ni l'entrée (ancrage honnête : shadow d'abord).
            "fusion": fusion_mod.confluences(dirn, d1, pd_range_fib, e["entry"], ins.klass, ins.digits, atr_val),
            "shadow": shadow_mod.build_variants(
                e["entry"], e["sl"], atr_val, dirn, hour_utc, news_flag,
                current_price=cur_price),
        }
        setups.append(Setup(
            symbol=symbol, instrument_class=ins.klass, tf=tf, kind=z.kind, side=z.side,
            direction=e["direction"], zone_id=zid, entry=e["entry"], sl=e["sl"], tp=e["tp"],
            rr=e["rr"], atr=round(atr_val, 8), risk_pct=1.0, bias_d1=bias.d1, bias_h4=bias.h4,
            pd_side=z.pd_side, fib_pos=round(z.fib_pos, 4), swept=z.swept,
            confirm_mode=z.confirm_mode, confirm_score=z.confirm_score, fingerprint=zid, meta=meta,
        ))

    # dedup : 1 SEUL setup par SENS (long/short) = le plus proche/actionnable. Évite les doublons (OB + FVG
    # du même sens qui produisaient 2 signaux quasi identiques, ex. USTECm/JP225m). Max 1 long + 1 short.
    seen_dir: set[str] = set()
    seen_id: set[str] = set()
    uniq: list[Setup] = []
    for s in sorted(setups, key=lambda s: abs(last_close - s.entry)):
        if s.zone_id in seen_id or s.direction in seen_dir:
            continue
        seen_id.add(s.zone_id)
        seen_dir.add(s.direction)
        uniq.append(s)
    return bias, kept, uniq
