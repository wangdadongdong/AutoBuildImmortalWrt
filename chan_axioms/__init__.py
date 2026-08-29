"""Strict recursive Chan-lun axiom system (no level mix, no level skip).

Quick start (on your home PC with last year's data)::

    python3 -m chan_axioms run --csv /path/to/ohlc.csv --year 2025 --out out/report.json

Dry-run with synthetic 2025 bars::

    python3 -m chan_axioms synth --year 2025 --out data/synth_2025.csv
    python3 -m chan_axioms run --csv data/synth_2025.csv --year 2025
"""

from .types import Direction, Fenxing, FenxingKind, Interval, KLine, Move, Pivot
from .intervals import include_merge, move_interval, overlap3
from .axioms import combine, extend, leave, pivot0, share
from .invariants import check_all, InvariantError
from .engine import analyze, AnalysisResult
from .data import load_csv, filter_year
from .report import build_report, format_text, write_report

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
]
