"""Independently read the saved population. No source data or network needed."""

import csv, json, sqlite3, sys
from contextlib import closing
from pathlib import Path
from checks import validate


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_exports(folder):
    root = Path(folder)

    def read(name):
        with (root / name).open(encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    rows = read("companies.csv")
    companies = [
        json.loads((root / r["file"]).read_text(encoding="utf8")) for r in rows
    ]
    require(
        {(root / r["file"]) for r in rows} == set((root / "companies").rglob("*.json")),
        "Unindexed profile",
    )
    for d, r in zip(companies, rows):
        require(
            (
                r["id"],
                r["name"],
                int(r["sales_2025"]),
                int(r["profit_2025"]),
                int(r["owed_by_customers"]),
                int(r["overdue"]),
                r["health"],
            )
            == (
                d["id"],
                d["legalName"],
                d["operations"]["sales"],
                d["years"][-1]["profit"],
                d["aging"]["total"],
                d["aging"]["overdue"],
                d["status"],
            ),
            "Company index mismatch",
        )
    contracts = read("contracts.csv")
    for c in contracts:
        for field in ("annualAmount", "outstanding", "paysIn"):
            c[field] = int(c[field])
    summary = validate(companies, contracts)
    manifest = json.loads((root / "summary.json").read_text())
    require(all(manifest[k] == v for k, v in summary.items()), "Summary mismatch")
    csv_invoices = read("unpaid_invoices.csv")
    require(len(csv_invoices) == summary["unpaidInvoices"], "Invoice CSV count")
    for i, r in zip((i for d in companies for i in d["unpaidInvoices"]), csv_invoices):
        require(
            {k: str(v) if v is not None else "" for k, v in i.items()} == r,
            "Invoice CSV mismatch",
        )
    with closing(
        sqlite3.connect(
            (root / "companies.sqlite").resolve().as_uri() + "?mode=ro", uri=True
        )
    ) as db:
        require(
            db.execute("PRAGMA integrity_check").fetchone()[0] == "ok",
            "Database integrity",
        )
        require(
            not db.execute("PRAGMA foreign_key_check").fetchone(),
            "Foreign key violation",
        )
        for name, expected in [
            ("companies", "companies"),
            ("employees", "employees"),
            ("contracts", "contracts"),
            ("invoices", "unpaidInvoices"),
            ("reciprocal_trade", "reciprocalPairs"),
            ("major_customers", "concentratedCompanies"),
        ]:
            require(
                db.execute("SELECT COUNT(*) FROM " + name).fetchone()[0]
                == summary[expected],
                name + " row count",
            )
        invoices = {
            row[0]: row[1:]
            for row in db.execute(
                "SELECT id,seller_id,customer_id,contract_id,issued,due,amount,days_late FROM invoices"
            )
        }
        accounts = {
            row[0]: row[1:]
            for row in db.execute(
                "SELECT id,name,sales,profit,payroll,receivables,payables,status FROM companies"
            )
        }
        for d in companies:
            require(
                accounts[d["id"]]
                == (
                    d["legalName"],
                    d["operations"]["sales"],
                    d["years"][-1]["profit"],
                    d["staff"]["payPerYear"],
                    d["balance"]["owedByCustomers"],
                    d["balance"]["owedToSuppliers"],
                    d["status"],
                ),
                "SQL company mismatch",
            )
            for i in d["unpaidInvoices"]:
                require(
                    invoices[i["id"]]
                    == (
                        i["sellerId"],
                        i["customerId"],
                        i["contractId"],
                        i["issued"],
                        i["due"],
                        i["amount"],
                        i["daysLate"],
                    ),
                    "SQL invoice mismatch",
                )
        for query in [
            "SELECT id FROM companies c LEFT JOIN aging a ON a.seller_id=c.id WHERE a.total IS NULL OR c.receivables<>a.total",
            "SELECT id FROM companies c WHERE c.payables<>c.outside_payables+coalesce((SELECT sum(amount) FROM invoices WHERE customer_id=c.id),0)",
            "SELECT id FROM companies c WHERE c.payroll<>(SELECT sum(salary) FROM employees WHERE company_id=c.id)",
            'SELECT id FROM companies c WHERE status<>"healthy" AND diagnosis IS NULL',
        ]:
            require(not db.execute(query).fetchone(), query)
    return summary


if __name__ == "__main__":
    print(json.dumps(check_exports(sys.argv[1]), indent=2))
