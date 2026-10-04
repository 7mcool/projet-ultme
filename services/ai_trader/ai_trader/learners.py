"""Apprenants en ligne — PURS, stdlib, sérialisables en JSON.

OnlineLogit : régression logistique mise à jour à CHAQUE résultat connu (SGD à pas constant : les
données récentes pèsent plus, l'IA suit le présent). Elle estime E[R] d'une triple barrière :
R ∈ [-1, rr] → cible y = (R+1)/(rr+1) ∈ [0, 1] (étiquette douce), donc E[R] = p·(rr+1) − 1.

Track : tableau de bord d'une suite de R (moyenne, IC95, PF, score exponentiel « présent »).
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field


def _sigmoid(z: float) -> float:
    z = max(-30.0, min(30.0, z))
    return 1.0 / (1.0 + math.exp(-z))


@dataclass(slots=True)
class OnlineLogit:
    n: int
    lr: float
    l2: float
    w: list[float] = field(default_factory=list)
    b: float = 0.0
    updates: int = 0

    def __post_init__(self):
        if not self.w:
            self.w = [0.0] * self.n

    def proba(self, x: list[float]) -> float:
        return _sigmoid(self.b + sum(wi * xi for wi, xi in zip(self.w, x)))

    def update(self, x: list[float], y: float) -> None:
        g = self.proba(x) - y
        lr, l2 = self.lr, self.l2
        self.w = [wi - lr * (g * xi + l2 * wi) for wi, xi in zip(self.w, x)]
        self.b -= lr * g
        self.updates += 1

    def to_dict(self) -> dict:
        return {"n": self.n, "lr": self.lr, "l2": self.l2, "w": [round(v, 6) for v in self.w],
                "b": round(self.b, 6), "updates": self.updates}

    @classmethod
    def from_dict(cls, d: dict) -> "OnlineLogit":
        return cls(int(d["n"]), float(d["lr"]), float(d["l2"]), list(d["w"]), float(d["b"]), int(d["updates"]))


def label(r: float, rr: float) -> float:
    return max(0.0, min(1.0, (r + 1.0) / (rr + 1.0)))


def expected_r(p: float, rr: float) -> float:
    return p * (rr + 1.0) - 1.0


@dataclass(slots=True)
class Track:
    n: int = 0
    sum_r: float = 0.0
    sum_r2: float = 0.0
    wins: int = 0
    gross_win: float = 0.0
    gross_loss: float = 0.0
    ew: float = 0.0

    def add(self, r: float, alpha: float) -> None:
        self.n += 1
        self.sum_r += r
        self.sum_r2 += r * r
        if r > 0:
            self.wins += 1
            self.gross_win += r
        else:
            self.gross_loss += -r
        self.ew = r if self.n == 1 else (1 - alpha) * self.ew + alpha * r

    @property
    def mean(self) -> float:
        return self.sum_r / self.n if self.n else 0.0

    @property
    def ci95(self) -> tuple[float, float]:
        if self.n < 2:
            return (float("-inf"), float("inf"))
        var = max(0.0, (self.sum_r2 - self.n * self.mean ** 2) / (self.n - 1))
        h = 1.96 * math.sqrt(var / self.n)
        return (self.mean - h, self.mean + h)

    @property
    def pf(self) -> float:
        return self.gross_win / self.gross_loss if self.gross_loss > 0 else float("inf") if self.gross_win else 0.0

    def to_dict(self) -> dict:
        return {k: (round(v, 6) if isinstance(v, float) else v) for k, v in asdict(self).items()}

    @classmethod
    def from_dict(cls, d: dict | None) -> "Track":
        return cls(**d) if d else cls()


@dataclass(slots=True)
class Skill:
    """Pouvoir prédictif HORS-ÉCHANTILLON sur TOUTES les bougies (pas seulement les trades) :
    erreur quadratique du modèle vs une référence naïve (moyenne passée de R), et justesse du sens."""
    n: int = 0
    sse_model: float = 0.0
    sse_naive: float = 0.0
    sum_r: float = 0.0
    sign_n: int = 0
    sign_ok: int = 0

    def add(self, pred: float, r: float) -> None:
        naive = self.sum_r / self.n if self.n else 0.0
        self.sse_model += (pred - r) ** 2
        self.sse_naive += (naive - r) ** 2
        self.n += 1
        self.sum_r += r
        if r != 0 and pred != 0:
            self.sign_n += 1
            self.sign_ok += (r > 0) == (pred > 0)

    @property
    def r2_oos(self) -> float:
        return 1.0 - self.sse_model / self.sse_naive if self.sse_naive > 0 else 0.0

    @property
    def hit(self) -> float:
        return self.sign_ok / self.sign_n if self.sign_n else 0.0

    def to_dict(self) -> dict:
        return {k: (round(v, 6) if isinstance(v, float) else v) for k, v in asdict(self).items()}

    @classmethod
    def from_dict(cls, d: dict | None) -> "Skill":
        return cls(**d) if d else cls()
