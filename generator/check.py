"""Checks that the records match the company files. Use: python generator/check.py"""
import csv, json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
rows = lambda name: list(csv.DictReader(open(ROOT / "records" / f"{name}.csv", encoding="utf-8")))
cents = lambda text: round(float(text) * 100)
owed, owes, machines, lines, people, problems = Counter(), Counter(), Counter(), Counter(), defaultdict(set), []
invoices, bills = rows("invoices"), rows("bills")
for i in invoices: owed[i["company"]] += cents(i["amount"])
for b in bills: owes[b["company"]] += cents(b["amount"])
for m in rows("machines"): machines[m["company"]] += int(m["value_now"])
for l in rows("invoice_lines"): lines[l["company"], l["invoice"]] += cents(l["amount"])
for path in (ROOT / "companies").glob("*.json"):
    c = json.loads(path.read_text(encoding="utf-8"))
    b = c["balance"]
    if owed[c["id"]] != b["owedByCustomers"] * 100: problems.append(f"{c['id']}: invoices do not match")
    if owes[c["id"]] != b["owedToSuppliers"] * 100: problems.append(f"{c['id']}: bills do not match")
    if machines[c["id"]] != c["machinesValueNow"]: problems.append(f"{c['id']}: machines do not match")
problems += [f"{i['company']} {i['invoice']}: lines do not add up" for i in invoices if lines[i["company"], i["invoice"]] != cents(i["amount"])]
problems += [f"{i['company']} {i['invoice']}: amount is not above zero" for i in invoices if cents(i["amount"]) <= 0]
if len({(i["company"], i["invoice"]) for i in invoices}) < len(invoices): problems.append("an invoice number is used twice")
sold = {(i["company"], i["customer_company"], i["invoice"], i["amount"]) for i in invoices if i["customer_company"]}
bought = {(b["supplier_company"], b["company"], b["bill"], b["amount"]) for b in bills if b["supplier_company"]}
if sold != bought: problems.append("sales and bills between companies do not match")
print("\n".join(problems[:20]) or f"All good: {len(owed):,} companies, {len(invoices):,} invoices, {len(sold):,} of them between companies here")
raise SystemExit(bool(problems))
