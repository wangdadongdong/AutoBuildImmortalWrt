"""End-to-end engine / CSV / CLI tests."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from chan_axioms.data import load_csv
from chan_axioms.engine import analyze
from chan_axioms.report import build_report, format_text
from chan_axioms.structure import strokes_from_bars
from chan_axioms.synth import synthesize_year, write_csv
from chan_axioms.__main__ import main


class TestSynthYearPipeline(unittest.TestCase):
    def test_full_year_analyze(self):
        bars = synthesize_year(2025, seed=7)
        self.assertGreater(len(bars), 200)
        result = analyze(bars, max_level=3)
        self.assertIn(0, result.levels)
        self.assertGreater(len(result.levels[0].moves), 3)
        # Expect at least some level-1 pivots on a noisy year
        if 1 in result.levels:
            total = len(result.levels[1].pivots) + (
                1 if result.levels[1].open_pivot else 0
            )
            self.assertGreaterEqual(total, 1)

    def test_csv_roundtrip_and_cli(self):
        bars = synthesize_year(2025, seed=1)
        with tempfile.TemporaryDirectory() as td:
            csv_path = Path(td) / "y2025.csv"
            out_path = Path(td) / "report.json"
            write_csv(bars, csv_path)
            loaded = load_csv(csv_path)
            self.assertEqual(len(loaded), len(bars))
            rc = main(
                [
                    "run",
                    "--csv",
                    str(csv_path),
                    "--year",
                    "2025",
                    "--symbol",
                    "TEST",
                    "--out",
                    str(out_path),
                ]
            )
            self.assertEqual(rc, 0)
            report = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(report["symbol"], "TEST")
            self.assertEqual(report["year"], 2025)
            self.assertIn("summary", report)
            text = format_text(report)
            self.assertIn("bars_in=", text)

    def test_cn_headers(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "cn.csv"
            p.write_text(
                "日期,开盘,最高,最低,收盘,成交量\n"
                "2025-01-02,10,11,9.5,10.5,1000\n"
                "2025-01-03,10.5,12,10,11.5,1100\n",
                encoding="utf-8-sig",
            )
            bars = load_csv(p)
            self.assertEqual(len(bars), 2)
            self.assertEqual(bars[0].time_label, "2025-01-02")


class TestStrokes(unittest.TestCase):
    def test_strokes_produce_alternating_moves(self):
        bars = synthesize_year(2025, seed=99)
        merged, fxs, moves = strokes_from_bars(bars)
        self.assertGreater(len(fxs), 0)
        for a, b in zip(moves, moves[1:]):
            self.assertNotEqual(a.direction, b.direction)
            self.assertEqual(a.end.kline.t, b.start.kline.t)


if __name__ == "__main__":
    unittest.main()
