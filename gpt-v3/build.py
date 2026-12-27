"""Generate and verify selected company folders under the requested document root."""

from pathlib import Path
from collections import Counter
import argparse
import pymupdf as fitz
from reportlab.pdfgen.canvas import Canvas
from reportlab import rl_config
from source import load, EXTRA, MARK, read, HERE
from layouts import trade, statement, financials, profile
from books import sheets, workbook

rl_config.useA85 = 0


def pdf(path, page, test):
    if not test:
        cv = Canvas(str(path), pagesize=(612, 792), pageCompression=1, invariant=1)
        cv.setTitle(page.title)
        cv.setSubject(MARK)
        for row in page.draw:
            cv.setFillColor("#" + row[-1])
            if row[0] == "box":
                _, x, y, w, h, _ = row
                cv.rect(x, 792 - y - h, w, h, fill=1, stroke=0)
            else:
                _, x, y, msg, size, font, _ = row
                cv.setFont(font, size)
                cv.drawString(x, 792 - y, msg)
        cv.save()
    with fitz.open(path) as doc:
        assert len(doc) == 1 and not doc.is_repaired, path
        p = doc[0]
        expected = "".join(i[3] for i in page.draw if i[0] == "text")
        clean = lambda s: "".join(s.split())
        words = p.get_text()
        assert MARK in words and clean(words) == clean(expected), (
            path,
            words,
            expected,
        )
        # Force the rasterizer through every vector and font resource.
        img = p.get_pixmap(matrix=fitz.Matrix(0.25, 0.25), colorspace=fitz.csGRAY)
        assert min(img.samples) < 128, path


def sources():
    ds = load()
    assert len(ds) == 2000
    docs = {k: read(EXTRA / f"{k}.json") for k in ds}
    parties = {
        k: dict(name=c["legalName"], address=c["address"]) for k, c in ds.items()
    }
    trades = {i["id"]: i for c in ds.values() for i in c["unpaidInvoices"]}
    sold = Counter()
    purchased = Counter()
    for k, c in ds.items():
        info = docs[k]
        assert info["companyId"] == k and info["balances"]["2025"] == c["balance"]
        assert (
            len(set(info["billIds"])) == 3
            and len(set(info["salesIds"])) == 5
            and len(info["orders"]) == 2
        )
        assert set(info["salesIds"]) <= {i["id"] for i in c["unpaidInvoices"]}
        bank = info["bank"]
        running = bank["opening"]
        assert bank["account"].startswith("TEST")
        for t in bank["transactions"]:
            running += t["change"]
            assert (
                running == t["balance"]
                and bank["fromDate"] <= t["date"] <= bank["through"]
            )
        assert running == bank["closing"] == c["balance"]["cash"]
        for o in info["outsideSuppliers"]:
            parties[o["companyId"]] = dict(name=o["name"])
            if "invoice" in o:
                i = o["invoice"]
                assert (
                    i["sellerId"] == o["companyId"] and i["amount"] == o["outstanding"]
                )
                trades[i["id"]] = i
        for j in info["salesIds"]:
            if not trades[j]["external"]:
                sold[j] += 1
        for j in info["billIds"]:
            assert trades[j]["customerId"] == k
            if trades[j]["sellerId"] in ds:
                assert j in c["payableInvoiceIds"]
                purchased[j] += 1
        for j, order in enumerate(info["orders"]):
            assert (
                order["invoiceId"] == info["billIds"][j]
                and order["ordered"]
                <= order["delivered"]
                == trades[order["invoiceId"]]["issued"]
            )
    assert sold == purchased and max(sold.values()) == 1
    return ds, docs, parties, trades


def build(k, root, test, data):
    ds, docs, parties, trades = data
    c = ds[k]
    x = docs[k]
    folder = root / k
    if not test:
        folder.mkdir(exist_ok=True, parents=True)
    names = []

    def page(name, p):
        names.append(name + ".pdf")
        pdf(folder / names[-1], p, test)

    for group, title, stem in [
        ("salesIds", "Sales invoice", "invoice"),
        ("billIds", "Supplier bill", "bill"),
    ]:
        for n, j in enumerate(x[group], 1):
            page(f"{stem}-{n:02}", trade(c, x, trades[j], parties, title))
    for n, o in enumerate(x["orders"], 1):
        for title, stem in [("Purchase order", "order"), ("Delivery note", "delivery")]:
            page(
                f"{stem}-{n:02}", trade(c, x, trades[o["invoiceId"]], parties, title, o)
            )
    page("bank-statement", statement(c, x))
    page("financials", financials(c, x))
    page("company-profile", profile(c, x))
    for tab in sheets(c, x):
        names.append(tab[0] + ".xlsx")
        workbook(folder / names[-1], c, x, tab, test)
    assert set(p.name for p in folder.iterdir()) == set(names)
    sizes = [(folder / n).stat().st_size for n in names]
    assert min(sizes) > 0 and max(sizes) < 5000000
    return len(names), sum(sizes), max(sizes)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("root", type=Path)
    a.add_argument("--first", type=int, default=1)
    a.add_argument("--last", type=int, default=2000)
    a.add_argument("--check", action="store_true")
    a.add_argument("--only", nargs="+", type=int)
    args = a.parse_args()
    if not __debug__:
        a.error("Run without -O so that checks are enabled.")
    if args.root.resolve().is_relative_to(HERE.parent):
        a.error("Choose a folder outside deepfake-companies.")
    data = sources()
    total = size = largest = 0
    for n in args.only or range(args.first, args.last + 1):
        count, used, biggest = build(f"co-{n:07}", args.root, args.check, data)
        total += count
        size += used
        largest = max(largest, biggest)
        if n % 100 == 0:
            print("Through", n, total, size, largest, flush=True)
    print("Verified", total, "documents,", size, "bytes, largest", largest)
