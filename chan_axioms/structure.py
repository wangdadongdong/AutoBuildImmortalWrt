"""Fenxing detection and 笔(=中枢) construction — two-layer recursion."""

from __future__ import annotations

from dataclasses import dataclass

from .axioms import move_from_pivots, pivot0
from .intervals import include_merge
from .types import Direction, FenxingKind, Interval, KLine, Move, Pivot


@dataclass(frozen=True, slots=True)
class RawFenxing:
    """Detected fenxing on merged bars: middle index + kind."""

    index: int
    kind: FenxingKind
    pivot: Pivot


def bar_direction(k: KLine) -> Direction:
    """Bar direction from open→close (flat close counts as UP)."""
    o = k.open if k.open is not None else k.close
    c = k.close if k.close is not None else (k.high + k.low) / 2
    return Direction.UP if c >= o else Direction.DOWN


def is_top_fenxing(a: KLine, b: KLine, c: KLine) -> bool:
    """Middle bar has highest high and highest low."""
    return b.high >= a.high and b.high >= c.high and b.low >= a.low and b.low >= c.low


def is_bottom_fenxing(a: KLine, b: KLine, c: KLine) -> bool:
    """Middle bar has lowest high and lowest low."""
    return b.high <= a.high and b.high <= c.high and b.low <= a.low and b.low <= c.low


def detect_fenxings(merged: list[KLine]) -> list[RawFenxing]:
    out: list[RawFenxing] = []
    for i in range(1, len(merged) - 1):
        a, b, c = merged[i - 1], merged[i], merged[i + 1]
        if is_top_fenxing(a, b, c):
            out.append(RawFenxing(i, FenxingKind.TOP, pivot0(b)))
        elif is_bottom_fenxing(a, b, c):
            out.append(RawFenxing(i, FenxingKind.BOTTOM, pivot0(b)))
    return out


def alternate_fenxings(raw: list[RawFenxing]) -> list[RawFenxing]:
    """Alternating top/bottom; same-kind → keep the more extreme."""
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


def has_opposite_middle_bar(
    merged: list[KLine],
    i: int,
    j: int,
) -> bool:
    """
    A_bi: between fenxing middles i and j, ∃ a K whose direction is opposite
    to **both** its left and right neighbors (左右两侧同向、中间反向).

    Prefers bars strictly outside both fenxing wings [mid±1]; falls back to
    any index strictly between the two middles.
    """
    lo_m, hi_m = (i, j) if i < j else (j, i)
    # Independent zone: after left fenxing right-wing, before right fenxing left-wing
    lo = lo_m + 2
    hi = hi_m - 2
    if lo > hi:
        lo = lo_m + 1
        hi = hi_m - 1
    for k in range(lo, hi + 1):
        if k - 1 < 0 or k + 1 >= len(merged):
            continue
        d = bar_direction(merged[k])
        d_l = bar_direction(merged[k - 1])
        d_r = bar_direction(merged[k + 1])
        if d_l == d_r and d == d_l.opposite():
            return True
    return False


def select_bi_vertices(
    merged: list[KLine],
    raw: list[RawFenxing],
) -> list[RawFenxing]:
    """
    Stroke/笔 endpoints: alternating fenxings that satisfy A_bi
    (opposite-to-both-sides middle K exists between them).
    """
    if not raw:
        return []
    verts: list[RawFenxing] = [raw[0]]
    for fx in raw[1:]:
        last = verts[-1]
        if fx.kind == last.kind:
            assert last.pivot.kline and fx.pivot.kline
            if fx.kind == FenxingKind.TOP and fx.pivot.kline.high >= last.pivot.kline.high:
                verts[-1] = fx
            elif (
                fx.kind == FenxingKind.BOTTOM
                and fx.pivot.kline.low <= last.pivot.kline.low
            ):
                verts[-1] = fx
            continue
        if has_opposite_middle_bar(merged, last.index, fx.index):
            verts.append(fx)
        # else: not yet a valid 笔 — keep waiting / ignore this fenxing
    return verts


def bi_range(merged: list[KLine], a: RawFenxing, b: RawFenxing) -> Interval:
    """
    笔-as-中枢 interval = the bi's own price span (endpoint fenxing extremes).

    In the two-layer model, 笔≡中枢 means the bi *is* the next-level atom
    (like a higher K), not that its wings must already form an overlap 中枢.
    Higher-level 中枢 arise when several such atoms' 走势 overlap.
    """
    assert a.pivot.kline and b.pivot.kline
    ka, kb = a.pivot.kline, b.pivot.kline
    if a.kind == FenxingKind.BOTTOM and b.kind == FenxingKind.TOP:
        return Interval(ka.low, kb.high)
    if a.kind == FenxingKind.TOP and b.kind == FenxingKind.BOTTOM:
        return Interval(kb.low, ka.high)
    # same kind — should not be called
    return Interval(min(ka.low, kb.low), max(ka.high, kb.high))


def bi_to_pivot(
    merged: list[KLine],
    pivots0: list[Pivot],
    a: RawFenxing,
    b: RawFenxing,
) -> Pivot | None:
    """
    A_bi: valid 顶↔底 with opposite-to-both-sides middle K → 笔 ≡ Pivot(1).

    Constituents are three level-0 走势 slices (left fenxing / reverse middle /
    right fenxing) so Pivot stays typed without a third ontology.
    """
    if a.kind == b.kind:
        return None
    if not has_opposite_middle_bar(merged, a.index, b.index):
        return None

    omega = bi_range(merged, a, b)
    lo, hi = (a.index, b.index) if a.index < b.index else (b.index, a.index)
    mid_lo = lo + 2
    mid_hi = hi - 2
    if mid_lo > mid_hi:
        mid_lo, mid_hi = lo + 1, hi - 1
    if mid_lo > mid_hi:
        return None

    left_pivots = pivots0[max(0, lo - 1) : lo + 2]
    mid_pivots = pivots0[mid_lo : mid_hi + 1]
    right_pivots = pivots0[hi - 1 : min(len(pivots0), hi + 2)]
    if not left_pivots or not mid_pivots or not right_pivots:
        return None

    bi_dir = Direction.UP if a.kind == FenxingKind.BOTTOM else Direction.DOWN
    m1 = move_from_pivots(bi_dir, list(left_pivots))
    m2 = move_from_pivots(bi_dir.opposite(), list(mid_pivots))
    m3 = move_from_pivots(bi_dir, list(right_pivots))

    return Pivot(
        level=1,
        interval=omega,
        constituents=(m1, m2, m3),
        completed=True,
    )


def bis_as_pivots(
    bars: list[KLine],
    *,
    apply_inclusion: bool = True,
) -> tuple[list[KLine], list[RawFenxing], list[Pivot], list[Move]]:
    """
    Full level-0→1 step of the two-layer recursion.

    Returns: merged bars, fenxings, 笔-中枢 list (Pivot level 1),
    and the connecting level-0 走势 (Move) between bi endpoints.
    """
    if len(bars) < 3:
        return bars, [], [], []

    merged = include_merge(bars) if apply_inclusion else list(bars)
    pivots0 = [pivot0(k) for k in merged]
    raw = alternate_fenxings(detect_fenxings(merged))
    verts = select_bi_vertices(merged, raw)

    bis: list[Pivot] = []
    moves: list[Move] = []
    for a, b in zip(verts, verts[1:]):
        piv = bi_to_pivot(merged, pivots0, a, b)
        if piv is None:
            continue
        bis.append(piv)
        direction = (
            Direction.UP if a.kind == FenxingKind.BOTTOM else Direction.DOWN
        )
        segment = pivots0[a.index : b.index + 1]
        if len(segment) >= 2:
            moves.append(move_from_pivots(direction, list(segment)))
    return merged, raw, bis, moves


def strokes_from_bars(
    bars: list[KLine],
    *,
    apply_inclusion: bool = True,
    min_bars_per_stroke: int = 5,  # kept for API compat; A_bi supersedes raw count
) -> tuple[list[KLine], list[RawFenxing], list[Move]]:
    """
    Backward-compatible wrapper: returns level-0 走势 between valid 笔 endpoints.

    Note: 笔 itself is a 中枢 — use bis_as_pivots() when you need Pivot objects.
    min_bars_per_stroke is ignored; validity is A_bi (opposite middle K).
    """
    del min_bars_per_stroke  # A_bi replaces numeric three-layer counting
    merged, raw, _bis, moves = bis_as_pivots(bars, apply_inclusion=apply_inclusion)
    return merged, raw, moves
