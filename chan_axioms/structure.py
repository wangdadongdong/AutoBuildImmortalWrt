"""Geometric fenxing detection and level-0 stroke (move) construction."""

from __future__ import annotations

from dataclasses import dataclass

from .axioms import move_from_pivots, pivot0
from .intervals import include_merge
from .types import Direction, FenxingKind, KLine, Move, Pivot


@dataclass(frozen=True, slots=True)
class RawFenxing:
    """Detected fenxing on merged bars: middle index + kind."""

    index: int
    kind: FenxingKind
    pivot: Pivot


def is_top_fenxing(a: KLine, b: KLine, c: KLine) -> bool:
    """Middle bar has highest high and highest low."""
    return b.high >= a.high and b.high >= c.high and b.low >= a.low and b.low >= c.low


def is_bottom_fenxing(a: KLine, b: KLine, c: KLine) -> bool:
    """Middle bar has lowest high and lowest low."""
    return b.high <= a.high and b.high <= c.high and b.low <= a.low and b.low <= c.low


def detect_fenxings(merged: list[KLine]) -> list[RawFenxing]:
    """Scan merged bars for all geometric fenxings (may include consecutive same kind)."""
    out: list[RawFenxing] = []
    for i in range(1, len(merged) - 1):
        a, b, c = merged[i - 1], merged[i], merged[i + 1]
        if is_top_fenxing(a, b, c):
            out.append(RawFenxing(i, FenxingKind.TOP, pivot0(b)))
        elif is_bottom_fenxing(a, b, c):
            out.append(RawFenxing(i, FenxingKind.BOTTOM, pivot0(b)))
    return out


def alternate_fenxings(raw: list[RawFenxing]) -> list[RawFenxing]:
    """
    Keep an alternating top/bottom sequence.

    When two same-kind fenxings appear in a row, keep the more extreme one
    (higher high for tops, lower low for bottoms).
    """
    if not raw:
        return []
    chosen: list[RawFenxing] = [raw[0]]
    for fx in raw[1:]:
        prev = chosen[-1]
        if fx.kind != prev.kind:
            chosen.append(fx)
            continue
        assert prev.pivot.kline is not None and fx.pivot.kline is not None
        pk, fk = prev.pivot.kline, fx.pivot.kline
        if fx.kind == FenxingKind.TOP and fk.high >= pk.high:
            chosen[-1] = fx
        elif fx.kind == FenxingKind.BOTTOM and fk.low <= pk.low:
            chosen[-1] = fx
    return chosen


def strokes_from_bars(
    bars: list[KLine],
    *,
    apply_inclusion: bool = True,
    min_bars_per_stroke: int = 5,
) -> tuple[list[KLine], list[RawFenxing], list[Move]]:
    """
    Build level-0 moves from raw K-lines.

    1) Detect + alternate fenxings
    2) Select stroke vertices (min span, keep extremes)
    3) Connect consecutive vertices → moves sharing endpoint K
    """
    if len(bars) < 3:
        return bars, [], []

    merged = include_merge(bars) if apply_inclusion else list(bars)
    pivots = [pivot0(k) for k in merged]
    raw = alternate_fenxings(detect_fenxings(merged))
    vertices = select_stroke_vertices(raw, min_bars_per_stroke=min_bars_per_stroke)
    moves = _moves_from_vertices(vertices, pivots)
    return merged, raw, moves


def select_stroke_vertices(
    raw: list[RawFenxing],
    *,
    min_bars_per_stroke: int,
) -> list[RawFenxing]:
    """Choose fenxing middles that become stroke endpoints (chained, no skip)."""
    if not raw:
        return []
    min_gap = min_bars_per_stroke - 1
    verts: list[RawFenxing] = [raw[0]]
    for fx in raw[1:]:
        last = verts[-1]
        if fx.kind == last.kind:
            assert last.pivot.kline and fx.pivot.kline
            if fx.kind == FenxingKind.TOP and fx.pivot.kline.high >= last.pivot.kline.high:
                verts[-1] = fx
            elif fx.kind == FenxingKind.BOTTOM and fx.pivot.kline.low <= last.pivot.kline.low:
                verts[-1] = fx
            continue
        if fx.index - last.index >= min_gap:
            verts.append(fx)
        # else: opposite too close — ignore
    return verts


def _moves_from_vertices(
    vertices: list[RawFenxing],
    pivots: list[Pivot],
) -> list[Move]:
    moves: list[Move] = []
    for a, b in zip(vertices, vertices[1:]):
        if a.kind == b.kind:
            continue
        direction = (
            Direction.UP if a.kind == FenxingKind.BOTTOM else Direction.DOWN
        )
        segment = pivots[a.index : b.index + 1]
        if len(segment) >= 2:
            moves.append(move_from_pivots(direction, list(segment)))
    return moves


def _link_strokes(
    raw: list[RawFenxing],
    pivots: list[Pivot],
    *,
    min_bars_per_stroke: int,
) -> list[Move]:
    """Deprecated path — kept for callers; delegates to vertex selection."""
    verts = select_stroke_vertices(raw, min_bars_per_stroke=min_bars_per_stroke)
    return _moves_from_vertices(verts, pivots)
