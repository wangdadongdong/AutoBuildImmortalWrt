"""
Two-layer recursive Chan axiom model (corrected).

Only two recursive sorts — not 分型→笔→线段 three-layer counting:

  1. 中枢 Pivot
       base:    every K-line is Pivot(0)          (A1)
       induct:  a valid 笔 is Pivot(n+1)          (A_bi)
                笔 ≡ 中枢, 笔 ≠ 走势

  2. 走势 Move + 分型 Fenxing
       分型 = two opposite 走势 sharing one 中枢  (A3)
       顶分型: 先上后下；底分型: 先下后上

笔的充要条件 (A_bi)
-------------------
顶分型与底分型之间，至少存在一根 K，其方向与左右两侧都相反
（左侧同向、右侧同向、中间反向），方可成笔；该笔即上一级中枢。

禁止：级别串 (constituents 必须同级)、级别跳 (level 只 +1)。
"""

from __future__ import annotations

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
    strokes_from_bars,
    bis_as_pivots,
)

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
    "strokes_from_bars",
    "bis_as_pivots",
]
