"""Executable axioms A1–A8."""

from __future__ import annotations

from .intervals import move_interval, overlap3
from .types import Direction, Fenxing, FenxingKind, KLine, Move, Pivot


def pivot0(k: KLine) -> Pivot:
    """A1 — every K-line is a level-0 pivot."""
    return Pivot(level=0, interval=k.interval, kline=k)


def share(first: Move, second: Move) -> Fenxing:
    """
    A3 — fenxing as shared endpoint of two opposite adjacent moves.

    Requires first.end structurally identical to second.start.
    """
    if first.level != second.level:
        raise ValueError("share: level mix (串) — moves must share the same level")
    if first.direction == second.direction:
        raise ValueError("share: moves must be opposite")
    if not _same_endpoint(first.end, second.start):
        raise ValueError("share: moves do not share an endpoint pivot")

    kind = (
        FenxingKind.TOP
        if first.direction == Direction.UP
        else FenxingKind.BOTTOM
    )
    return Fenxing(
        level=first.level,
        kind=kind,
        shared=first.end,
        first=first,
        second=second,
    )


def combine(m1: Move, m2: Move, m3: Move) -> Pivot:
    """
    A4 + A5 + A6 — three opposite level-n moves with overlap → level-(n+1) pivot.

    Direction pattern must be +−+ or −+−.
    Levels must be identical (no mix). Result level is n+1 (no skip).
    """
    _assert_same_level(m1, m2, m3)
    n = m1.level
    if not _alternating(m1.direction, m2.direction, m3.direction):
        raise ValueError("combine: directions must alternate (+−+ or −+−)")

    omega = overlap3(move_interval(m1), move_interval(m2), move_interval(m3))
    if omega is None:
        raise ValueError("combine: empty triple overlap — not a pivot")

    return Pivot(
        level=n + 1,  # A6: exactly +1
        interval=omega,
        constituents=(m1, m2, m3),
        completed=False,
    )


def extend(pivot: Pivot, move: Move) -> Pivot:
    """
    A7 — if move still overlaps the pivot interval, absorb it as extension.

    Move level must be pivot.level - 1 (no mix / no skip).
    """
    if pivot.level < 1:
        raise ValueError("extend: level-0 pivots are atomic")
    expected = pivot.level - 1
    if move.level != expected:
        raise ValueError(
            f"extend: move level {move.level} != constituent level {expected} (串/跳)"
        )
    if pivot.completed:
        raise ValueError("extend: pivot already completed")

    mi = move_interval(move)
    if not pivot.interval.overlaps(mi):
        raise ValueError("extend: move does not overlap pivot — use leave()")

    # Keep original ZD/ZG (standard Chan: 中枢区间取前三段重叠; 延伸不改ZG/ZD)
    return Pivot(
        level=pivot.level,
        interval=pivot.interval,
        constituents=pivot.constituents + (move,),
        completed=False,
    )


def leave(pivot: Pivot, move: Move) -> bool:
    """
    A8 — True iff move does not overlap pivot (pivot should be marked complete).

    Caller is responsible for freezing the pivot; this predicate stays pure.
    """
    if pivot.level < 1:
        raise ValueError("leave: level-0 pivots are atomic")
    expected = pivot.level - 1
    if move.level != expected:
        raise ValueError(
            f"leave: move level {move.level} != constituent level {expected} (串/跳)"
        )
    return not pivot.interval.overlaps(move_interval(move))


def complete(pivot: Pivot) -> Pivot:
    """Mark a pivot completed after leave() is True."""
    return Pivot(
        level=pivot.level,
        interval=pivot.interval,
        kline=pivot.kline,
        constituents=pivot.constituents,
        completed=True,
    )


def move_from_pivots(direction: Direction, pivots: list[Pivot]) -> Move:
    """Build a Move; enforces A2 / A5 (uniform pivot level)."""
    if not pivots:
        raise ValueError("empty pivots")
    level = pivots[0].level
    return Move(level=level, direction=direction, pivots=tuple(pivots))


def _alternating(d1: Direction, d2: Direction, d3: Direction) -> bool:
    return d1 == d3 and d1 == d2.opposite()


def _assert_same_level(m1: Move, m2: Move, m3: Move) -> None:
    if not (m1.level == m2.level == m3.level):
        raise ValueError(
            f"combine: level mix (串) {[m1.level, m2.level, m3.level]}"
        )


def _same_endpoint(a: Pivot, b: Pivot) -> bool:
    if a.level != b.level:
        return False
    if a.level == 0:
        if a.kline is None or b.kline is None:
            return False
        return a.kline.t == b.kline.t
    return a.interval == b.interval and a.constituents == b.constituents
