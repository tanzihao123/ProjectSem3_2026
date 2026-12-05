"""One-off extraction: the Mendeley workbook (which is an .xlsx with 139 680 rows)
to a plain CSV so that the numpy pipeline can read it without an Excel library.

    <dsh-python> tools/extract_external.py

Output: data/external/irrigation_continuous_v6.csv   (all columns, all rows)
"""

from __future__ import annotations

import csv
import pathlib
import warnings

import openpyxl

warnings.filterwarnings("ignore")

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "external" / "irrigation_continuous_corrected_v6.xlsx"
DST = ROOT / "data" / "external" / "irrigation_continuous_v6.csv"


def main() -> None:
    wb = openpyxl.load_workbook(SRC, read_only=True, data_only=True)
    ws = wb["Data"]
    it = ws.iter_rows(values_only=True)
    header = next(it)
    n = 0
    with DST.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        for row in it:
            w.writerow(["" if v is None else v for v in row])
            n += 1
    wb.close()
    print(f"[extract] wrote {DST} rows={n} cols={len(header)}")


if __name__ == "__main__":
    main()
