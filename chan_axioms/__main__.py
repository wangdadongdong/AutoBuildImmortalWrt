"""CLI: analyze home-PC CSV or synthetic year data."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from .data import filter_year, load_csv
from .report import build_report, format_text, write_report
from .synth import synthesize_year, write_csv


def _cmd_synth(args: argparse.Namespace) -> int:
    bars = synthesize_year(args.year, seed=args.seed, start_price=args.start_price)
    out = write_csv(bars, args.out)
    print(f"wrote {len(bars)} bars → {out}")
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    if args.csv:
        bars = load_csv(
            args.csv,
            date_from=date.fromisoformat(args.date_from) if args.date_from else None,
            date_to=date.fromisoformat(args.date_to) if args.date_to else None,
        )
        symbol = args.symbol or Path(args.csv).stem
    else:
        bars = synthesize_year(args.year, seed=args.seed)
        symbol = args.symbol or f"SYNTH{args.year}"
        if args.save_synth:
            write_csv(bars, args.save_synth)
            print(f"saved synth CSV → {args.save_synth}")

    if args.year and args.csv:
        bars = filter_year(bars, args.year)

    if not bars:
        print("no bars loaded — check path / date filters", file=sys.stderr)
        return 2

    report = build_report(
        bars, symbol=symbol, year=args.year, max_level=args.max_level
    )
    print(format_text(report))
    if args.out:
        write_report(report, args.out)
        print(f"report → {args.out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="chan_axioms",
        description="Strict Chan-lun axiom engine — run on local OHLC CSV",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    ps = sub.add_parser("synth", help="Generate a synthetic year CSV for dry-run")
    ps.add_argument("--year", type=int, default=2025)
    ps.add_argument("--out", type=str, default="data/synth_2025.csv")
    ps.add_argument("--seed", type=int, default=42)
    ps.add_argument("--start-price", type=float, default=100.0)
    ps.set_defaults(func=_cmd_synth)

    pr = sub.add_parser("run", help="Analyze CSV (or synth if --csv omitted)")
    pr.add_argument(
        "--csv",
        type=str,
        default=None,
        help="Path to OHLC CSV on your machine, e.g. D:/market/000001.csv",
    )
    pr.add_argument("--symbol", type=str, default=None)
    pr.add_argument("--year", type=int, default=2025, help="Calendar year filter")
    pr.add_argument("--date-from", type=str, default=None, help="YYYY-MM-DD")
    pr.add_argument("--date-to", type=str, default=None, help="YYYY-MM-DD")
    pr.add_argument("--max-level", type=int, default=3)
    pr.add_argument("--out", type=str, default="out/report.json")
    pr.add_argument("--seed", type=int, default=42, help="Synth seed if no --csv")
    pr.add_argument(
        "--save-synth",
        type=str,
        default=None,
        help="When running without --csv, also write the synth series here",
    )
    pr.set_defaults(func=_cmd_run)

    args = p.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
