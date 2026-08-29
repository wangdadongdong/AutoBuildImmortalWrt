"""
Self-similar structure builders — only 中枢 / 走势 / 分型 (no 笔).

Implements A4–A5 of formal.py on a carrier sequence.  At n=0 the carrier is
merged K-lines; at n≥1 each prior 中枢 is mapped to a pseudo-bar (ZG/ZD).
"""

from __future__ import annotations

from dataclasses import dataclass

from .axioms import move_from_pivots, pivot0
from .intervals import include_merge
from .types import Direction, FenxingKind, Interval, KLine, Move, Pivot


@dataclass(frozen=True, slots=True)
class CarrierBar:
    """Uniform carrier unit for A4–A5 at any level."""

    index: int
    high: float
    low: float
    direction: Direction
    source: KLine | Pivot
    time_label: str


@dataclass(frozen=True, slots=True)
class RawFenxing:
    index: int
    kind: FenxingKind
    bar: CarrierBar


def bar_direction(k: KLine) -> Direction:
    o = k.open if k.open is not None else k.close
    c = k.close if k.close is not None else (k.high + k.low) / 2
    return Direction.UP if c >= o else Direction.DOWN


def klines_to_carrier(merged: list[KLine]) -> list[CarrierBar]:
    out: list[CarrierBar] = []
    for i, k in enumerate(merged):
        out.append(
            CarrierBar(
                index=i,
                high=k.high,
                low=k.low,
                direction=bar_direction(k),
                source=k,
                time_label=k.label,
            )
        )
    return out


def pivots_to_carrier(pivots: list[Pivot]) -> list[CarrierBar]:
    """A6: 中枢_n as carrier for level n+1 (pseudo-bars)."""
    out: list[CarrierBar] = []
    prev_mid: float | None = None
    for i, p in enumerate(pivots):
        mid = (p.zd + p.zg) / 2
        if prev_mid is None:
            direction = Direction.UP
        else:
            direction = Direction.UP if mid >= prev_mid else Direction.DOWN
        prev_mid = mid
        label = "?"
        if p.kline is not None:
            label = p.kline.label
        out.append(
            CarrierBar(
                index=i,
                high=p.zg,
                low=p.zd,
                direction=direction,
                source=p,
                time_label=label,
            )
        )
    return out


def is_top_fenxing(a: CarrierBar, b: CarrierBar, c: CarrierBar) -> bool:
    return b.high >= a.high and b.high >= c.high and b.low >= a.low and b.low >= c.low


def is_bottom_fenxing(a: CarrierBar, b: CarrierBar, c: CarrierBar) -> bool:
    return b.high <= a.high and b.high <= c.high and b.low <= a.low and b.low <= c.low


def detect_fenxings(carrier: list[CarrierBar]) -> list[RawFenxing]:
    out: list[RawFenxing] = []
    for i in range(1, len(carrier) - 1):
        a, b, c = carrier[i - 1], carrier[i], carrier[i + 1]
        if is_top_fenxing(a, b, c):
            out.append(RawFenxing(i, FenxingKind.TOP, b))
        elif is_bottom_fenxing(a, b, c):
            out.append(RawFenxing(i, FenxingKind.BOTTOM, b))
    return out


def alternate_fenxings(raw: list[RawFenxing]) -> list[RawFenxing]:
    if not raw:
        return []
    chosen: list[RawFenxing] = [raw[0]]
    for fx in raw[1:]:
        prev = chosen[-1]
        if fx.kind != prev.kind:
            chosen.append(fx)
            continue
        if fx.kind == FenxingKind.TOP and fx.bar.high >= prev.bar.high:
            chosen[-1] = fx
        elif fx.kind == FenxingKind.BOTTOM and fx.bar.low <= prev.bar.low:
            chosen[-1] = fx
    return chosen


def has_reverse_between(carrier: list[CarrierBar], i: int, j: int) -> bool:
    """A4+A5: ∃ m between fenxing middles with Reverse(m)."""
    lo_m, hi_m = (i, j) if i < j else (j, i)
    lo, hi = lo_m + 2, hi_m - 2
    if lo > hi:
        lo, hi = lo_m + 1, hi_m - 1
    for m in range(lo, hi + 1):
        if m - 1 < 0 or m + 1 >= len(carrier):
            continue
        d = carrier[m].direction
        d_l = carrier[m - 1].direction
        d_r = carrier[m + 1].direction
        if d_l == d_r and d == d_l.opposite():
            return True
    return False


def select_a5_vertices(
    carrier: list[CarrierBar], raw: list[RawFenxing]
) -> list[RawFenxing]:
    if not raw:
        return []
    verts: list[RawFenxing] = [raw[0]]
    for fx in raw[1:]:
        last = verts[-1]
        if fx.kind == last.kind:
            if fx.kind == FenxingKind.TOP and fx.bar.high >= last.bar.high:
                verts[-1] = fx
            elif fx.kind == FenxingKind.BOTTOM and fx.bar.low <= last.bar.low:
                verts[-1] = fx
            continue
        if has_reverse_between(carrier, last.index, fx.index):
            verts.append(fx)
    return verts


def a5_interval(a: RawFenxing, b: RawFenxing) -> Interval:
    """I(Z^{n+1}) = [low of BOTTOM middle, high of TOP middle]."""
    if a.kind == FenxingKind.BOTTOM and b.kind == FenxingKind.TOP:
        return Interval(a.bar.low, b.bar.high)
    if a.kind == FenxingKind.TOP and b.kind == FenxingKind.BOTTOM:
        return Interval(b.bar.low, a.bar.high)
    return Interval(min(a.bar.low, b.bar.low), max(a.bar.high, b.bar.high))


def _constituent_moves(
    carrier: list[CarrierBar],
    pivots_n: list[Pivot],
    a: RawFenxing,
    b: RawFenxing,
) -> tuple[Move, Move, Move] | None:
    """Three level-n 走势 slices for Pivot typing (not a fourth sort)."""
    lo, hi = (a.index, b.index) if a.index < b.index else (b.index, a.index)
    mid_lo, mid_hi = lo + 2, hi - 2
    if mid_lo > mid_hi:
        mid_lo, mid_hi = lo + 1, hi - 1
    if mid_lo > mid_hi:
        return None
    left = pivots_n[max(0, lo - 1) : lo + 2]
    mid = pivots_n[mid_lo : mid_hi + 1]
    right = pivots_n[hi - 1 : min(len(pivots_n), hi + 2)]
    if not left or not mid or not right:
        return None
    level = pivots_n[0].level
    d = Direction.UP if a.kind == FenxingKind.BOTTOM else Direction.DOWN
    return (
        Move(level=level, direction=d, pivots=tuple(left)),
        Move(level=level, direction=d.opposite(), pivots=tuple(mid)),
        Move(level=level, direction=d, pivots=tuple(right)),
    )


def induce_pivots(
    pivots_n: list[Pivot],
    carrier: list[CarrierBar],
) -> tuple[list[RawFenxing], list[Pivot], list[Move]]:
    """
    A5: carrier of level-n 中枢 → level-(n+1) 中枢 sequence + connecting 走势.
    """
    if len(carrier) < 3 or len(pivots_n) != len(carrier):
        return [], [], []
    raw = alternate_fenxings(detect_fenxings(carrier))
    verts = select_a5_vertices(carrier, raw)
    next_pivots: list[Pivot] = []
    moves: list[Move] = []
    n = pivots_n[0].level
    for a, b in zip(verts, verts[1:]):
        if not has_reverse_between(carrier, a.index, b.index):
            continue
        parts = _constituent_moves(carrier, pivots_n, a, b)
        if parts is None:
            continue
        next_pivots.append(
            Pivot(
                level=n + 1,
                interval=a5_interval(a, b),
                constituents=parts,
                completed=True,
            )
        )
        d = Direction.UP if a.kind == FenxingKind.BOTTOM else Direction.DOWN
        segment = pivots_n[a.index : b.index + 1]
        if len(segment) >= 2:
            moves.append(Move(level=n, direction=d, pivots=tuple(segment)))
    return raw, next_pivots, moves


def pivots_from_klines(
    bars: list[KLine],
    *,
    apply_inclusion: bool = True,
) -> tuple[list[KLine], list[Pivot], list[RawFenxing], list[Pivot], list[Move]]:
    """
    A0+A1+A5 at the base: K → 中枢_0 → 中枢_1 (+ 走势_0).
    """
    if len(bars) < 3:
        return bars, [], [], [], []
    merged = include_merge(bars) if apply_inclusion else list(bars)
    pivots0 = [pivot0(k) for k in merged]
    carrier = klines_to_carrier(merged)
    fenxings, pivots1, moves0 = induce_pivots(pivots0, carrier)
    return merged, pivots0, fenxings, pivots1, moves0


# --- Backward-compatible aliases (no 笔 in new code paths) ---

def has_opposite_middle_bar(merged: list[KLine], i: int, j: int) -> bool:
    return has_reverse_between(klines_to_carrier(merged), i, j)


def bis_as_pivots(bars, *, apply_inclusion=True):
    """Deprecated alias: returns (merged, fenxings, pivots1, moves0)."""
    merged, _p0, fenxings, pivots1, moves0 = pivots_from_klines(
        bars, apply_inclusion=apply_inclusion
    )
    return merged, fenxings, pivots1, moves0


def strokes_from_bars(bars, *, apply_inclusion=True, min_bars_per_stroke=5):
    del min_bars_per_stroke
    merged, fenxings, _p1, moves0 = bis_as_pivots(
        bars, apply_inclusion=apply_inclusion
    )
    return merged, fenxings, moves0
