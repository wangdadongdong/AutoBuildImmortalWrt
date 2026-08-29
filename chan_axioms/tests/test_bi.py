"""Tests for A5 inductive 中枢 (no 笔 sort)."""

from __future__ import annotations

import unittest

from chan_axioms.formal import AXIOM_IDS, CANCELLED_SORTS, SORTS
from chan_axioms.structure import (
    bar_direction,
    has_opposite_middle_bar,
    pivots_from_klines,
)
from chan_axioms.synth import synthesize_year
from chan_axioms.types import Direction, KLine
from chan_axioms.engine import analyze


def k(t, o, h, l, c):
    return KLine(t=t, open=o, high=h, low=l, close=c, time_label=str(t))


class TestFormalOntology(unittest.TestCase):
    def test_sorts_exclude_bi(self):
        self.assertEqual(SORTS, ("Pivot", "Move", "Fenxing"))
        self.assertIn("Bi", CANCELLED_SORTS)
        self.assertIn("A5_inductive_pivot", AXIOM_IDS)
        self.assertIn("A9_no_bi_no_xianduan", AXIOM_IDS)


class TestOppositeMiddle(unittest.TestCase):
    def test_bar_direction(self):
        self.assertEqual(bar_direction(k(1, 10, 11, 9, 10.5)), Direction.UP)
        self.assertEqual(bar_direction(k(2, 10, 11, 9, 9.5)), Direction.DOWN)

    def test_requires_reverse_between(self):
        bars = [
            k(0, 5, 6, 4, 5.5),
            k(1, 5.5, 7, 5, 6.5),
            k(2, 6.5, 8, 6, 7),
            k(3, 7, 7.2, 5.5, 5.8),
            k(4, 5.8, 6.5, 5.5, 6.3),
            k(5, 6.3, 6.4, 4.5, 4.8),
            k(6, 4.8, 5, 4, 4.2),
            k(7, 4.2, 5.5, 4.1, 5.2),
            k(8, 5.2, 6, 5, 5.8),
        ]
        self.assertTrue(has_opposite_middle_bar(bars, 2, 6))

    def test_rejects_without_reverse(self):
        bars = [
            k(0, 8, 9, 7.5, 8.5),
            k(1, 8.5, 9.5, 8, 9),
            k(2, 9, 10, 8.8, 9.5),
            k(3, 9.5, 9.6, 8, 8.2),
            k(4, 8.2, 8.3, 7, 7.2),
            k(5, 7.2, 7.3, 6, 6.2),
            k(6, 6.2, 6.3, 5, 5.2),
            k(7, 5.2, 6, 5, 5.8),
            k(8, 5.8, 6.5, 5.5, 6.2),
        ]
        self.assertFalse(has_opposite_middle_bar(bars, 2, 6))


class TestInducePivot(unittest.TestCase):
    def test_a5_emits_level1_pivot(self):
        bars = synthesize_year(2025, seed=7)
        merged, p0, fxs, p1, moves = pivots_from_klines(bars)
        self.assertEqual(len(p0), len(merged))
        self.assertGreater(len(fxs), 0)
        for p in p1:
            self.assertEqual(p.level, 1)
            self.assertGreaterEqual(p.zg, p.zd)
            self.assertEqual(len(p.constituents), 3)
        for a, b in zip(moves, moves[1:]):
            self.assertNotEqual(a.direction, b.direction)
            self.assertEqual(a.end.kline.t, b.start.kline.t)

    def test_analyze_self_similar_model(self):
        bars = synthesize_year(2025, seed=7)
        result = analyze(bars, max_level=3)
        s = result.summary()
        self.assertIn("no Bi", s["model"])
        self.assertEqual(len(result.levels[1].pivots), s["levels"][1]["pivots"])


if __name__ == "__main__":
    unittest.main()
