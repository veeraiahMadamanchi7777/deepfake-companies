"""Independent reconciliation of the published files against both layers of source data."""

from pathlib import Path
from collections import Counter
import sys
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import re
from python_calamine import CalamineWorkbook
import pymupdf
from source import load, EXTRA, MARK, read


def cells(p):
    with ZipFile(p) as archive:
        assert archive.testzip() is None, p
        xml = ET.fromstring(archive.read("xl/worksheets/sheet1.xml"))
        assert MARK in xml.find(".//{*}oddFooter").text, p
        assert xml.findall(".//{*}f"), p
    with CalamineWorkbook.from_path(str(p)) as book:
        data = book.get_sheet_by_index(0).to_python()
        assert MARK in data[2], p
        return data[5:]


def audit(root, first=1, last=2000):
    ds = load()
    stats = Counter()
    sold = {}
    owed = {}
    largest = 0
    order = range(first, last + 1)
    if first == 1 and last == 2000:
        order = [n + off for n in range(1, 1001) for off in [0, 1000]]
    for index, n in enumerate(order, 1):
        k = f"co-{n:07}"
        folder = root / k
        d = ds[k]
        s = read(EXTRA / f"{k}.json")
        assert (folder / "stock.xlsx").exists() == bool(d["stock"])
        assert len(list(folder.iterdir())) == 20 + int(bool(d["stock"]))
        for path in folder.iterdir():
            size = path.stat().st_size
            assert 0 < size < 5000000
            largest = max(size, largest)
            stats["bytes"] += size
            stats[path.suffix] += 1
            f = path.stem
            if path.suffix == ".xlsx":
                rows = cells(path)
                if f == "financials":
                    for col, y in enumerate(d["years"], 1):
                        assert (
                            rows[0][col] - rows[1][col] - rows[2][col]
                            == rows[3][col]
                            == y["profit"]
                        )
                        assert (
                            sum(row[col] for row in rows[4:10])
                            == rows[10][col]
                            == rows[15][col]
                            == sum(row[col] for row in rows[11:15])
                        )
                    assert rows[4][-1] == d["balance"]["cash"]
                else:
                    col = 7 if f == "equipment" else -1
                    actual = sum(r[col] for r in rows[:-1])
                    goal = {
                        "customers": d["balance"]["owedByCustomers"],
                        "suppliers": d["balance"]["owedToSuppliers"],
                        "employees": d["staff"]["payPerYear"],
                        "stock": d["balance"]["stock"],
                        "equipment": d["machinesValueNow"],
                    }
                    assert rows[-1][col] == actual == goal[f], path
                continue
            assert path.suffix == ".pdf"
            with pymupdf.open(path) as pdf:
                assert len(pdf) == 1
                text = pdf[0].get_text()
            assert MARK in text and d["legalName"] in text, path
            amounts = re.findall(r"-?\$[\d,]+(?:\.\d\d)?", text)
            if f.startswith(("bill-", "invoice-", "delivery-", "order-")):
                idx = int(f[-2:]) - 1
                ref = s["salesIds" if f.startswith("invoice-") else "billIds"][idx]
                assert (
                    ref in text and len(amounts) == 3 and len(set(amounts)) == 1
                ), path
                if ref.startswith("co-"):
                    sid = ref.split("-inv-")[0]
                    inv = next(x for x in ds[sid]["unpaidInvoices"] if x["id"] == ref)
                else:
                    inv = next(
                        o["invoice"]
                        for o in s["outsideSuppliers"]
                        if o.get("invoice", {}).get("id") == ref
                    )
                assert (
                    amounts[0] == f"${inv['amount']:,.2f}" and inv["issued"] in text
                ), path
                if f.startswith(("invoice-", "bill-")):
                    assert inv["due"] in text, path
                    if not inv.get("external", True):
                        dest = sold if f.startswith("invoice-") else owed
                        assert ref not in dest
                        dest[ref] = (inv["issued"], inv["due"], amounts[0])
                else:
                    assert s["orders"][idx]["ordered"] in text
            elif f == "bank-statement":
                assert (
                    amounts[1] == amounts[-1] == f"${d['balance']['cash']:,.2f}"
                    and s["bank"]["account"] in text
                )
            elif f == "financials":
                assert amounts[9:12] == [
                    ("-" if y["profit"] < 0 else "") + f"${abs(y['profit']):,}"
                    for y in d["years"]
                ]
                assert amounts[30:33] == amounts[-3:]
            else:
                assert f == "company-profile" and d["address"] in text
        if index % 250 == 0:
            print("Checked", index, flush=True)
    if first == 1 and last == 2000:
        assert sold == owed and len(sold) == 3261
        assert (
            stats["bytes"] < 500000000
            and stats[".pdf"] == 30000
            and stats[".xlsx"] == 11437
        )
        print("Matched trades", len(sold))
    print(dict(stats), "largest", largest)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O so that checks are enabled.")
    audit(Path(sys.argv[1]), *map(int, sys.argv[2:]))
