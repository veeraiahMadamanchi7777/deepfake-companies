"""Open trade receivables at 31 December 2025. Consumer transactions settle at sale."""

from datetime import date, timedelta
from collections import defaultdict
import random
from model import split, NOUNS, PLACES
from network import describe

AS_OF = date(2025, 12, 31)
OUTSIDE = {
    "restaurant": "Events",
    "hotel": "Travel",
    "dental": "Benefits",
    "therapy": "Benefits",
    "vet": "Animal Rescue",
    "childcare": "Family Services",
    "grocery": "Catering",
    "auto": "Delivery",
    "farm": "Produce",
    "machine": "Manufacturing",
    "metal": "Construction",
    "produce": "Foods",
    "bakery": "Markets",
    "freight": "Distribution",
    "fleet": "Logistics",
    "cabinets": "Builders",
    "laundry": "Hospitality",
    "roof": "Properties",
    "architecture": "Development",
    "landscape": "Properties",
}


def outside_accounts(d, r):
    market = d["operations"]["externalMarket"]
    total = market["businessSales"]
    if not total:
        return
    n = min(total, r.randint(6, 13))
    weights = [r.uniform(0.7, 1.25) for _ in range(n)]
    sales = split(total, weights)
    dues = split(market["receivable"], sales)
    names = {a["name"] for a in d["customers"]}
    for i, (revenue, due) in enumerate(zip(sales, dues)):
        if not revenue:
            continue
        while True:
            prefix = r.choice(NOUNS)
            suffix = r.choice(PLACES)
            label = OUTSIDE.get(
                d["trade"], r.choice(["Enterprises", "Holdings", "Group", "Services"])
            )
            name = f"{prefix} {suffix} {label} LLC"
            if name not in names and prefix != suffix:
                break
        names.add(name)
        d["customers"].append(
            dict(
                companyId=f"ext-{d['id']}-{i+1}",
                external=True,
                name=name,
                annualAmount=revenue,
                share=round(100 * revenue / d["operations"]["sales"], 4),
                terms=r.choice(["15 days", "30 days", "30 days", "45 days"]),
                paysIn=round(due * 365 / revenue),
                outstanding=due,
                supplies=r.choice(d["products"]),
                contractId=None,
            )
        )


def issue_all(companies, seed):
    by_id = {d["id"]: d for d in companies}
    for d in companies:
        d.update(asOf=AS_OF.isoformat(), unpaidInvoices=[], payableInvoiceIds=[])
    for d in companies:
        r = random.Random(f"{seed}:invoices:{d['id']}")
        outside_accounts(d, r)
        buckets = dict(current=0, late1to30=0, late31to60=0, late61plus=0)
        invoices = d["unpaidInvoices"]
        monthly = {m["month"]: m["sales"] for m in d["operations"]["monthly"]}
        for c in d["customers"]:
            c.setdefault("external", False)
            net = int(c["terms"].split()[0])
            late_share = min(
                0.88, max(0, 1 - net / max(1, c["paysIn"]) + r.uniform(-0.06, 0.1))
            )
            if r.random() < 0.075:
                late_share = r.uniform(0.5, 0.85)
            chunks = split(c["outstanding"], [late_share, 1 - late_share])
            for late, part in zip([True, False], chunks):
                if not part:
                    continue
                delay = r.choices(
                    [r.randint(1, 30), r.randint(31, 60), r.randint(61, 95)],
                    [70, 21, 9],
                )[0]
                age = net + delay if late else r.randint(0, net)
                while part:
                    issued = AS_OF - timedelta(days=age)
                    while not monthly[issued.month]:
                        issued = issued.replace(day=1) - timedelta(days=1)
                    amount = min(part, monthly[issued.month])
                    monthly[issued.month] -= amount
                    part -= amount
                    due = issued + timedelta(days=net)
                    days = max(0, (AS_OF - due).days)
                    bucket = (
                        "current"
                        if not days
                        else (
                            "late1to30"
                            if days <= 30
                            else "late31to60" if days <= 60 else "late61plus"
                        )
                    )
                    buckets[bucket] += amount
                    uid = f"{d['id']}-inv-{len(invoices)+1:04}"
                    invoices.append(
                        dict(
                            id=uid,
                            sellerId=d["id"],
                            customerId=c["companyId"],
                            customerName=c["name"],
                            external=c["external"],
                            contractId=c["contractId"],
                            issued=issued.isoformat(),
                            due=due.isoformat(),
                            amount=amount,
                            daysLate=days,
                            description=c["supplies"],
                        )
                    )
                    if not c["external"]:
                        by_id[c["companyId"]]["payableInvoiceIds"].append(uid)
        d["aging"] = dict(
            **buckets,
            overdue=sum(buckets.values()) - buckets["current"],
            total=sum(buckets.values()),
        )
        describe(d)
