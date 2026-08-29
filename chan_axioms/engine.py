"""Recursive engine — two-layer model: 中枢 ↔ 分型/走势 (笔≡中枢)."""

from __future__ import annotations

from dataclasses import dataclass, field

from .axioms import combine, complete, extend, leave, move_from_pivots
from .invariants import check_pivot
from .structure import bis_as_pivots
from .types import Direction, KLine, Move, Pivot


@dataclass
class LevelResult:
    level: int
    moves: list[Move] = field(default_factory=list)  # 走势
    pivots: list[Pivot] = field(default_factory=list)  # 中枢 (completed)
    open_pivot: Pivot | None = None


@dataclass
class AnalysisResult:
    bars_in: int
    bars_merged: int
    levels: dict[int, LevelResult]
    fenxing_count: int
    bi_count: int = 0  # number of 笔(=L1 中枢)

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
            "bi_as_pivot": self.bi_count,
            "levels": rows,
            "model": "two-layer (中枢 ↔ 分型/走势); 笔≡中枢",
        }


def pivots_from_moves(moves: list[Move]) -> tuple[list[Pivot], Pivot | None]:
    """Higher-level combine/extend/leave on 走势 sequences (same level only)."""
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
                continue
            try:
                open_pivot = extend(open_pivot, m)
                i += 1
            except ValueError:
                completed.append(complete(open_pivot))
                open_pivot = None
                continue

    return completed, open_pivot


def moves_from_pivots(pivots: list[Pivot]) -> list[Move]:
    """Connect consecutive same-level 中枢 into 走势 (shared endpoints)."""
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
        moves.append(move_from_pivots(direction, [a, b]))
    return _alternating(moves)


def _alternating(moves: list[Move]) -> list[Move]:
    if not moves:
        return []
    out = [moves[0]]
    for m in moves[1:]:
        if m.direction == out[-1].direction:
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
    Two-layer recursion:

      K(=中枢0) --分型/走势--> 笔(=中枢1) --分型/走势--> 中枢2 ...

    Level 1 pivots come from A_bi (笔≡中枢), not from counting a third layer.
    Levels ≥2 chain prior pivots via 走势 and combine (still +1 only).
    """
    merged, fenxings, bis, moves0 = bis_as_pivots(
        bars, apply_inclusion=apply_inclusion
    )
    levels: dict[int, LevelResult] = {
        0: LevelResult(level=0, moves=moves0, pivots=[], open_pivot=None),
        1: LevelResult(level=1, moves=[], pivots=list(bis), open_pivot=None),
    }

    # Level-1 走势: connect 笔-中枢
    if len(bis) >= 2:
        levels[1].moves = moves_from_pivots(bis)

    moves = levels[1].moves
    for L in range(2, max_level + 1):
        if len(moves) < 3:
            break
        completed, open_p = pivots_from_moves(moves)
        levels[L] = LevelResult(
            level=L, moves=[], pivots=completed, open_pivot=open_p
        )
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
        bi_count=len(bis),
    )


def pivot_events(result: AnalysisResult) -> list[dict]:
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
                    "is_bi": lv == 1,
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
                for m2 in pv.constituents:
                    for pv2 in m2.pivots:
                        if pv2.kline is not None:
                            labels.append(pv2.kline.label)
    if not labels:
        return ("?", "?")
    return labels[0], labels[-1]
