"""Types du domaine stratégie (dataclasses slots). Aucun I/O."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class Bar:
    """Bougie clôturée d'un instrument, unité de temps quelconque (issue de MT5 via BARS_<SYM>_<TF>.csv)."""
    ts: int              # ms epoch de l'ouverture de la bougie
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0

    @property
    def bullish(self) -> bool:
        return self.close > self.open

    @property
    def bearish(self) -> bool:
        return self.close < self.open

    @property
    def amplitude(self) -> float:
        return self.high - self.low

    @property
    def body(self) -> float:
        return abs(self.close - self.open)

    @property
    def body_ratio(self) -> float:
        a = self.amplitude
        return (self.body / a) if a > 0 else 0.0


@dataclass(slots=True)
class Swing:
    """Pivot de structure. `valid` = a produit un BOS (a cassé le pivot opposé précédent)."""
    idx: int
    ts: int
    price: float
    kind: str            # "high" | "low"
    valid: bool = False


@dataclass(slots=True)
class Zone:
    """Point d'intérêt (POI) : Order Block ou FVG. proximal = niveau d'entrée, distal = au-delà = stop."""
    symbol: str
    tf: str
    kind: str            # "OB" | "FVG"
    side: str            # "demand" (achat) | "supply" (vente)
    proximal: float
    distal: float
    impulse_hi: float
    impulse_lo: float
    created_ts: int
    formed_ts: int = 0     # ts de la DERNIÈRE bougie de formation (mitigation comptée APRÈS)
    has_fvg: bool = False
    broke_opposite: bool = False
    swept: bool = False
    mitigations: int = 0
    pd_side: str = ""     # "discount" | "premium" | "mid"
    fib_pos: float = 0.0
    status: str = "fresh"  # fresh | armed | mitigated | invalidated | consumed
    block_type: str = "ob"  # ob | breaker | sweep_simple | mitigation (classification shadow, mesure)
    # SWEEP AU SENS DES COURS (21/07), en OBSERVATION : niveau de liquidité réellement balayé +
    # les trois termes (traverser / clôturer au-delà / cassure de structure ensuite). Distinct de
    # `swept`, qui ne teste que le bord de la zone et ne dit donc rien de la liquidité.
    sweep_cours: dict | None = None
    # Fraction du gap encore NON comblée (1.0 intacte → 0.0 entièrement remplie). C'est le critère
    # de fraîcheur que les cours donnent réellement (SMC:288/297) ; `mitigations` n'en est qu'un
    # proxy. ANNOTATION : aucune décision ne s'en sert aujourd'hui.
    imbalance_restante: float | None = None
    armed: bool = False
    confirm_mode: str = ""
    confirm_score: float = 0.0
    vp_poc: float | None = None
    vp_val: float | None = None
    vp_vah: float | None = None
    absorption: float = 0.0

    @property
    def dir(self) -> int:
        return 1 if self.side == "demand" else -1

    @property
    def zone_lo(self) -> float:
        return min(self.proximal, self.distal)

    @property
    def zone_hi(self) -> float:
        return max(self.proximal, self.distal)

    def contains(self, price: float) -> bool:
        return self.zone_lo <= price <= self.zone_hi

    @property
    def mid(self) -> float:
        return (self.proximal + self.distal) / 2.0


@dataclass(slots=True)
class Bias:
    symbol: str
    d1: str              # "long" | "short" | "range"
    h4: str
    direction: str       # "long" | "short" | "none" (none = VETO : D1/H4 en conflit)
    veto: bool = False
    note: str = ""


@dataclass(slots=True)
class Setup:
    symbol: str
    instrument_class: str
    tf: str
    kind: str
    side: str            # demand | supply
    direction: str       # long | short
    zone_id: str
    entry: float
    sl: float
    tp: float
    rr: float
    atr: float
    risk_pct: float
    bias_d1: str
    bias_h4: str
    pd_side: str
    fib_pos: float
    swept: bool
    confirm_mode: str
    confirm_score: float
    guard_reason: str = ""
    fingerprint: str = ""
    tag: str = "SHADOW démo — non prouvé"
    meta: dict = field(default_factory=dict)
