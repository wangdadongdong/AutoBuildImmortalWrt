"""Recursive pivot/move engine — no level mix, no level skip."""

from __future__ import annotations

from dataclasses import dataclass, field

from .axioms import combine, complete, extend, leave, move_from_pivots
from .invariants import check_pivot
from .structure import strokes_from_bars
from .types import Direction, KLine, Move, Pivot


@dataclass
class LevelResult:
    level: int
    moves: list[Move] = field(default_factory=list)
    pivots: list[Pivot] = field(default_factory=list)  # completed + open
    open_pivot: Pivot | None = None


@dataclass
class AnalysisResult:
    bars_in: int
    bars_merged: int
    levels: dict[int, LevelResult]
    fenxing_count: int

    def summary(self) -> dict:
        rows = []
        for lv in sorted(self.levels):
            r = self.levels[lv]
            completed = sum(1 for p in r.pivots if p.completed)
            open_ = 1 if r.open_pivot is not None else 0
            rows.append(
                {
                    "level": lv,
                    "moves": len(r.moves),
                    "pivots_completed": completed,
                    "pivots_open": open_,
                    "pivot_total": completed + open_,
                }
            )
        return {
            "bars_in": self.bars_in,
            "bars_merged": self.bars_merged,
            "fenxings": self.fenxing_count,
            "levels": rows,
        }


def pivots_from_moves(moves: list[Move]) -> tuple[list[Pivot], Pivot | None]:
    """
    Walk a same-level move sequence; emit completed pivots + optional open one.

    Strict A4–A8: only consecutive alternating triples with overlap start a pivot.
    """
    if len(moves) < 3:
        return [], None

    completed: list[Pivot] = []
    i = 0
    open_pivot: Pivot | None = None

    while i < len(moves):
        if open_pivot is None:
            if i + 2 >= len(moves):
                break
            m1, m2, m3 = moves[i], moves[i + 1], moves[i + 2]
            try:
                open_pivot = combine(m1, m2, m3)
                # enforce I6 — discard structurally short pivots
                chk = check_pivot(open_pivot)
                if not chk.ok and any(v.startswith("I6") for v in chk.violations):
                    open_pivot = None
                    i += 1
                    continue
                i += 3
            except ValueError:
                i += 1
                continue
        else:
            m = moves[i]
            if leave(open_pivot, m):
                completed.append(complete(open_pivot))
                open_pivot = None
                # do not advance i — this leave move may start the next triple
                continue
            try:
                open_pivot = extend(open_pivot, m)
                i += 1
            except ValueError:
                # direction/overlap edge case: force complete and retry
                completed.append(complete(open_pivot))
                open_pivot = None
                continue

    return completed, open_pivot


def moves_from_pivots(pivots: list[Pivot]) -> list[Move]:
    """
    Connect consecutive same-level pivots into directed moves (shared endpoints).

    Direction: UP if later pivot midpoint >= earlier midpoint, else DOWN.
    """
    if len(pivots) < 2:
        return []
    level = pivots[0].level
    for p in pivots:
        if p.level != level:
            raise ValueError("moves_from_pivots: level mix (串)")

    moves: list[Move] = []
    for a, b in zip(pivots, pivots[1:]):
        mid_a = (a.zd + a.zg) / 2
        mid_b = (b.zd + b.zg) / 2
        direction = Direction.UP if mid_b >= mid_a else Direction.DOWN
        # If same direction as previous, still emit — alternate_fix later
        moves.append(move_from_pivots(direction, [a, b]))

    return _alternating_shared(moves)


def _alternating_shared(moves: list[Move]) -> list[Move]:
    if not moves:
        return []
    out = [moves[0]]
    for m in moves[1:]:
        if m.direction == out[-1].direction:
            # merge path: extend previous move's end to m.end if rising chain
            # For pivot-to-pivot chain, skip same-direction to keep +−+ pattern
            continue
        out.append(m)
    return out


def analyze(
    bars: list[KLine],
    *,
    max_level: int = 3,
    apply_inclusion: bool = True,
) -> AnalysisResult:
    """
    Full recursive analysis up to max_level.

    Level 0 moves come from fenxing strokes.
    Level L pivots come from level (L-1) moves.
    Level L moves come from chaining level L pivots.
    """
    merged, fenxings, moves0 = strokes_from_bars(
        bars, apply_inclusion=apply_inclusion
    )
    levels: dict[int, LevelResult] = {
        0: LevelResult(level=0, moves=moves0, pivots=[], open_pivot=None)
    }

    moves = moves0
    for L in range(1, max_level + 1):
        if len(moves) < 3:
            break
        completed, open_p = pivots_from_moves(moves)
        all_pivots = list(completed)
        if open_p is not None:
            all_pivots.append(open_p)
        levels[L] = LevelResult(
            level=L,
            moves=[],
            pivots=completed,
            open_pivot=open_p,
        )
        # Build next-level moves from completed pivots only (stable)
        if len(completed) < 2:
            break
        next_moves = moves_from_pivots(completed)
        levels[L].moves = next_moves
        moves = next_moves

    return AnalysisResult(
        bars_in=len(bars),
        bars_merged=len(merged),
        levels=levels,
        fenxing_count=len(fenxings),
    )


def pivot_events(result: AnalysisResult) -> list[dict]:
    """Flat list of pivot events for JSON/CSV reports."""
    events: list[dict] = []
    for lv, lr in sorted(result.levels.items()):
        if lv == 0:
            continue
        seq = list(lr.pivots)
        if lr.open_pivot is not None:
            seq.append(lr.open_pivot)
        for idx, p in enumerate(seq):
            t0 = _pivot_time_range(p)
            events.append(
                {
                    "level": lv,
                    "index": idx,
                    "zd": p.zd,
                    "zg": p.zg,
                    "completed": p.completed,
                    "constituents": len(p.constituents),
                    "start_label": t0[0],
                    "end_label": t0[1],
                    "interval_width": p.zg - p.zd,
                }
            )
    return events


def _pivot_time_range(p: Pivot) -> tuple[str, str]:
    labels: list[str] = []
    for m in p.constituents:
        for pv in m.pivots:
            if pv.kline is not None:
                labels.append(pv.kline.label)
            else:
                # recurse one level for labels
                for m2 in pv.constituents:
                    for pv2 in m2.pivots:
                        if pv2.kline is not None:
                            labels.append(pv2.kline.label)
    if not labels:
        return ("?", "?")
    return labels[0], labels[-1]
