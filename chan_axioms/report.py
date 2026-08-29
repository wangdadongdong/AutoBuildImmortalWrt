"""Human/JSON report for a year analysis run."""

from __future__ import annotations

import json
from pathlib import Path

from .engine import analyze, pivot_events
from .types import KLine


def build_report(
    bars: list[KLine],
    *,
    symbol: str = "UNKNOWN",
    year: int | None = None,
    max_level: int = 3,
) -> dict:
    result = analyze(bars, max_level=max_level)
    events = pivot_events(result)
    first = bars[0].label if bars else None
    last = bars[-1].label if bars else None
    l0 = result.levels.get(0)
    return {
        "symbol": symbol,
        "year": year,
        "range": {"from": first, "to": last},
        "summary": result.summary(),
        "pivots": events,
        "level0_moves": len(l0.moves) if l0 else 0,
        "notes": [
            "Levels advance strictly +1 (no 跳).",
            "Pivot constituents are always previous-level moves (no 串).",
            "Point --csv at your home-PC OHLC file to replace synth data.",
        ],
    }


def write_report(report: dict, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def format_text(report: dict) -> str:
    s = report["summary"]
    lines = [
        f"symbol={report.get('symbol')} year={report.get('year')}",
        f"range={report['range']['from']} → {report['range']['to']}",
        f"bars_in={s['bars_in']} merged={s['bars_merged']} fenxings={s['fenxings']}",
        "levels:",
    ]
    for row in s["levels"]:
        lines.append(
            f"  L{row['level']}: moves={row['moves']} "
            f"pivots_done={row['pivots_completed']} open={row['pivots_open']}"
        )
    lines.append(f"pivot_events={len(report.get('pivots', []))}")
    return "\n".join(lines)
