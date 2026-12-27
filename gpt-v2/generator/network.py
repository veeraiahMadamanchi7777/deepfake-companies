"""Match invoices at an annual contract level, then close the books."""

from collections import defaultdict
import random
from model import TRADES, MONTHS, BLS

# Only remote-capable suppliers can be matched outside the buyer's metro.
REMOTE = {
    "accounts",
    "software",
    "it",
    "design",
    "print",
    "machine",
    "freight",
    "architecture",
}
SUPPORT = {
    "accounts": 0.006,
    "it": 0.009,
    "cleaning": 0.005,
    "design": 0.005,
    "print": 0.003,
    "security": 0.008,
}
# Fraction of the input budget available to each named specialist.
LIMITS = {
    ("bakery", "produce"): 0.08,
    ("farm", "hvac"): 0.06,
    ("hotel", "bakery"): 0.1,
    ("produce", "farm"): 0.17,
    ("landscape", "farm"): 0.12,
    ("fleet", "machine"): 0.1,
    ("laundry", "hvac"): 0.06,
    ("build", "architecture"): 0.08,
}
# Use specific product lines when the client cannot use the entire catalog.
USES = {
    ("grocery", "produce"): "Mixed produce cases",
    ("restaurant", "produce"): "Mixed produce cases",
    ("produce", "farm"): "Salad greens and herbs",
    ("landscape", "farm"): "Vegetable starts",
    ("bakery", "produce"): "Fresh herbs",
    ("hotel", "bakery"): "Breakfast pastries",
    ("grocery", "bakery"): "Sliced loaves",
    ("restaurant", "bakery"): "Sandwich rolls",
    ("print", "design"): "Packaging artwork",
    ("design", "print"): "Product labels",
    ("metal", "machine"): "Fixture plates",
    ("machine", "metal"): "Steel frames",
    ("hvac", "metal"): "Support brackets",
    ("cabinets", "metal"): "Support brackets",
    ("roof", "metal"): "Support brackets",
    ("fleet", "machine"): "Stainless shafts",
    ("farm", "hvac"): "Seasonal tune-ups",
    ("laundry", "hvac"): "Cooling repairs",
    ("childcare", "grocery"): "Prepared snacks",
    ("architecture", "print"): "Presentation printing",
    ("hotel", "laundry"): "Linen rental",
    ("restaurant", "laundry"): "Uniform cleaning",
    ("vet", "laundry"): "Towel service",
    ("dental", "laundry"): "Uniform cleaning",
    ("therapy", "laundry"): "Towel service",
    ("cleaning", "laundry"): "Uniform cleaning",
}


def service(kind, seller, r):
    return USES.get((kind, seller["trade"]), r.choice(seller["products"]))


def match(companies, seed):
    r = random.Random(f"{seed}:network")
    local = defaultdict(list)
    by_trade = defaultdict(list)
    remaining = {}
    for d in companies:
        local[d["trade"], d["location"]].append(d)
        by_trade[d["trade"]].append(d)
        remaining[d["id"]] = d["operations"]["commercialSales"]
    buyers = list(companies)
    r.shuffle(buyers)
    contracts = []
    for buyer in buyers:
        op = buyer["operations"]
        kind = buyer["trade"]
        budget = op["purchases"]
        specific = TRADES[kind]["vendors"].split()
        generic = [a for a in SUPPORT if a not in specific and a != kind]
        r.shuffle(specific)
        for trade in specific + r.sample(generic, min(len(generic), r.randint(2, 4))):
            options = local.get((trade, buyer["location"]))
            if not options and trade in REMOTE:
                options = by_trade[trade]
            if not options or kind == trade:
                continue
            # Sample a small set of bids. Keep revenue for buyers outside this dataset.
            candidates = r.sample(options, min(len(options), 5))
            seller = max(candidates, key=lambda d: remaining[d["id"]])
            if trade in specific:
                cap = LIMITS.get(
                    (kind, trade),
                    (
                        0.55
                        if (kind, trade)
                        in {
                            ("grocery", "produce"),
                            ("restaurant", "produce"),
                            ("hotel", "laundry"),
                        }
                        else 0.23
                    ),
                )
                planned = op["purchases"] * cap * r.uniform(0.36, 0.98)
            else:
                planned = op["sales"] * SUPPORT[trade] * r.uniform(0.4, 1.3)
            # A large buyer can book a substantial fraction of a smaller supplier.
            if trade in specific:
                eligible = [
                    d
                    for d in candidates
                    if remaining[d["id"]] == d["operations"]["commercialSales"]
                    and min(planned, budget * 0.85, remaining[d["id"]] * 0.68)
                    >= 0.31 * d["operations"]["sales"]
                ]
                if eligible:
                    seller = r.choice(eligible)
            revenue = seller["operations"]["sales"]
            limit = min(planned, budget * 0.85, remaining[seller["id"]] * 0.68)
            if (
                trade in specific
                and limit >= 0.31 * revenue
                and remaining[seller["id"]] == seller["operations"]["commercialSales"]
                and r.random() < 0.64
            ):
                amount = round(revenue * r.uniform(0.31, min(0.595, limit / revenue)))
            else:
                amount = int(min(limit, revenue * r.uniform(0.06, 0.24)))
            if amount < 750:
                continue
            remaining[seller["id"]] -= amount
            budget -= amount
            days = r.choice([15, 30, 30, 30, 45, 60])
            lag = max(
                5,
                days
                + r.randint(-5, 9)
                + (r.randint(9, 33) if op["demand"] == "disrupted" else 0),
            )
            outstanding = round(amount * lag / 365)
            contract = dict(
                contractId=f"ct-{len(contracts)+1:08}",
                annualAmount=amount,
                terms=f"{days} days",
                paysIn=lag,
                outstanding=outstanding,
                supplies=service(kind, seller, r),
            )
            seller["customers"].append(
                dict(
                    **contract,
                    companyId=buyer["id"],
                    name=buyer["legalName"],
                    share=round(100 * amount / seller["operations"]["sales"], 4),
                )
            )
            buyer["suppliers"].append(
                dict(**contract, companyId=seller["id"], name=seller["legalName"])
            )
            contracts.append(
                dict(**contract, sellerId=seller["id"], buyerId=buyer["id"])
            )
    return contracts


def close_books(d, seed):
    r = random.Random(f"{seed}:close:{d['id']}")
    op = d["operations"]
    sales = op["sales"]
    inputs = op["purchases"]
    machines = d["machinesValueNow"]
    stock = sum(x["value"] for x in d["stock"])
    outside = op["commercialSales"] - sum(c["annualAmount"] for c in d["customers"])
    retail = sales - op["commercialSales"]
    other = inputs - sum(c["annualAmount"] for c in d["suppliers"])
    ar = sum(c["outstanding"] for c in d["customers"])
    ap = sum(c["outstanding"] for c in d["suppliers"])
    op["externalMarket"] = dict(
        businessSales=outside,
        consumerSales=retail,
        purchases=other,
        receivable=round(outside * r.randint(25, 54) / 365),
        payable=round(other * r.randint(15, 45) / 365),
    )
    ar += op["externalMarket"]["receivable"]
    ap += op["externalMarket"]["payable"]
    debt = 0
    for a in d["machines"]:
        if a["newPriceEach"] >= 7000 and 2025 - a["year"] <= 4 and r.random() < 0.62:
            a["financed"] = True
            debt += round(a["valueNow"] * r.uniform(0.34, 0.69))
    working = max(0, ar + stock - ap)
    line = round(working * r.uniform(0.08, 0.53))
    interest = round((debt + line) * r.uniform(0.062, 0.109))
    fixed = sum(op["expenses"].values())
    profit = sales - inputs - fixed - interest
    margin = profit / sales
    cash = round(
        (fixed - op["expenses"]["depreciation"] + inputs)
        / 365
        * r.uniform(9, 33 if margin < 0 else 78)
    )
    equity = cash + ar + stock + machines - ap - debt - line
    d["balance"] = dict(
        cash=cash,
        owedByCustomers=ar,
        stock=stock,
        machines=machines,
        property=0,
        otherAssets=0,
        owedToSuppliers=ap,
        bankLoans=debt + line,
        otherDebts=0,
        ownersValue=equity,
    )
    op.update(interest=interest, equipmentDebt=debt, workingCapitalDrawn=line)
    d["status"] = (
        "serious"
        if margin < -0.085 or equity < 0
        else "problem" if margin < 0.025 else "healthy"
    )
    years = [
        dict(
            year=2025,
            sales=sales,
            directCosts=inputs,
            otherCosts=fixed + interest,
            profit=profit,
        )
    ]
    for year in [2024, 2023]:
        growth = (
            {"strong": 0.13, "normal": 0.045, "soft": -0.075, "disrupted": -0.18}[
                op["demand"]
            ]
            if year == 2024
            else 0.05
        )
        prev = years[0]
        revenue = round(prev["sales"] / (1 + growth + r.uniform(-0.055, 0.055)))
        direct = round(revenue * (inputs / sales) * r.uniform(0.96, 1.04))
        overhead = round(
            prev["otherCosts"]
            * (0.58 + 0.42 * revenue / prev["sales"])
            / r.uniform(1.01, 1.07)
        )
        years.insert(
            0,
            dict(
                year=year,
                sales=revenue,
                directCosts=direct,
                otherCosts=overhead,
                profit=revenue - direct - overhead,
            ),
        )
    d["years"] = years
    need = max(0, working - line - cash)
    if need > 10000:
        asked = round(0.7 * need / 1000) * 1000
        reason = "Revolving credit against unfinanced inventory and receivables."
    elif machines > 75000 and r.random() < 0.5:
        asset = max(d["machines"], key=lambda m: m["newPriceEach"])
        asked = round(0.75 * asset["newPriceEach"] / 1000) * 1000
        reason = "Fund part of the next purchase of equipment (" + asset["name"] + ")."
    else:
        asked = 0
        reason = "No new financing requested."
    d["loan"] = dict(
        asked=asked,
        why=reason,
        otherLenders=(
            [f"{d['lender']} has ${line+debt:,} outstanding."] if line + debt else []
        ),
    )
    for owner in d["ownerList"]:
        owner["guaranteesLoan"] = bool(asked and owner["sharePercent"] >= 20)


def describe(d):
    t = TRADES[d["trade"]]
    op = d["operations"]
    bal = d["balance"]
    year = d["years"][-1]
    owner = d["ownerList"][0]
    unit = op["unit"]
    staff = d["staff"]
    best = max(op["monthly"], key=lambda m: m["sales"])
    month = MONTHS[best["month"] - 1]
    growth = op["sales"] / d["years"][-2]["sales"] - 1
    peak = best["sales"] / op["sales"]
    d["season"] = (
        f"{month} had the highest billings at ${best['sales']:,}, or {peak:.1%} of the year."
    )
    d["about"] = (
        f"{d['legalName']} operates in {d['location']}. Its {staff['total']} employees handle {', '.join(p.lower() for p in d['products'])}. Sales {'rose' if growth>=0 else 'fell'} {abs(growth):.1%} in 2025."
    )
    d["howWorkFlows"] = [
        f"Plan the next batch of work around the available {unit} capacity.",
        t["checkpoint"].capitalize() + ".",
        f"Track volume by {unit} and compare it with available capacity.",
    ]
    d["history"] = [
        dict(
            year=d["founded"],
            what=owner["name"] + " opened the business in " + d["location"] + ".",
        ),
        dict(year=2024, what=f"Recorded ${d['years'][1]['sales']:,} in sales."),
        dict(year=2025, what=d["season"]),
    ]
    d["risks"] = [
        f"A 5% increase in purchased inputs would cost ${round(.05*op['purchases']):,} at the current volume."
    ]
    if year["profit"] < 0:
        d["risks"].append(
            f"At the current cost mix, the annual loss is ${-year['profit']:,}."
        )
    if d["customers"]:
        top = max(d["customers"], key=lambda c: c["annualAmount"])
        d["risks"].append(
            f"{top['name']} represents {top['share']:.2f}% of annual sales."
        )
    d["lenderNotes"] = [
        f"Pre-tax margin is {year['profit']/op['sales']:.1%}. Net book equity is ${bal['ownersValue']:,}.",
        d["loan"]["why"],
    ]
    answers = [
        (
            "What do you check before signing off?",
            f"We {t['checkpoint']}.",
        ),
        (
            "How busy were you?",
            f"We used {op['utilization']:.1%} of capacity. {d['season']}",
        ),
        (
            "How much goes to the team?",
            f"We paid ${staff['payPerYear']:,} in wages, including working owners, before benefits.",
        ),
    ]
    if d["customers"] and top["share"] >= 30:
        answers.append(
            (
                "How dependent are you on your largest account?",
                f"{top['name']} bought ${top['annualAmount']:,} from us, or {top['share']:.2f}% of sales. We still have ${top['outstanding']:,} open on that account.",
            )
        )
    oldest = max(d["unpaidInvoices"], key=lambda inv: (inv["daysLate"], inv["amount"]))
    if oldest["daysLate"]:
        answers.append(
            (
                "Which bill has been open past its due date the longest?",
                f"{oldest['customerName']} owes ${oldest['amount']:,} on {oldest['id']}. It was due {oldest['due']}, so it is {oldest['daysLate']} days past due at year-end.",
            )
        )
    if d["suppliers"]:
        vendor = max(d["suppliers"], key=lambda c: c["annualAmount"])
        answers.append(
            (
                "What was a recurring purchase?",
                f"We bought ${vendor['annualAmount']:,} of {vendor['supplies'].lower()} from {vendor['name']} on {vendor['terms'].split()[0]}-day terms.",
            )
        )
    if d["status"] != "healthy":
        fixed = sum(op["expenses"].values()) + op["interest"]
        contribution = op["sales"] - op["purchases"]
        threshold = round(fixed / (1 - op["purchases"] / op["sales"]))
        gap = threshold - op["sales"]
        causes = []
        if year["profit"] < 0:
            causes.append(
                f"At {op['utilization']:.1%} capacity, we were ${gap:,} below break-even sales. After purchases, ${contribution:,} remained against ${fixed:,} in overhead, payroll and interest. We lost ${-year['profit']:,}."
            )
        elif year["profit"] / op["sales"] < 0.025:
            causes.append(
                f"We earned only ${year['profit']:,} on ${op['sales']:,} of sales. Payroll alone cost ${staff['payPerYear']:,}. Our {year['profit']/op['sales']:.2%} margin leaves little room for another cost increase."
            )
        else:
            causes.append(
                f"We earned ${year['profit']:,} before tax, but the balance sheet still shows a deficit."
            )
        if bal["ownersValue"] < 0:
            causes.append(
                f"Our liabilities exceed book assets by ${-bal['ownersValue']:,}."
            )
        causes.append(
            f"Customers still owe us ${bal['owedByCustomers']:,}, including ${d['aging']['overdue']:,} past due."
        )
        d["diagnosis"] = " ".join(causes)
        answers.append(("Why is the business under pressure?", d["diagnosis"]))
        d["lenderNotes"].append(d["diagnosis"])
    d["answers"] = [dict(ask=q, answer=a) for q, a in answers]
    d["sources"] = [
        dict(
            title="US Bureau of Labor Statistics, May 2025 OEWS",
            url=BLS,
            usedFor="State or US annual wage percentiles by occupation only.",
        )
    ]
    d["estimates"] = [
        "Fictional 2025 scenario. Operating assumptions, credit scores, licensing prompts and interviews are illustrative.",
        "Annual contracts use estimated collection periods. Unmatched activity is in operations.externalMarket. Inventory is steady and book equity is the residual.",
        "Prior years are backcasts. Profit is before income taxes. Direct costs are purchased inputs. All wages are in other costs.",
    ]
