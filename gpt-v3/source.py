"""Create per-company supplemental records, retaining the checked v2 files as source."""

from collections import defaultdict
from datetime import date, timedelta
import json
from pathlib import Path
from random import Random
import subprocess, sys

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "gpt-v2" / "dataset"
EXTRA = HERE / "data"
ASSETS = ["cash", "owedByCustomers", "stock", "machines", "property", "otherAssets"]
DEBTS = ["owedToSuppliers", "bankLoans", "otherDebts"]
MARK = "Made-up company. Test data only."


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def load():
    return {p.stem: read(p) for p in sorted((DATA / "companies").glob("*/*.json"))}


def divide(amount, n):
    return [amount // n + int(i < amount % n) for i in range(n)]


def select(companies):
    # Round-robin matching prevents a high-volume seller from using all buyer slots.
    sales = defaultdict(list)
    bills = defaultdict(list)
    pending = defaultdict(list)
    for s, d in companies.items():
        for i in d["unpaidInvoices"]:
            if not i["external"]:
                pending[i["customerId"]].append(i)
    for b in pending:
        pending[b].sort(
            key=lambda i: (
                len(companies[i["sellerId"]]["unpaidInvoices"]),
                -i["amount"],
            )
        )
    for tier in range(3):
        for b in sorted(pending, key=lambda k: len(pending[k])):
            opts = [
                i
                for i in pending[b]
                if len(sales[i["sellerId"]]) < 5 and i not in bills[b]
            ]
            if opts:
                trade = min(
                    opts,
                    key=lambda i: (
                        any(j["sellerId"] == i["sellerId"] for j in bills[b]),
                        len(sales[i["sellerId"]]),
                    ),
                )
                bills[b].append(trade)
                sales[trade["sellerId"]].append(trade)
    for s, d in companies.items():
        opts = [i for i in d["unpaidInvoices"] if i["external"]]
        opts.sort(key=lambda i: (-i["daysLate"], -i["amount"]))
        sales[s] += opts[: 5 - len(sales[s])]
    return sales, bills


def supplement(d, sales, bills, companies):
    key = d["id"]
    n = int(key[3:])
    r = Random(key)
    bankname = [
        "Willowbend Test Bank",
        "Stonefield Test Bank",
        "Foxhaven Test Bank",
        "Alderbrook Test Bank",
    ][n % 4]
    ledger = d["balance"]
    history = []
    for y in d["years"][:-1]:
        # Hold turnover ratios steady, and use the pre-tax balance residual for equity.
        prior = {
            k: round(ledger[k] * y["sales"] / d["years"][-1]["sales"])
            for k in ASSETS + DEBTS
        }
        prior["ownersValue"] = sum(prior[k] for k in ASSETS) - sum(
            prior[k] for k in DEBTS
        )
        history.append(prior)
    op = d["operations"]
    # Estimate December flows from the annual run rate. Set collections to reconcile closing cash.
    wages = round(d["staff"]["payPerYear"] / 24)
    overhead = round(
        (
            sum(op["expenses"].values())
            - op["expenses"]["depreciation"]
            - op["expenses"]["basePay"]
            - op["expenses"]["rent"]
            + op["interest"]
        )
        / 12
    )
    rent = d["sites"][0]["rentPerMonth"]
    vendor = round(op["purchases"] / 12)
    out = 2 * wages + overhead + rent + vendor
    opening = round(ledger["cash"] * r.uniform(0.91, 1.09))
    collections = divide(out + ledger["cash"] - opening, 4)
    movements = [
        (1, "Customer receipts", collections[0]),
        (2, "Facility rent", -rent),
        (5, "Supplier payments", -vendor // 2),
        (9, "Customer receipts", collections[1]),
        (12, "Payroll", -wages),
        (16, "Customer receipts", collections[2]),
        (18, "Supplier payments", -(vendor // 2)),
        (22, "Customer receipts", collections[3]),
        (26, "Payroll", -wages),
        (30, "Operating costs and interest", -overhead),
    ]
    running = opening
    tx = []
    for day, label, delta in movements:
        running += delta
        tx.append(
            dict(date=f"2025-12-{day:02}", memo=label, change=delta, balance=running)
        )
    assert running == ledger["cash"]
    bank = dict(
        name=bankname,
        account="TEST-" + key[3:],
        fromDate="2025-12-01",
        through=d["asOf"],
        opening=opening,
        transactions=tx,
        closing=running,
    )
    invoices = [i["id"] for i in sales]
    receipts = [i["id"] for i in bills]
    others = []
    gap = 3 - len(bills)
    slots = gap or 1
    external = op["externalMarket"]
    for k, (spend, balance) in enumerate(
        zip(divide(external["purchases"], slots), divide(external["payable"], slots)), 1
    ):
        what, label = [
            ("Operating supplies", "Business Supply"),
            ("Equipment servicing", "Equipment Care"),
            ("Facility services", "Facility Services"),
        ][k - 1]
        name = (
            r.choice(["Haven", "West", "Pine", "Valley", "Laurel", "Highland", "Stone"])
            + " "
            + r.choice(["Creek", "Bridge", "Park", "Point", "Lane"])
            + " "
            + label
            + ", LLC"
        )
        uid = f"vendor-{n:07}-{k}"
        sup = dict(
            companyId=uid,
            name=name,
            annualAmount=spend,
            outstanding=balance,
            supplies=what,
            terms="30 days",
        )
        others.append(sup)
        if gap:
            day = date(2025, 12, r.randint(2, 23))
            inv = dict(
                id=f"{uid}-bill",
                sellerId=uid,
                customerId=key,
                customerName=d["legalName"],
                issued=day.isoformat(),
                due=(day + timedelta(days=30)).isoformat(),
                amount=balance,
                description=what,
            )
            bills.append(inv)
            receipts.append(inv["id"])
            sup["invoice"] = inv
    pos = []
    for num, i in enumerate(bills[:2], 1):
        issued = date.fromisoformat(i["issued"])
        pos.append(
            dict(
                orderId=f"PO-{n:07}-{num}",
                ordered=(issued - timedelta(days=r.randint(4, 16))).isoformat(),
                deliveryId=f"DN-{n:07}-{num}",
                delivered=i["issued"],
                invoiceId=i["id"],
            )
        )
    return dict(
        companyId=key,
        source=next((DATA / "companies" / f"{(n-1)//500:03}").glob(key + ".json"))
        .relative_to(DATA.parent.parent)
        .as_posix(),
        design=(n - 1) % 8 + 1,
        synthetic=True,
        balances=dict(zip(["2023", "2024", "2025"], history + [ledger])),
        bank=bank,
        salesIds=invoices,
        billIds=receipts,
        outsideSuppliers=others,
        orders=pos,
    )


def prepare():
    subprocess.run(
        [sys.executable, str(DATA.parent / "generator/verify_exports.py"), str(DATA)],
        check=True,
    )
    ds = load()
    assert len(ds) == 2000
    sales, bills = select(ds)
    print("Paired internal documents", sum(map(len, bills.values())))
    EXTRA.mkdir(exist_ok=True)
    for key, d in ds.items():
        info = supplement(d, sales[key], bills[key], ds)
        (EXTRA / (key + ".json")).write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O so that checks are enabled.")
    prepare()
