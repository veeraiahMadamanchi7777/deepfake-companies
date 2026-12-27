"""Makes invoices, bills, machine records and links for every company. Use: python generator/make_records.py

Everything comes from companies/*.json, so the totals match each company's balance sheet.
The same input always gives the same output.
"""
import csv, json, random, re
from datetime import date, timedelta
from pathlib import Path
from faker import Faker

ROOT = Path(__file__).resolve().parent.parent
AS_OF = date(2025, 12, 31)
LATE = {"healthy": (0, .03), "problem": (.05, .14), "serious": (.12, .28)}  # part of the money owed that is over 90 days old
fake = Faker("en_US")

# Columns of the files in records/
INVOICES = "company,invoice,customer,customer_company,sent,due,days_old,amount,status"
LINES = "company,invoice,item,quantity,unit_price,amount"
BILLS = "company,bill,supplier,supplier_company,received,due,days_old,amount"
MACHINES = "company,machine,maker,model,year,quantity,serial,location,condition,last_checked,new_price_each,value_now,quick_sale_value,has_loan"
BASE = "company,all_invoices,over_90_days,disputed,over_one_customer_limit,eligible,invoice_part,stock_part,most_to_lend,bank_loans_now,room"

# What kind of business each industry is, and which kinds buy from it. The first match wins.
KINDS = [
    ("staffing", "staffing"), ("computers", "it services|computer and office|electronics recycl"), ("trucking", "trucking|last mile"),
    ("vehicles", "tire|truck parts|auto parts yard|used truck|fleet|collision|batter|automotive paint|wholesale auto|wheels"),
    ("clothing", "uniform|laundry|linen|floor mats|clothing|garment"), ("packaging", "plastic film|packaging supply"),
    ("contractor", "roofing|electrical contracting|heating and cooling|prefab|scaffold"),
    ("supplies", "distribution|supply|import|wholesale|tools and shop|conveyors|pumps|fasteners"),
    ("scrap", "scrap|recycl"), ("furniture", "furniture"),
    ("metal", "stamping|foundry|machin|grinding|heat treat|laser|extrusion|molds|prototype|steel|gears|fencing|hydraulic|optical"),
    ("maker", "manufactur|assembly|panels|vehicle|ambulance|fans|garage doors|precast|stone|cabinet|mattress|railcar|car wash|drone"),
    ("food", ""),
]
MAKERS = ["maker", "metal", "food", "packaging", "furniture"]
BUYERS = {
    "staffing": MAKERS + ["clothing", "supplies"], "computers": MAKERS + ["contractor", "supplies", "trucking", "staffing"],
    "trucking": MAKERS + ["supplies", "vehicles"], "vehicles": ["trucking", "contractor", "supplies", "vehicles"],
    "clothing": MAKERS + ["contractor", "trucking"], "packaging": ["food", "clothing", "supplies"], "contractor": MAKERS + ["supplies"],
    "supplies": ["maker", "metal", "contractor", "trucking"], "scrap": ["metal"], "furniture": ["staffing", "computers", "contractor"],
    "metal": ["maker", "contractor", "metal"], "maker": ["contractor", "supplies"], "food": ["supplies", "food"],
}
SMALL_NAMES = {"contractor": "Properties,Builders,Development", "vehicles": "Auto Care,Fleet,Garage", "food": "Market,Foods,Cafe",
               "staffing": "Services,Partners,Clinic", "clothing": "Services,Outfitters,Hospitality"}


def kind(company):
    return next(name for name, words in KINDS if re.search(words, company["industry"].lower()))


def split(total, weights):
    """Splits a whole number by weight, with nothing lost."""
    parts, left, weight_left = [], total, sum(weights)
    for weight in weights:
        part = round(left * weight / weight_left) if weight_left else 0
        parts.append(part)
        left, weight_left = left - part, weight_left - weight
    return parts


def days(terms):
    found = re.search(r"(\d+) days", terms)
    return min(int(found[1]), 120) if found else 30


def is_group(name):
    """True for entries such as "150 smaller customers" or "Warehouses and cold stores", which are not one customer."""
    return name.count(" ") > 0 and all(word.islower() for word in re.findall(r"[A-Za-z]+", name)[1:]) or bool(re.search(r"smaller|others?\b|^about |various|walk-in|\b\d{2,}\b.*(shops|customers|accounts)", name, re.I))


def link_companies(companies):
    """Picks companies in the collection that buy from each other. Returns seller -> [(buyer, cents)]."""
    by_kind, room, links = {}, {}, {}
    for c in companies:
        by_kind.setdefault(kind(c), []).append(c)
        room[c["id"]] = c["balance"]["owedToSuppliers"] * 50  # at most half of what a buyer owes, in cents
    for seller in random.sample(companies, len(companies)):
        owed = seller["balance"]["owedByCustomers"] * 100
        unnamed = 100 - sum(x["share"] for x in seller["customers"] if not is_group(x["name"]))
        if unnamed < 10:
            continue
        pool = [b for k in BUYERS[kind(seller)] for b in by_kind.get(k, []) if b is not seller]
        near = [b for b in pool if b["location"][-2:] == seller["location"][-2:]]
        picked = {b["id"]: b for b in random.sample(near, min(2, len(near))) + random.sample(pool, 3)}
        for buyer in picked.values():
            cents = int(min(owed * unnamed / 100 * random.uniform(.05, .15), room[buyer["id"]] * random.uniform(.2, .5)))
            if cents > 50_000:
                room[buyer["id"]] -= cents
                links.setdefault(seller["id"], []).append((buyer, cents))
    return links


def item_lines(company, cents):
    """Turns an amount into one to three invoice lines. Returns the lines; they can be a few cents short."""
    lines, business = [], kind(company)
    products = random.sample(company["products"], min(len(company["products"]), random.choice([1, 1, 2, 3])))
    for product, amount in zip(products, split(cents, [random.uniform(.5, 2) for _ in products])):
        prices = [float(n.replace(",", "")) * (1e6 if m else 1) for n, m in re.findall(r"\$([\d,]*\.?\d+)( million)?", product)]
        name = re.split(r",? (?:average |about |from )?(?:retail |price )*\$", product)[0].strip(" ,")
        if business == "staffing":
            name, price = f"{name}, hours", random.uniform(27, 95)
        elif prices:
            price = random.uniform(min(prices), max(prices))
        else:
            price = amount / 100 / random.choice([1, 1, 2, 3, 4] if business in ("maker", "computers") else [2, 6, 10, 12, 24, 40, 100])
        if business == "contractor" or price * 100 > amount:
            name, quantity = f"{name}, {'progress billing' if business == 'contractor' else 'deposit'}", 1
        else:
            quantity = max(1, round(amount / 100 / max(price, .05)))
        lines.append({"item": name, "quantity": quantity, "unitCents": amount // quantity})
    return lines


def make_invoices(company, links):
    balance, business = company["balance"], kind(company)
    owed = balance["owedByCustomers"] * 100
    named = [x for x in company["customers"] if not is_group(x["name"])]
    pays = sum(x["share"] * x["paysIn"] for x in company["customers"]) / sum(x["share"] for x in company["customers"])
    unnamed = max(0, 100 - sum(x["share"] for x in named))
    linked = links.get(company["id"], [])
    *amounts, rest = split(owed, [x["share"] * max(x["paysIn"], 3) for x in named] + [unnamed * max(pays, 3)])
    size = min(max(owed / 40, 80_000), 25_000_000)  # usual invoice
    buyers = [(x["name"], "", days(x["terms"]), x["paysIn"], a) for x, a in zip(named, amounts)]
    if linked:  # links come out of the part owed by customers the profile does not name
        scale = min(1, rest * .8 / sum(cents for _, cents in linked))
        for buyer, cents in linked:
            buyers.append((buyer["legalName"], buyer["id"], 30, round(pays), int(cents * scale)))
            rest -= int(cents * scale)
    if rest > 0:
        words = SMALL_NAMES.get(business, "Supply,Industries,Works").split(",")
        count = max(1, min(15, round(rest / size)))
        for amount in split(rest, [random.uniform(.5, 1.5) for _ in range(count)]):
            buyers.append((f"{fake.last_name()}-{fake.last_name()} {random.choice(words)}", "", 30, round(pays), amount))

    invoices, number = [], random.randint(1000, 60000)
    for name, buyer_id, terms, pays_in, amount in buyers:
        if amount <= 0:
            continue
        count = max(1, min(12, round(amount / size)))
        for part in split(amount, [random.uniform(.4, 1.6) for _ in range(count)]):
            invoices.append({"customer": name, "customerId": buyer_id, "terms": terms, "cents": part,
                             "age": random.randint(0, max(5, round(pays_in * 1.1)))})
    # some invoices are very late or disputed, more of them when the company is in trouble
    late, share = random.uniform(*LATE[company["status"]]) * owed, 0
    for invoice in sorted(invoices, key=lambda i: (bool(i["customerId"]), random.random())):
        if share + invoice["cents"] <= late * 1.2:
            invoice["age"], share = random.randint(91, 170), share + invoice["cents"]
            invoice["disputed"] = random.random() < .35
    invoices.sort(key=lambda i: -i["age"])
    for invoice in invoices:
        number += random.randint(1, 4)
        invoice["number"] = f"INV-{number}"
        invoice["lines"] = item_lines(company, invoice["cents"])
        missing = invoice["cents"] - sum(l["quantity"] * l["unitCents"] for l in invoice["lines"])
        if missing:
            invoice["lines"].append({"item": "Freight" if missing > 1500 else "Rounding", "quantity": 1, "unitCents": missing})
    return invoices


def borrowing_base(company, invoices):
    """Sample rules: 85% of good invoices plus 50% of stock. Not any real lender's rules."""
    old = sum(i["cents"] for i in invoices if i["age"] > 90)
    disputed = sum(i["cents"] for i in invoices if i.get("disputed") and i["age"] <= 90)
    good, by_customer = 0, {}
    for i in invoices:
        if i["age"] <= 90 and not i.get("disputed"):
            by_customer[i["customer"]] = by_customer.get(i["customer"], 0) + i["cents"]
            good += i["cents"]
    limit = sum(i["cents"] for i in invoices) // 4
    too_big = sum(max(0, cents - limit) for cents in by_customer.values())
    eligible, stock = good - too_big, company["balance"]["stock"] * 100
    line, loans = eligible * 85 // 100 + stock // 2, company["balance"]["bankLoans"] * 100
    return {"allInvoices": good + old + disputed, "over90Days": old, "disputed": disputed, "overOneCustomerLimit": too_big, "eligible": eligible,
            "invoicePart": eligible * 85 // 100, "stockPart": stock // 2, "mostToLend": line, "bankLoansNow": loans, "room": line - loans}


def machines(company):
    cities = [s["city"] for s in company["sites"]] or [company["location"]]
    for m in company["machines"]:
        rows = m["count"] if m["count"] <= 60 else 1  # big groups of small items stay on one row
        values, quick = split(m["valueNow"], [1] * rows), split(m["quickSaleValue"], [1] * rows)
        age = AS_OF.year - m["year"]
        for value, sale in zip(values, quick):
            yield [company["id"], m["name"], m["maker"], m["model"], m["year"], m["count"] if rows == 1 else 1,
                   fake.bothify("TEST-####-????").upper(), random.choice(cities), "good" if age < 6 else "fair" if age < 15 else "worn",
                   AS_OF - timedelta(random.randint(10, 360)), m["newPriceEach"], value, sale, "yes" if m["financed"] else "no"]


def write(name, header, rows, root=ROOT):
    (root / "records").mkdir(exist_ok=True)
    with open(root / "records" / name, "w", newline="", encoding="utf-8") as file:
        out = csv.writer(file, lineterminator="\n")
        out.writerow(header.split(","))
        count = sum(1 for row in rows if out.writerow(row))
    print(f"{name}: {count:,} rows")


def money(cents):
    return f"{cents / 100:.2f}"


def main():
    random.seed(2025), Faker.seed(2025)
    companies = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((ROOT / "companies").glob("*.json"))]
    links = link_companies(companies)
    invoice_rows, line_rows, bills, bases, trade = [], [], {}, [], {}
    for c in companies:
        invoices = make_invoices(c, links)
        for i in invoices:
            sent = AS_OF - timedelta(i["age"])
            due = sent + timedelta(i["terms"])
            status = "disputed" if i.get("disputed") else "late" if due < AS_OF else "not due"
            invoice_rows.append([c["id"], i["number"], i["customer"], i["customerId"], sent, due, i["age"], money(i["cents"]), status])
            line_rows += [[c["id"], i["number"], l["item"], l["quantity"], money(l["unitCents"]), money(l["quantity"] * l["unitCents"])] for l in i["lines"]]
            if i["customerId"]:
                bills.setdefault(i["customerId"], []).append([i["customerId"], i["number"], c["legalName"], c["id"], sent, due, i["age"], money(i["cents"])])
                key = (c["id"], i["customerId"])
                trade[key] = trade.get(key, 0) + i["cents"]
        bases.append([c["id"], *(money(v) for v in borrowing_base(c, invoices).values())])

    bill_rows = []
    for c in companies:  # what each company owes: the linked invoices above, then its own suppliers
        mine = bills.get(c["id"], [])
        left = c["balance"]["owedToSuppliers"] * 100 - sum(round(float(b[-1]) * 100) for b in mine)
        for supplier, amount in zip(c["suppliers"], split(left, [random.uniform(.5, 1.5) for _ in c["suppliers"]])):
            count, terms = random.randint(1, 5), days(supplier["terms"])
            for part in split(amount, [random.uniform(.5, 1.5) for _ in range(count)]):
                age = random.randint(0, terms + {"healthy": 5, "problem": 30, "serious": 70}[c["status"]])
                sent = AS_OF - timedelta(age)
                mine.append([c["id"], fake.bothify("B-#####"), supplier["name"], "", sent, sent + timedelta(terms), age, money(part)])
        bill_rows += sorted(mine, key=lambda b: -b[6])

    write("invoices.csv", INVOICES, invoice_rows)
    write("invoice_lines.csv", LINES, line_rows)
    write("bills.csv", BILLS, bill_rows)
    write("machines.csv", MACHINES,
          (row for c in companies for row in machines(c)))
    write("links.csv", "seller,buyer,owed", ([s, b, money(v)] for (s, b), v in sorted(trade.items())))
    write("borrowing_base.csv", BASE, bases)


if __name__ == "__main__":
    main()
