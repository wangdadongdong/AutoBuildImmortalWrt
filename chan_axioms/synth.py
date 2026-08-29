"""Synthetic OHLC generator for pipeline testing without home-PC data."""

from __future__ import annotations

import csv
import math
import random
from datetime import date, timedelta
from pathlib import Path

from .types import KLine


def _trading_days(year: int) -> list[date]:
    """Weekdays only (approx. calendar without holiday table)."""
    d = date(year, 1, 1)
    end = date(year, 12, 31)
    out: list[date] = []
    while d <= end:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


def synthesize_year(
    year: int = 2025,
    *,
    seed: int = 42,
    start_price: float = 100.0,
) -> list[KLine]:
    """
    Multi-regime path: alternate range → trend → range so multiple 中枢 form
    and leave, instead of one year-long overlapping pivot.
    """
    rng = random.Random(seed)
    days = _trading_days(year)
    price = start_price
    bars: list[KLine] = []
    n = len(days)

    # Regime schedule: (start_frac, end_frac, kind, strength)
    # kind: "range" | "up" | "down"
    regimes = [
        (0.00, 0.15, "range", 0.0),
        (0.15, 0.28, "up", 0.0025),
        (0.28, 0.42, "range", 0.0),
        (0.42, 0.55, "down", 0.0022),
        (0.55, 0.68, "range", 0.0),
        (0.68, 0.82, "up", 0.0020),
        (0.82, 1.01, "range", 0.0),
    ]

    def regime_at(i: int) -> tuple[str, float]:
        f = i / max(n - 1, 1)
        for a, b, kind, strength in regimes:
            if a <= f < b:
                return kind, strength
        return "range", 0.0

    for i, d in enumerate(days):
        kind, strength = regime_at(i)
        local = 0.0012 * math.sin(i / 5.0) + 0.0008 * math.sin(i / 13.0)
        shock = rng.gauss(0, 0.007)
        if kind == "up":
            ret = strength + local * 0.3 + shock
        elif kind == "down":
            ret = -strength + local * 0.3 + shock
        else:
            ret = local + shock * 0.8
            # mean-revert gently toward recent center
            ret += (start_price * (1 + 0.15 * math.sin(i / 80.0)) - price) * 0.01

        if rng.random() < 0.04:
            ret += rng.choice([-1, 1]) * rng.uniform(0.01, 0.025)

        o = price
        c = max(1.0, price * (1 + ret))
        wick = abs(rng.gauss(0, 0.005)) + 0.0015
        hi = max(o, c) * (1 + wick)
        lo = min(o, c) * (1 - wick)
        # Reduce inclusion: ensure directional bars are not nested
        if c > o:
            hi = max(hi, c)
            lo = min(lo, o)
        else:
            hi = max(hi, o)
            lo = min(lo, c)

        t = d.year * 10000 + d.month * 100 + d.day
        bars.append(
            KLine(
                t=t,
                open=round(o, 4),
                high=round(hi, 4),
                low=round(lo, 4),
                close=round(c, 4),
                volume=float(rng.randint(100000, 5000000)),
                time_label=d.isoformat(),
            )
        )
        price = c
    return bars


def write_csv(bars: list[KLine], path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "open", "high", "low", "close", "volume"])
        for b in bars:
            w.writerow(
                [
                    b.time_label or str(b.t),
                    b.open,
                    b.high,
                    b.low,
                    b.close,
                    int(b.volume or 0),
                ]
            )
    return path
