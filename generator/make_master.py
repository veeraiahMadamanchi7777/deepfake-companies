"""Builds master/: one clean set of company facts, with no assumptions in it. Use: python generator/make_master.py"""
import csv, json, re, sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "master"

# First match wins. Anything else in the first collection is a manufacturer.
SECTORS = [
    ("Business support", "staffing|registry"),
    ("Professional services", "^IT |Managed IT|Drone"),
    ("Construction", "contracting$|roofing|Scaffolding"),
    ("Transportation", "trucking|delivery"),
    ("Recycling", "recycling|Scrap"),
    ("Repair and personal services", "laundry|linen|garments|Fleet repair|Machine rebuilding|Railcar repair|Floor mats"),
    ("Manufacturing", "bakery"),
    ("Wholesale", "distribution|wholesale|supply|import|reselling|dealing|Used auto parts|Vending|Hose and fittings|Doors and hardware|Tools and shop|Wheels and custom|Farm parts"),
]

# Table: columns. The first columns that end in _id link the tables together.
TABLES = {
    "companies": "company_id legal_name sector industry city state address phone email website tax_id founded year_end employees yearly_pay products about software permits insurance source_file",
    "owners": "company_id name date_of_birth job share_percent home_city years_in_industry background",
    "employees": "company_id employee_id name job yearly_pay years_here manager_id",
    "jobs": "company_id job people average_pay",
    "sites": "company_id use city square_feet owned value rent_per_month shifts details",
    "machines": "company_id name maker model year count new_price_each value_now financed use",
    "stock": "company_id item value",
    "customers": "company_id customer_id name share_percent terms",
    "suppliers": "company_id supplier_id name supplies terms",
    "yearly_results": "company_id year sales direct_costs other_costs profit",
    "balance_sheets": "company_id cash owed_by_customers stock machines property other_assets owed_to_suppliers bank_loans other_debts owners_value",
}


def sector(c):
    return c.get("sector") or next((name for name, words in SECTORS if re.search(words, c["industry"], re.I)), "Manufacturing")


def known(id, ids):
    return id if id in ids else ""


def rows(c, path, ids):
    id, b, s = c["id"], c["balance"], c["staff"]
    city, state = c["location"].rsplit(", ", 1)
    lists = ("; ".join(c[k]) for k in ("permits", "insurance"))
    yield "companies", [id, c["legalName"], sector(c), c["industry"], city, state, c["address"], c["phone"], c["email"], c["website"], c["taxId"], c["founded"], c["yearEnd"], s["total"], s["payPerYear"], "; ".join(c["products"]), c["about"], c["software"], *lists, path.relative_to(ROOT).as_posix()]
    for o in c["ownerList"]:
        yield "owners", [id, o["name"], o["dateOfBirth"], o["job"], o["sharePercent"], o["homeCity"], o["yearsInIndustry"], o["background"]]
    for e in s.get("employees", []):
        yield "employees", [id, e["id"], e["name"], e["job"], e["annualPay"], e["yearsHere"], e["managerId"]]
    for j in s["jobs"]:
        yield "jobs", [id, j["job"], j["people"], j["averagePay"]]
    for x in c["sites"]:
        yield "sites", [id, x["use"], x["city"], x["squareFeet"], x["owned"], x["value"], x["rentPerMonth"], x["shifts"], x["details"]]
    for m in c["machines"]:
        maker, model = ("", "") if m["maker"] == "Unspecified" else (m["maker"], m["model"])
        yield "machines", [id, m["name"], maker, model, m["year"], m["count"], m["newPriceEach"], m["valueNow"], m["financed"], m["use"]]
    for x in c["stock"]:
        yield "stock", [id, x["what"], x["value"]]
    for x in c["customers"]:
        yield "customers", [id, known(x.get("companyId"), ids), x["name"], x["share"], x["terms"]]
    for x in c["suppliers"]:
        yield "suppliers", [id, known(x.get("companyId"), ids), x["name"], x["supplies"], x["terms"]]
    for y in c["years"]:
        yield "yearly_results", [id, y["year"], y["sales"], y["directCosts"], y["otherCosts"], y["profit"]]
    yield "balance_sheets", [id, *(b[k] for k in "cash owedByCustomers stock machines property otherAssets owedToSuppliers bankLoans otherDebts ownersValue".split())]


def main():
    paths = [p for p in sorted((ROOT / "companies").glob("*.json")) if not p.stem.startswith("sim-")]
    paths += sorted((ROOT / "gpt-v2/dataset/companies").rglob("*.json"))
    ids = {p.stem for p in paths}
    data = {name: [] for name in TABLES}
    for path in paths:
        for table, row in rows(json.loads(path.read_text(encoding="utf-8")), path, ids):
            data[table].append(["yes" if v is True else "no" if v is False else v for v in row])

    OUT.mkdir(exist_ok=True)
    (OUT / "master.sqlite").unlink(missing_ok=True)
    db = sqlite3.connect(OUT / "master.sqlite")
    for table, columns in TABLES.items():
        columns = columns.split()
        with open(OUT / f"{table}.csv", "w", newline="", encoding="utf-8") as f:
            csv.writer(f, lineterminator="\n").writerows([columns, *data[table]])
        key = " PRIMARY KEY" if table == "companies" else " REFERENCES companies"
        db.execute(f"CREATE TABLE {table} ({', '.join(c + (key if c == 'company_id' else '') for c in columns)})")
        db.executemany(f"INSERT INTO {table} VALUES ({','.join('?' * len(columns))})", data[table])
        if table != "companies":
            db.execute(f"CREATE INDEX {table}_company ON {table} (company_id)")
        print(f"{table}: {len(data[table]):,} rows")
    db.commit()
    db.close()


if __name__ == "__main__":
    main()
