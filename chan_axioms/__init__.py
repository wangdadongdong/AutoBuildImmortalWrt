"""Strict two-layer self-similar Chan axioms (no 笔 / 线段).

Ontology: 中枢 (Pivot), 走势 (Move), 分型 (Fenxing).  See ``formal.py``.

Quick start::

    python3 -m chan_axioms run --csv /path/to/ohlc.csv --year 2025 --out out/report.json
"""

from .types import Direction, Fenxing, FenxingKind, Interval, KLine, Move, Pivot
from .intervals import include_merge, move_interval, overlap3
from .axioms import combine, extend, leave, pivot0, share
from .invariants import check_all, InvariantError
from .engine import analyze, AnalysisResult
from .data import load_csv, filter_year
from .report import build_report, format_text, write_report
from .structure import (
    bar_direction,
    has_opposite_middle_bar,
    induce_pivots,
    pivots_from_klines,
    strokes_from_bars,
)
from .formal import AXIOM_IDS, CANCELLED_SORTS, SORTS

__all__ = [
    "Direction",
    "Fenxing",
    "FenxingKind",
    "Interval",
    "KLine",
    "Move",
    "Pivot",
    "include_merge",
    "move_interval",
    "overlap3",
    "combine",
    "extend",
    "leave",
    "pivot0",
    "share",
    "check_all",
    "InvariantError",
    "analyze",
    "AnalysisResult",
    "load_csv",
    "filter_year",
    "build_report",
    "format_text",
    "write_report",
    "bar_direction",
    "has_opposite_middle_bar",
    "induce_pivots",
    "pivots_from_klines",
    "strokes_from_bars",
    "AXIOM_IDS",
    "CANCELLED_SORTS",
    "SORTS",
]
