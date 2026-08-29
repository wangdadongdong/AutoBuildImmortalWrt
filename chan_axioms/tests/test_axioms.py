"""Unit tests for the strict Chan-lun axiom system."""

from __future__ import annotations

import unittest

from chan_axioms import (
    Direction,
    FenxingKind,
    InvariantError,
    KLine,
    check_all,
    combine,
    extend,
    include_merge,
    leave,
    pivot0,
    share,
)
from chan_axioms.axioms import complete, move_from_pivots
from chan_axioms.invariants import check_pivot
from chan_axioms.types import Move, Pivot
from chan_axioms.intervals import Interval, move_interval


def k(t: int, high: float, low: float) -> KLine:
    return KLine(t=t, high=high, low=low)


def p0(t: int, high: float, low: float) -> Pivot:
    return pivot0(k(t, high, low))


class TestA1Pivot0(unittest.TestCase):
    def test_every_k_is_level0_pivot(self):
        piv = pivot0(k(1, 10, 8))
        self.assertEqual(piv.level, 0)
        self.assertEqual(piv.zd, 8)
        self.assertEqual(piv.zg, 10)
        check_all(piv).raise_if_failed()


class TestA0Inclusion(unittest.TestCase):
    def test_merge_contained_bar(self):
        bars = [k(1, 10, 5), k(2, 9, 6), k(3, 12, 8)]  # 2 inside 1
        merged = include_merge(bars, trend=Direction.UP)
        self.assertEqual(len(merged), 2)
        self.assertEqual(merged[0].high, 10)
        self.assertEqual(merged[0].low, 6)  # UP merge: max lows


class TestA3FenxingShare(unittest.TestCase):
    def test_top_fenxing_two_moves_share_k(self):
        a, b, c = p0(1, 5, 3), p0(2, 8, 6), p0(3, 7, 4)
        up = move_from_pivots(Direction.UP, [a, b])
        down = move_from_pivots(Direction.DOWN, [b, c])
        fx = share(up, down)
        self.assertEqual(fx.kind, FenxingKind.TOP)
        self.assertEqual(fx.shared.kline.t, 2)
        check_all(fx).raise_if_failed()

    def test_same_direction_rejected(self):
        a, b, c = p0(1, 5, 3), p0(2, 8, 6), p0(3, 9, 7)
        m1 = move_from_pivots(Direction.UP, [a, b])
        m2 = move_from_pivots(Direction.UP, [b, c])
        with self.assertRaises(ValueError):
            share(m1, m2)


class TestA4CombinePivot(unittest.TestCase):
    def _three_overlapping_moves(self):
        """
        Unique level-0 pivots p0..p4 (span 5 with shared junctions):
          M1 UP:   p0, p1
          M2 DOWN: p1, p2, p3
          M3 UP:   p3, p4
        Prices chosen so path envelopes overlap on [6, 7].
        """
        pivots = [
            p0(0, 7, 5),   # p0
            p0(1, 9, 6),   # p1 peak area
            p0(2, 8, 4),   # p2
            p0(3, 7, 3),   # p3
            p0(4, 8, 6),   # p4
        ]
        m1 = move_from_pivots(Direction.UP, [pivots[0], pivots[1]])
        m2 = move_from_pivots(Direction.DOWN, [pivots[1], pivots[2], pivots[3]])
        m3 = move_from_pivots(Direction.UP, [pivots[3], pivots[4]])
        return m1, m2, m3

    def test_combine_forms_level1_pivot(self):
        m1, m2, m3 = self._three_overlapping_moves()
        piv = combine(m1, m2, m3)
        self.assertEqual(piv.level, 1)
        self.assertGreaterEqual(piv.zg, piv.zd)
        self.assertTrue(piv.interval.overlaps(Interval(6, 7)))
        check_all(piv).raise_if_failed()

    def test_min_five_k_invariant(self):
        m1, m2, m3 = self._three_overlapping_moves()
        piv = combine(m1, m2, m3)
        r = check_pivot(piv)
        self.assertTrue(r.ok, r.violations)

    def test_non_alternating_rejected(self):
        m1, m2, m3 = self._three_overlapping_moves()
        m2b = Move(level=0, direction=Direction.UP, pivots=m2.pivots)
        with self.assertRaises(ValueError):
            combine(m1, m2b, m3)

    def test_no_overlap_rejected(self):
        # Alternating moves with empty triple ∩ (third band disjoint)
        m1 = move_from_pivots(Direction.UP, [p0(0, 3, 1), p0(1, 4, 2)])  # [1,4]
        m2 = move_from_pivots(Direction.DOWN, [p0(1, 4, 2), p0(2, 0.5, 0)])  # [0,4]
        m3 = move_from_pivots(Direction.UP, [p0(10, 30, 25), p0(11, 35, 28)])  # [25,35]
        with self.assertRaises(ValueError):
            combine(m1, m2, m3)


class TestNoMixNoSkip(unittest.TestCase):
    def test_combine_rejects_level_mix(self):
        m1, m2, m3 = TestA4CombinePivot()._three_overlapping_moves()
        # artificially wrong level on m3
        bad = Move(level=1, direction=m3.direction, pivots=(combine(m1, m2, m3),))
        # bad move has one pivot at level 1 — combine with level-0 should fail
        with self.assertRaises(ValueError) as ctx:
            combine(m1, m2, bad)
        self.assertIn("串", str(ctx.exception))

    def test_extend_rejects_wrong_constituent_level(self):
        m1, m2, m3 = TestA4CombinePivot()._three_overlapping_moves()
        piv = combine(m1, m2, m3)
        # try to extend with a level-1 move (跳/串)
        fake = Move(level=1, direction=Direction.DOWN, pivots=(piv,))
        with self.assertRaises(ValueError):
            extend(piv, fake)

    def test_move_rejects_mixed_pivot_levels(self):
        low = p0(0, 5, 3)
        m1, m2, m3 = TestA4CombinePivot()._three_overlapping_moves()
        high = combine(m1, m2, m3)
        with self.assertRaises(ValueError) as ctx:
            Move(level=0, direction=Direction.UP, pivots=(low, high))
        self.assertIn("串", str(ctx.exception))


class TestA7A8ExtendLeave(unittest.TestCase):
    def test_extend_and_leave(self):
        m1, m2, m3 = TestA4CombinePivot()._three_overlapping_moves()
        piv = combine(m1, m2, m3)
        # overlapping continuation
        end = m3.end
        nxt = p0(5, end.zg - 0.5, end.zd - 1.0)
        # build a down move that still overlaps pivot
        m4 = move_from_pivots(Direction.DOWN, [end, nxt])
        if piv.interval.overlaps(move_interval(m4)):
            piv2 = extend(piv, m4)
            self.assertEqual(len(piv2.constituents), 4)
            self.assertEqual(piv2.interval, piv.interval)  # ZG/ZD frozen
        # leaving move far above
        far = move_from_pivots(
            Direction.UP,
            [nxt, p0(6, piv.zg + 10, piv.zg + 8)],
        )
        # may or may not leave depending on hull; force non-overlap:
        leave_move = move_from_pivots(
            Direction.UP,
            [p0(10, 100, 90), p0(11, 110, 95)],
        )
        self.assertTrue(leave(piv, leave_move))
        done = complete(piv)
        self.assertTrue(done.completed)


class TestI6TooShortFails(unittest.TestCase):
    def test_span_less_than_five_fails_invariant(self):
        # 4 unique Ks only: M1[p0,p1] M2[p1,p2] M3[p2,p3] → span 4
        p = [p0(i, 8 - i * 0.1, 5 + i * 0.1) for i in range(4)]
        # make them all overlap heavily
        p = [
            p0(0, 7, 5),
            p0(1, 8, 6),
            p0(2, 7, 4),
            p0(3, 8, 5),
        ]
        m1 = move_from_pivots(Direction.UP, [p[0], p[1]])
        m2 = move_from_pivots(Direction.DOWN, [p[1], p[2]])
        m3 = move_from_pivots(Direction.UP, [p[2], p[3]])
        piv = combine(m1, m2, m3)  # structurally creatable
        r = check_pivot(piv)
        self.assertFalse(r.ok)
        self.assertTrue(any(v.startswith("I6") for v in r.violations))


if __name__ == "__main__":
    unittest.main()
