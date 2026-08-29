# Two-layer model (corrected):
#   中枢 ↔ 分型/走势
#   笔 ≡ 中枢 (not 走势)
#   顶底分型之间须有「与左右两侧方向相反」的 K 才成笔
#
# Usage on your home PC
#
# 1) Export last year OHLC to CSV with headers (EN or CN):
#      date/日期, open/开盘, high/最高, low/最低, close/收盘, volume/成交量
#
# 2) Run:
#      python3 -m chan_axioms run --csv /path/to/your.csv --year 2025 --out out/report.json
#
# 3) Dry-run without your file:
#      python3 -m chan_axioms synth --year 2025 --out data/synth_2025.csv
#      python3 -m chan_axioms run --csv data/synth_2025.csv --year 2025
