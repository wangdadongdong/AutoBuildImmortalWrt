"""Interval algebra and A0 inclusion merge."""

from __future__ import annotations

from .types import Direction, Interval, KLine, Move


def overlap3(a: Interval, b: Interval, c: Interval) -> Interval | None:
    """Non-empty triple intersection, or None."""
    ab = a.intersect(b)
    if ab is None:
        return None
    return ab.intersect(c)


def move_interval(move: Move) -> Interval:
    """
    I(M) for overlap tests: hull of the move's **endpoints** (分型 K / 端点中枢).

    Using the full path envelope makes almost every later stroke overlap an open
    pivot (假延伸). Endpoint hull matches the recursive “共享端点” model and
    yields usable 中枢 leave/extend behavior.
    """
    return move.start.interval.union_hull(move.end.interval)


def move_path_envelope(move: Move) -> Interval:
    """Full hull of every pivot on the path (diagnostic / optional)."""
    iv = move.pivots[0].interval
    for p in move.pivots[1:]:
        iv = iv.union_hull(p.interval)
    return iv


def _contains(a: KLine, b: KLine) -> bool:
    """a contains b iff a.high >= b.high and a.low <= b.low."""
    return a.high >= b.high and a.low <= b.low


def include_merge(bars: list[KLine], trend: Direction | None = None) -> list[KLine]:
    """
    A0 — inclusion processing.

    Walk bars in time order. When adjacent bars have an inclusion relation,
    merge into one bar:
      - upward context: keep higher high / higher low
      - downward context: keep lower high / lower low
      - if trend is None, infer from the non-included neighbor progression

    Returns a new list; does not mutate input.
    """
    if not bars:
        return []
    ordered = sorted(bars, key=lambda k: k.t)
    out: list[KLine] = [ordered[0]]
    inferred = trend

    for bar in ordered[1:]:
        prev = out[-1]
        if _contains(prev, bar) or _contains(bar, prev):
            if inferred is None and len(out) >= 2:
                # infer from last two merged highs
                if out[-1].high > out[-2].high:
                    inferred = Direction.UP
                elif out[-1].high < out[-2].high:
                    inferred = Direction.DOWN
            direction = inferred or Direction.UP
            if direction == Direction.UP:
                later = bar if bar.t >= prev.t else prev
                merged = KLine(
                    t=max(prev.t, bar.t),
                    high=max(prev.high, bar.high),
                    low=max(prev.low, bar.low),
                    close=later.close,
                    open=later.open,
                    volume=later.volume,
                    time_label=later.time_label,
                )
            else:
                later = bar if bar.t >= prev.t else prev
                merged = KLine(
                    t=max(prev.t, bar.t),
                    high=min(prev.high, bar.high),
                    low=min(prev.low, bar.low),
                    close=later.close,
                    open=later.open,
                    volume=later.volume,
                    time_label=later.time_label,
                )
            out[-1] = merged
        else:
            # update inferred trend from non-inclusion step
            if bar.high > prev.high and bar.low > prev.low:
                inferred = Direction.UP
            elif bar.high < prev.high and bar.low < prev.low:
                inferred = Direction.DOWN
            out.append(bar)
    return out
