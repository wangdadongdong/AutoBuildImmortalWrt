"""Engine: apply A5 self-similarly up the level chain (no 笔 / 线段)."""

from __future__ import annotations

from dataclasses import dataclass, field

from .structure import induce_pivots, pivots_from_klines, pivots_to_carrier
from .types import KLine, Move, Pivot


@dataclass
class LevelResult:
    level: int
    moves: list[Move] = field(default_factory=list)
    pivots: list[Pivot] = field(default_factory=list)
    open_pivot: Pivot | None = None


@dataclass
class AnalysisResult:
    bars_in: int
    bars_merged: int
    levels: dict[int, LevelResult]
    fenxing_count: int

    def summary(self) -> dict:
        rows = []
        for lv in sorted(self.levels):
            r = self.levels[lv]
            rows.append(
                {
                    "level": lv,
                    "moves": len(r.moves),
                    "pivots": len(r.pivots),
                    "open": 1 if r.open_pivot else 0,
                }
            )
        return {
            "bars_in": self.bars_in,
            "bars_merged": self.bars_merged,
            "fenxings_L0": self.fenxing_count,
            "levels": rows,
            "model": "two-layer self-similar (Pivot↔Move/Fenxing); no Bi/Xianduan",
            "axioms": "A0–A9 in chan_axioms.formal",
        }


def analyze(
    bars: list[KLine],
    *,
    max_level: int = 3,
    apply_inclusion: bool = True,
) -> AnalysisResult:
    """
    Strict climb: 中枢_n --A5--> 中枢_{n+1}, repeating (A6).
    """
    merged, pivots0, fenxings, pivots1, moves0 = pivots_from_klines(
        bars, apply_inclusion=apply_inclusion
    )
    levels: dict[int, LevelResult] = {
        0: LevelResult(level=0, moves=moves0, pivots=pivots0),
        1: LevelResult(level=1, moves=[], pivots=pivots1),
    }

    current = pivots1
    for L in range(1, max_level):
        if len(current) < 3:
            break
        carrier = pivots_to_carrier(current)
        _fx, nxt, moves = induce_pivots(current, carrier)
        levels[L].moves = moves
        if L + 1 > max_level:
            break
        levels[L + 1] = LevelResult(level=L + 1, moves=[], pivots=nxt)
        current = nxt
        if not nxt:
            break

    return AnalysisResult(
        bars_in=len(bars),
        bars_merged=len(merged),
        levels=levels,
        fenxing_count=len(fenxings),
    )


def pivot_events(result: AnalysisResult) -> list[dict]:
    events: list[dict] = []
    for lv, lr in sorted(result.levels.items()):
        if lv == 0:
            continue
        for idx, p in enumerate(lr.pivots):
            t0 = _pivot_time_range(p)
            events.append(
                {
                    "level": lv,
                    "index": idx,
                    "zd": p.zd,
                    "zg": p.zg,
                    "completed": p.completed,
                    "constituents": len(p.constituents),
                    "start_label": t0[0],
                    "end_label": t0[1],
                    "interval_width": p.zg - p.zd,
                }
            )
    return events


def _pivot_time_range(p: Pivot) -> tuple[str, str]:
    labels: list[str] = []
    for m in p.constituents:
        for pv in m.pivots:
            if pv.kline is not None:
                labels.append(pv.kline.label)
            else:
                for m2 in pv.constituents:
                    for pv2 in m2.pivots:
                        if pv2.kline is not None:
                            labels.append(pv2.kline.label)
    if not labels:
        return ("?", "?")
    return labels[0], labels[-1]
