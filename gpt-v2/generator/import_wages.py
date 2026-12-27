"""Optional maintainer utility. Supply the extracted May 2025 national and state XLSX files."""

import csv, sys
from pathlib import Path
import openpyxl

base = Path(__file__).resolve().parent
codes = {"11-1021", "43-3031", "43-4171", "43-5071", "43-6014"}
for row in csv.DictReader((base / "trades.psv").open(), delimiter="|"):
    codes.update(row["roles"].split())
states = {r["state"] for r in csv.DictReader((base / "locations.csv").open())} | {"US"}
with (base / "wages.csv").open("w", newline="", encoding="utf8") as out:
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["state", "soc", "title", "p25", "median", "p75"])
    for path in sys.argv[1:]:
        sheet = openpyxl.load_workbook(path, read_only=True, data_only=True).active
        data = sheet.values
        keys = next(data)
        for row in data:
            r = dict(zip(keys, row))
            if r["OCC_CODE"] not in codes or r["PRIM_STATE"] not in states:
                continue
            pay = [r[k] for k in ["A_PCT25", "A_MEDIAN", "A_PCT75"]]
            if not isinstance(pay[1], int):
                continue
            w.writerow(
                [
                    r["PRIM_STATE"],
                    r["OCC_CODE"],
                    r["OCC_TITLE"],
                    *[p if isinstance(p, int) else "" for p in pay],
                ]
            )
