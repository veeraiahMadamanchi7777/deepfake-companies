"""Writes GPT v2's invoices, bills and machines in the same form as records/. Use: python generator/records_from_v2.py"""
import json, random
from datetime import date
import make_records as r

V2 = r.ROOT / "gpt-v2"


def short(id):
    """co-0001802-inv-0001 becomes INV-0001802-0001"""
    _, company, _, number = id.split("-")
    return f"INV-{company}-{number}"


def main():
    random.seed(2025), r.Faker.seed(2025)
    companies = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((V2 / "dataset" / "companies").rglob("*.json"))]
    names = {c["id"]: c["legalName"] for c in companies}
    every = {i["id"]: i for c in companies for i in c["unpaidInvoices"]}
    age = lambda i: (r.AS_OF - date.fromisoformat(i["issued"])).days
    invoices, lines, bills, bases = [], [], [], []
    for c in companies:
        for i in c["unpaidInvoices"]:
            status = "late" if i["daysLate"] else "not due"
            invoices.append([c["id"], short(i["id"]), i["customerName"], "" if i["external"] else i["customerId"], i["issued"], i["due"], age(i), r.money(i["amount"] * 100), status])
            lines.append([c["id"], short(i["id"]), i["description"], 1, r.money(i["amount"] * 100), r.money(i["amount"] * 100)])
        for i in (every[id] for id in c["payableInvoiceIds"]):
            bills.append([c["id"], short(i["id"]), names[i["sellerId"]], i["sellerId"], i["issued"], i["due"], age(i), r.money(i["amount"] * 100)])
        if other := c["operations"]["externalMarket"]["payable"]:
            bills.append([c["id"], "", "Other suppliers, combined", "", "", "", 0, r.money(other * 100)])
        base = r.borrowing_base(c, [{"customer": i["customerId"], "cents": i["amount"] * 100, "age": age(i)} for i in c["unpaidInvoices"]])
        bases.append([c["id"], *(r.money(v) for v in base.values())])
    r.write("invoices.csv", r.INVOICES, invoices, V2)
    r.write("invoice_lines.csv", r.LINES, lines, V2)
    r.write("bills.csv", r.BILLS, bills, V2)
    r.write("machines.csv", r.MACHINES, (row for c in companies for row in r.machines(c)), V2)
    r.write("borrowing_base.csv", r.BASE, bases, V2)


if __name__ == "__main__":
    main()
