"""Convert NSE's EQUITY_L.csv master list into this project's stocks.csv format.

Usage:
    python scripts/build_stocks_csv.py "C:\\path\\to\\EQUITY_L.csv"

Filters to SERIES == EQ only (normal mainboard equity). BE/BZ series stocks are
trade-for-trade / under surveillance -- most brokers block intraday (MIS) orders
on them and force delivery instead, so they're excluded from an intraday universe.
"""

import csv
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_PATH = PROJECT_ROOT / "stocks.csv"


def convert(input_path: Path) -> int:
    with open(input_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = {name.strip(): name for name in reader.fieldnames}
        symbol_col = fieldnames["SYMBOL"]
        name_col = fieldnames["NAME OF COMPANY"]
        series_col = fieldnames["SERIES"]

        rows = []
        for row in reader:
            if row[series_col].strip() != "EQ":
                continue
            rows.append((row[symbol_col].strip(), row[name_col].strip()))

    with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["ticker", "company_name"])
        writer.writerows(rows)

    return len(rows)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python scripts/build_stocks_csv.py <path to EQUITY_L.csv>")
        sys.exit(1)

    count = convert(Path(sys.argv[1]))
    print(f"Wrote {count} EQ-series stocks to {OUTPUT_PATH}")
