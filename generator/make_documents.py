"""Makes the documents of one or more companies, in documents/<company id>/.

python generator/make_documents.py abrego-garage-doors           all documents and 5 invoices
python generator/make_documents.py abrego-garage-doors --all-invoices
python generator/make_documents.py --every-company               all companies; takes about 10 minutes
Add --v2 for the companies in gpt-v2/, and --out FOLDER to save somewhere else.
"""
import argparse, csv, json, os, random
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import xlsxwriter
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
COLORS = ["#1f4e79", "#2d6a4f", "#7a3e1d", "#5b2a86", "#8a1c3b", "#374151"]
HAS = [("Cash", "cash"), ("Owed by customers", "owedByCustomers"), ("Stock", "stock"), ("Machines", "machines"), ("Property", "property"), ("Other", "otherAssets")]
OWES = [("Owed to suppliers", "owedToSuppliers"), ("Bank loans", "bankLoans"), ("Other debts", "otherDebts"), ("Owners' part", "ownersValue")]
AGES = [("0-30 days", 0, 30), ("31-60 days", 31, 60), ("61-90 days", 61, 90), ("Over 90 days", 91, 9999)]

pages = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=True)
pages.filters["usd"] = lambda v: f"${float(v):,.2f}".replace("$-", "-$")
pages.filters["usd0"] = lambda v: f"${float(v or 0):,.0f}".replace("$-", "-$")


files = {}  # company id -> its file; filled in main()


def company(id):
    return json.loads(files[id].read_text(encoding="utf-8"))


def read_records(root, name, ids):
    rows = defaultdict(list)
    with open(root / "records" / f"{name}.csv", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            if row["company"] in ids:
                rows[row["company"]].append(row)
    return rows


def excel(path, sheets):
    """Each sheet is (name, headers, rows, headers of the columns to total)."""
    with xlsxwriter.Workbook(path) as book:
        bold, dollars, total = book.add_format({"bold": True, "bottom": 1}), book.add_format({"num_format": "$#,##0.00"}), book.add_format({"bold": True, "num_format": "$#,##0.00", "top": 1})
        for name, headers, rows, totals in sheets:
            sheet = book.add_worksheet(name)
            sheet.freeze_panes(1, 0)
            sheet.set_footer("&CMade-up company. Test data only.")
            for col, header in enumerate(headers):
                sheet.write(0, col, header, bold)
                sheet.set_column(col, col, min(45, max([len(header)] + [len(str(r[col])) for r in rows]) + 3))
                for line, row in enumerate(rows, 1):
                    sheet.write(line, col, row[col], dollars if isinstance(row[col], float) else None)
                if header in totals:
                    letter = xlsxwriter.utility.xl_col_to_name(col)
                    sheet.write_formula(len(rows) + 1, col, f"=SUM({letter}2:{letter}{len(rows) + 1})", total, round(sum(r[col] for r in rows), 2))
            sheet.write(len(rows) + 1, 0, "Total", bold) if totals else None


def aging(rows, who):
    """One line for each customer or supplier, with the amounts by age."""
    names = defaultdict(lambda: [0.0] * len(AGES))
    for row in rows:
        spot = next(i for i, (_, low, high) in enumerate(AGES) if low <= int(row["days_old"]) <= high)
        names[row[who]][spot] += float(row["amount"])
    headers = [who.title()] + [a[0] for a in AGES] + ["Total"]
    return "By " + who, headers, [[n, *(round(v, 2) for v in a), round(sum(a), 2)] for n, a in sorted(names.items(), key=lambda x: -sum(x[1]))], headers[1:]


def make(job):
    id, invoices, lines, bills, machines, base, all_invoices, out = job
    c, folder = company(id), out / id
    (folder / "invoices").mkdir(parents=True, exist_ok=True)

    def pdf(path, template, title, subtitle, **data):
        page = pages.get_template(template).render(c=c, title=title, subtitle=subtitle, color=COLORS[sum(map(ord, id)) % len(COLORS)], **data)
        HTML(string=page, base_url=str(HERE) + "/").write_pdf(folder / path)

    chosen = invoices if all_invoices else pick(id, invoices)
    for inv in chosen:
        buyer = company(inv["customer_company"]) if inv["customer_company"] else None
        pdf(f"invoices/{inv['invoice']}.pdf", "invoice.html", "Invoice", inv["invoice"], inv=inv, buyer=buyer, lines=[l for l in lines if l["invoice"] == inv["invoice"]])
    pdf("financial-statements.pdf", "financials.html", "Financial statements", "At December 31, 2025", has=HAS, owes=OWES, total=sum(c["balance"][k] for _, k in HAS))
    pdf("loan-request.pdf", "loan-request.html", *(("Loan request", "To: the lender") if c["loan"]["asked"] else ("Company summary", "")))
    pdf("borrowing-base.pdf", "borrowing-base.html", "Borrowing base", "At December 31, 2025", b=base)

    excel(folder / "customer-aging.xlsx", [aging(invoices, "customer"), ("Invoices", ["Invoice", "Customer", "Sent", "Due", "Days old", "Amount", "Status"],
          [[i["invoice"], i["customer"], i["sent"], i["due"], int(i["days_old"]), float(i["amount"]), i["status"]] for i in invoices], ["Amount"])])
    excel(folder / "supplier-aging.xlsx", [aging(bills, "supplier"), ("Bills", ["Bill", "Supplier", "Received", "Due", "Days old", "Amount"],
          [[b["bill"], b["supplier"], b["received"], b["due"], int(b["days_old"]), float(b["amount"])] for b in bills], ["Amount"])])
    excel(folder / "machine-list.xlsx", [("Machines", ["Machine", "Maker", "Model", "Year", "Quantity", "Serial number", "Location", "Condition", "Last checked", "New price each", "Value now", "Quick sale value", "Has a loan"],
          [[m["machine"], m["maker"], m["model"], int(m["year"]), int(m["quantity"]), m["serial"], m["location"], m["condition"], m["last_checked"], float(m["new_price_each"]), float(m["value_now"]), float(m["quick_sale_value"]), m["has_loan"]] for m in machines], ["Value now", "Quick sale value"])])
    employees = [("Employees", ["Name", "Job", "Years here", "Pay a year"], [[e["name"], e["job"], e["yearsHere"], float(e["annualPay"])] for e in c["staff"]["employees"]], ["Pay a year"])] if "employees" in c["staff"] else []
    excel(folder / "payroll-and-stock.xlsx", employees + [("Payroll", ["Job", "People", "Average pay", "Lowest pay", "Highest pay", "Pay a year"],
          [[j["job"], j["people"], float(j["averagePay"]), float(j["lowPay"]), float(j["highPay"]), float(j["people"] * j["averagePay"])] for j in c["staff"]["jobs"]], ["Pay a year"]),
          ("Stock", ["Item", "Value"], [[s["what"], float(s["value"])] for s in c["stock"]], ["Value"])])
    return id


def pick(id, invoices):
    """Five useful invoices: the largest, the oldest, one between two companies here, and others."""
    linked = [i for i in invoices if i["customer_company"]][:1]
    first = [max(invoices, key=lambda i: float(i["amount"])), max(invoices, key=lambda i: int(i["days_old"])), *linked]
    rest = random.Random(id).sample(invoices, min(5, len(invoices)))
    return list({i["invoice"]: i for i in first + rest}.values())[:5]


def main():
    args = argparse.ArgumentParser()
    args.add_argument("ids", nargs="*")
    args.add_argument("--all-invoices", action="store_true")
    args.add_argument("--every-company", action="store_true")
    args.add_argument("--v2", action="store_true", help="use the companies in gpt-v2/")
    args.add_argument("--out", type=Path, default=ROOT / "documents", help="folder for the documents")
    args = args.parse_args()
    root, folder = (ROOT / "gpt-v2", "dataset/companies") if args.v2 else (ROOT, "companies")
    files.update({p.stem: p for p in (root / folder).rglob("*.json")})
    ids = sorted(files) if args.every_company else args.ids
    unknown = [i for i in ids if i not in files]
    if unknown or not ids:
        raise SystemExit(f"Not found: {', '.join(unknown)}" if unknown else __doc__)
    if not (root / "records").exists():
        raise SystemExit("Run make_records.py first, or records_from_v2.py for --v2")
    invoices, lines, bills, machines, bases = (read_records(root, n, set(ids)) for n in ("invoices", "invoice_lines", "bills", "machines", "borrowing_base"))
    jobs = ((i, invoices[i], lines[i], bills[i], machines[i], bases[i][0], args.all_invoices, args.out) for i in ids)
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) - 1)) as workers:
        for done in workers.map(make, jobs):
            print(done)


if __name__ == "__main__":
    main()
