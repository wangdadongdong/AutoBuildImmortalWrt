"""Tests for A_bi: opposite middle K and 笔≡中枢."""

from __future__ import annotations

import unittest

from chan_axioms.structure import (
    bar_direction,
    bis_as_pivots,
    has_opposite_middle_bar,
)
from chan_axioms.synth import synthesize_year
from chan_axioms.types import Direction, KLine
from chan_axioms.engine import analyze


def k(t, o, h, l, c):
    return KLine(t=t, open=o, high=h, low=l, close=c, time_label=str(t))


class TestOppositeMiddle(unittest.TestCase):
    def test_bar_direction(self):
        self.assertEqual(bar_direction(k(1, 10, 11, 9, 10.5)), Direction.UP)
        self.assertEqual(bar_direction(k(2, 10, 11, 9, 9.5)), Direction.DOWN)

    def test_requires_opposite_to_both_sides(self):
        # indices: 0..8 ; fenxing middles at 2 (top) and 6 (bottom)
        # around mid 4: bars 3,4,5 = down, UP, down  → 4 opposite both sides
        bars = [
            k(0, 5, 6, 4, 5.5),  # up
            k(1, 5.5, 7, 5, 6.5),  # up into top
            k(2, 6.5, 8, 6, 7),  # top middle
            k(3, 7, 7.2, 5.5, 5.8),  # down (right wing of top)
            k(4, 5.8, 6.5, 5.5, 6.3),  # UP — opposite to both sides
            k(5, 6.3, 6.4, 4.5, 4.8),  # down
            k(6, 4.8, 5, 4, 4.2),  # bottom middle
            k(7, 4.2, 5.5, 4.1, 5.2),  # up
            k(8, 5.2, 6, 5, 5.8),
        ]
        self.assertTrue(has_opposite_middle_bar(bars, 2, 6))

    def test_rejects_without_opposite_middle(self):
        # monotonic down between middles — no reverse-to-both-sides bar
        bars = [
            k(0, 8, 9, 7.5, 8.5),
            k(1, 8.5, 9.5, 8, 9),
            k(2, 9, 10, 8.8, 9.5),  # top mid
            k(3, 9.5, 9.6, 8, 8.2),  # down
            k(4, 8.2, 8.3, 7, 7.2),  # down
            k(5, 7.2, 7.3, 6, 6.2),  # down
            k(6, 6.2, 6.3, 5, 5.2),  # bottom mid
            k(7, 5.2, 6, 5, 5.8),
            k(8, 5.8, 6.5, 5.5, 6.2),
        ]
        self.assertFalse(has_opposite_middle_bar(bars, 2, 6))


class TestBiIsPivot(unittest.TestCase):
    def test_bi_emits_level1_pivot(self):
        bars = synthesize_year(2025, seed=7)
        merged, fxs, bis, moves = bis_as_pivots(bars)
        self.assertGreater(len(fxs), 0)
        # every 笔 is a level-1 中枢
        for p in bis:
            self.assertEqual(p.level, 1)
            self.assertGreaterEqual(p.zg, p.zd)
            self.assertEqual(len(p.constituents), 3)
        # 走势 alternate and share endpoints when present
        for a, b in zip(moves, moves[1:]):
            self.assertNotEqual(a.direction, b.direction)
            self.assertEqual(a.end.kline.t, b.start.kline.t)

    def test_analyze_reports_bi_as_pivot(self):
        bars = synthesize_year(2025, seed=7)
        result = analyze(bars, max_level=3)
        self.assertEqual(result.bi_count, len(result.levels[1].pivots))
        s = result.summary()
        self.assertIn("two-layer", s["model"])
        self.assertEqual(s["bi_as_pivot"], result.bi_count)


if __name__ == "__main__":
    unittest.main()
