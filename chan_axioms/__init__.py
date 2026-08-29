"""Strict recursive Chan-lun axiom system (no level mix, no level skip).

Axioms (summary)
----------------
A0  Inclusion: merge overlapping same-direction bars before structure.
A1  Every K-line is a level-0 pivot.
A2  A level-n move is a directed path of level-n pivots.
A3  Fenxing = two adjacent opposite moves sharing one endpoint pivot.
A4  Three consecutive opposite-direction level-n moves with non-empty
    interval overlap form a level-(n+1) pivot.
A5  No mix: constituents of a level-(n+1) pivot are all level-n moves.
A6  No skip: levels advance only by +1.
A7  Extend: later level-n moves still overlapping stay in the same pivot.
A8  Leave: a non-overlapping level-n move completes the pivot.
"""

from .types import Direction, Fenxing, FenxingKind, Interval, KLine, Move, Pivot
from .intervals import include_merge, move_interval, overlap3
from .axioms import (
    combine,
    extend,
    leave,
    pivot0,
    share,
)
from .invariants import check_all, InvariantError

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
]
