"""CSV / dict loaders for OHLC series (home-PC friendly)."""

from __future__ import annotations

import csv
import re
from datetime import date, datetime
from pathlib import Path

from .types import KLine

# Common header aliases (CN + EN)
_DATE_KEYS = ("date", "datetime", "time", "timestamp", "日期", "时间", "交易日期")
_OPEN_KEYS = ("open", "o", "开盘", "开盘价")
_HIGH_KEYS = ("high", "h", "最高", "最高价")
_LOW_KEYS = ("low", "l", "最低", "最低价")
_CLOSE_KEYS = ("close", "c", "收盘", "收盘价", "price")
_VOL_KEYS = ("volume", "vol", "v", "成交量", "额")


def _norm(s: str) -> str:
    return re.sub(r"\s+", "", s.strip().lower())


def _pick(row: dict[str, str], keys: tuple[str, ...]) -> str | None:
    norm_map = {_norm(k): v for k, v in row.items() if k is not None}
    for key in keys:
        nk = _norm(key)
        if nk in norm_map and norm_map[nk] not in ("", None):
            return norm_map[nk]
    return None


def _parse_date(s: str) -> date:
    s = s.strip()
    for fmt in (
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%Y%m%d",
        "%Y-%m-%d %H:%M:%S",
        "%Y/%m/%d %H:%M:%S",
    ):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    # excel serial? skip
    raise ValueError(f"unrecognized date: {s!r}")


def load_csv(
    path: str | Path,
    *,
    date_from: date | None = None,
    date_to: date | None = None,
) -> list[KLine]:
    """
    Load OHLC CSV. Headers may be English or Chinese.

    Required: date + high + low (close/open/volume optional).
    Rows outside [date_from, date_to] are dropped when bounds are set.
    """
    path = Path(path)
    bars: list[KLine] = []
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError(f"empty CSV: {path}")
        for i, row in enumerate(reader):
            ds = _pick(row, _DATE_KEYS)
            hs = _pick(row, _HIGH_KEYS)
            ls = _pick(row, _LOW_KEYS)
            if not ds or not hs or not ls:
                raise ValueError(f"row {i}: missing date/high/low keys; got {list(row)}")
            d = _parse_date(ds)
            if date_from and d < date_from:
                continue
            if date_to and d > date_to:
                continue
            high = float(hs)
            low = float(ls)
            cs = _pick(row, _CLOSE_KEYS)
            os_ = _pick(row, _OPEN_KEYS)
            vs = _pick(row, _VOL_KEYS)
            # t = YYYYMMDD int for stable ordering
            t = d.year * 10000 + d.month * 100 + d.day
            bars.append(
                KLine(
                    t=t,
                    high=high,
                    low=low,
                    close=float(cs) if cs else None,
                    open=float(os_) if os_ else None,
                    volume=float(vs) if vs else None,
                    time_label=d.isoformat(),
                )
            )
    bars.sort(key=lambda k: k.t)
    return bars


def filter_year(bars: list[KLine], year: int) -> list[KLine]:
    lo = year * 10000 + 101
    hi = year * 10000 + 1231
    return [b for b in bars if lo <= b.t <= hi]
