#!/usr/bin/env bash
# Run last-year analysis on a CSV sitting on your home PC.
# Usage: ./run_year.sh /path/to/ohlc.csv [YEAR] [OUT_JSON]
set -euo pipefail
CSV="${1:?CSV path required}"
YEAR="${2:-2025}"
OUT="${3:-out/report_${YEAR}.json}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/.."
python3 -m chan_axioms run --csv "$CSV" --year "$YEAR" --out "$OUT"
