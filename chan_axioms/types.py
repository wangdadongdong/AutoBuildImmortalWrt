"""Core algebraic data types for the axiom system."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, IntEnum
from typing import Sequence


class Direction(IntEnum):
    UP = 1
    DOWN = -1

    def opposite(self) -> Direction:
        return Direction(-int(self))


class FenxingKind(Enum):
    TOP = "top"
    BOTTOM = "bottom"


@dataclass(frozen=True, slots=True)
class Interval:
    """Closed price interval [low, high]. Empty if low > high."""

    low: float
    high: float

    def __post_init__(self) -> None:
        if self.low > self.high:
            object.__setattr__(self, "low", self.high)
            object.__setattr__(self, "high", self.low)

    @property
    def empty(self) -> bool:
        return self.low > self.high

    def overlaps(self, other: Interval) -> bool:
        return self.low <= other.high and other.low <= self.high

    def intersect(self, other: Interval) -> Interval | None:
        lo = max(self.low, other.low)
        hi = min(self.high, other.high)
        if lo <= hi:
            return Interval(lo, hi)
        return None

    def union_hull(self, other: Interval) -> Interval:
        return Interval(min(self.low, other.low), max(self.high, other.high))


@dataclass(frozen=True, slots=True)
class KLine:
    """Atomic bar. Time is strictly ordered by `t` (int ordinal or unix)."""

    t: int
    high: float
    low: float
    close: float | None = None
    open: float | None = None
    volume: float | None = None
    time_label: str | None = None  # e.g. "2025-03-15" for reports

    def __post_init__(self) -> None:
        if self.high < self.low:
            raise ValueError(f"KLine high < low at t={self.t}")
        if self.close is None:
            object.__setattr__(self, "close", (self.high + self.low) / 2)
        if self.open is None:
            object.__setattr__(self, "open", self.close)

    @property
    def interval(self) -> Interval:
        return Interval(self.low, self.high)

    @property
    def label(self) -> str:
        return self.time_label or str(self.t)


@dataclass(frozen=True, slots=True)
class Pivot:
    """
    Level-n 中枢.

    Level 0: exactly one K-line (A1).
    Level 1: a valid 笔 (A_bi) — 笔≡中枢, not 走势.
    Level ≥2: inductive 中枢 from prior-level 走势 (still only +1).
    """

    level: int
    interval: Interval
    # Level 0 only
    kline: KLine | None = None
    # Level ≥1: ordered constituent 走势 at level-1
    constituents: tuple[Move, ...] = ()
    completed: bool = False

    def __post_init__(self) -> None:
        if self.level < 0:
            raise ValueError("level must be >= 0")
        if self.level == 0:
            if self.kline is None:
                raise ValueError("level-0 pivot requires kline")
            if self.constituents:
                raise ValueError("level-0 pivot cannot have constituents")
        else:
            if self.kline is not None:
                raise ValueError("level>=1 pivot cannot carry a raw kline")
            if len(self.constituents) < 3:
                raise ValueError("level>=1 pivot needs ≥3 constituent moves")

    @property
    def zd(self) -> float:
        return self.interval.low

    @property
    def zg(self) -> float:
        return self.interval.high

    def constituent_level(self) -> int | None:
        if not self.constituents:
            return None
        return self.constituents[0].level


@dataclass(frozen=True, slots=True)
class Move:
    """Level-n 走势: directed path of level-n 中枢. Not a 笔."""

    level: int
    direction: Direction
    pivots: tuple[Pivot, ...]

    def __post_init__(self) -> None:
        if self.level < 0:
            raise ValueError("level must be >= 0")
        if len(self.pivots) < 1:
            raise ValueError("move needs ≥1 pivot")
        for p in self.pivots:
            if p.level != self.level:
                raise ValueError(
                    f"move level {self.level} mixed with pivot level {p.level} (串)"
                )

    @property
    def start(self) -> Pivot:
        return self.pivots[0]

    @property
    def end(self) -> Pivot:
        return self.pivots[-1]

    @property
    def span_count(self) -> int:
        """Number of level-n pivots in this move (K count when level=0)."""
        return len(self.pivots)


@dataclass(frozen=True, slots=True)
class Fenxing:
    """
    Shared endpoint between two adjacent opposite moves (A3).

    Not a pivot — a junction record.
    """

    level: int
    kind: FenxingKind
    shared: Pivot
    first: Move
    second: Move

    def __post_init__(self) -> None:
        if self.first.level != self.level or self.second.level != self.level:
            raise ValueError("fenxing moves must match fenxing level")
        if self.shared.level != self.level:
            raise ValueError("shared pivot level must match fenxing level")
        if self.first.direction == self.second.direction:
            raise ValueError("fenxing requires opposite directions")
        if not _pivot_same(self.first.end, self.shared):
            raise ValueError("first move must end at shared pivot")
        if not _pivot_same(self.second.start, self.shared):
            raise ValueError("second move must start at shared pivot")


def _pivot_same(a: Pivot, b: Pivot) -> bool:
    if a.level != b.level:
        return False
    if a.level == 0:
        return (
            a.kline is not None
            and b.kline is not None
            and a.kline.t == b.kline.t
        )
    return a.interval == b.interval and a.constituents == b.constituents
