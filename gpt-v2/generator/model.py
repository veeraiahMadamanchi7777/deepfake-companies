"""Build a single 2025 operating model. All money is USD unless noted."""

from collections import defaultdict
import csv, math, random, re
from pathlib import Path

HERE = Path(__file__).resolve().parent


def table(name, delimiter=","):
    with (HERE / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=delimiter))


TRADES = {r["key"]: r for r in table("trades.psv", "|")}
CITIES = table("locations.csv")
WAGES = {(r["state"], r["soc"]): r for r in table("wages.csv")}
FIRST = "Aaron Adrian Alex Alicia Amanda Amy Ana Andre Andrew Anita Angela Anthony Arjun Ben Beth Brian Carmen Carlos Carol Catherine Chris Claire Daniel Dana David Diego Elena Eli Emily Emma Eric Eva Frances Grace Hannah Henry Ian Isabel James Jasmine Jason Javier Jean Jennifer Jordan Jose Julia Justin Karen Kevin Kimberly Laura Leah Leo Linda Lisa Luis Marcus Maria Mark Mary Maya Michael Mia Michelle Miguel Nathan Nicole Noah Olivia Omar Patrick Paul Peter Priya Rachel Ravi Rebecca Robert Rosa Ryan Sam Sandra Sarah Scott Sean Sophia Stephen Susan Taylor Thomas Victoria Victor William Zoe".split()
LAST = "Adams Allen Anderson Bailey Baker Bell Bennett Brooks Brown Butler Campbell Carter Chang Chen Clark Collins Cooper Cox Cruz Davis Diaz Edwards Evans Fisher Flores Ford Foster Garcia Gomez Gonzalez Graham Green Hall Harris Hayes Hill Jackson James Johnson Jones Kelly Kim King Kumar Lee Lewis Li Long Lopez Martin Martinez Miller Mitchell Moore Morris Murphy Nelson Nguyen Ortiz Park Parker Patel Perez Phillips Price Ramirez Reed Rivera Roberts Robinson Rogers Ross Sanchez Scott Shah Singh Smith Stewart Sullivan Taylor Thomas Thompson Torres Tran Turner Walker Ward Watson White Williams Wilson Wood Wright Young Zhang".split()
NOUNS = "Aspen Barton Birch Brook Canyon Cedar Chestnut Clear Copper Cypress Elm Fair Fox Grand Green Harbor Hawthorn Hickory Highland Iron Lake Laurel Lincoln Maple Mill North Oak Park Pine Red River Silver South Spring Stone Summit Valley Walnut West Willow Wind".split()
PLACES = "Bend Bridge Brook Creek Crossing Dale Falls Field Glen Grove Heights Hill Hollow Lake Landing Meadow Mills Oaks Park Point Ridge River Rock Run Springs Square Station Terrace Trail Valley View Woods".split()
NEIGHBORHOODS = [
    "Northside",
    "West End",
    "Southside",
    "Midtown",
    "Uptown",
    "East Side",
    "Central",
    "Downtown",
    "Westside",
    "Old Town",
]
PEAKS = {
    "steady": [],
    "spring": [3, 4, 5, 6],
    "summer": [5, 6, 7, 8],
    "tax": [2, 3, 4, 9, 10],
    "holiday": [10, 11, 12],
    "school": [1, 2, 3, 4, 5, 9, 10, 11, 12],
}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
LICENSED = {"dental", "vet", "therapy", "architecture", "accounts"}
OFFICE = {"accounts", "it", "software", "architecture", "design"}
SITE = {
    "hotel": "Hotel",
    "restaurant": "Dining room and kitchen",
    "childcare": "Classrooms",
    "farm": "Greenhouse",
    "grocery": "Store",
    "dental": "Dental office",
    "therapy": "Clinic",
    "vet": "Clinic",
    "freight": "Truck terminal",
    "courier": "Dispatch center",
}
SECTORS = {
    "11": "Agriculture",
    "23": "Construction",
    "31": "Manufacturing",
    "32": "Manufacturing",
    "33": "Manufacturing",
    "42": "Wholesale",
    "44": "Retail",
    "48": "Transportation",
    "49": "Transportation",
    "54": "Professional services",
    "56": "Business support",
    "62": "Health and social care",
    "72": "Lodging and food",
    "81": "Repair and personal services",
}
BLS = "https://www.bls.gov/oes/tables.htm"


def split(total, weights):
    """Allocate whole units by cumulative rounding, including the residual."""
    result = []
    cumulative = previous = 0
    denom = sum(weights)
    for weight in weights:
        cumulative += weight
        amount = round(total * cumulative / denom)
        result.append(amount - previous)
        previous = amount
    return result


def pay_band(state, code):
    row = WAGES.get((state, code), WAGES["US", code])
    mid = int(row["median"])
    return row, int(row["p25"] or mid * 0.82), mid, int(row["p75"] or mid * 1.25)


def workforce(r, t, loc, key, founded):
    # A bounded log-normal distribution favors small employers.
    n = max(6, min(int(t["maxStaff"]), round(r.lognormvariate(2.95, 0.69))))
    if t["key"] == "hotel":
        n = max(n, 16)  # Round-the-clock front desk coverage
    lead, support = t["roles"].split()
    professional = t["key"] in LICENSED
    admin = int(n >= 12) + int(n >= 28) + int(n >= 52)
    active = n - admin - int(not professional)
    primary = max(1, min(active - 1, round(active * int(t["leadPct"]) / 100)))
    codes = (
        ([] if professional else ["11-1021"])
        + [lead] * primary
        + [support] * (active - primary)
        + ["43-6014", "43-3031", "43-4171"][:admin]
    )
    locality = r.uniform(0.96, 1.055)
    staff = []
    people = set()
    payroll = defaultdict(list)
    for i, code in enumerate(codes):
        band, low, mid, high = pay_band(loc["state"], code)
        senior = i == 0 or (i == 1 and n >= 14)
        tenure = 2025 - founded if not i else r.randint(1, min(2025 - founded, 18))
        experience = tenure + r.randint(5 if senior else 0, 14)
        start = 26 if professional and code == lead else 18
        age = experience + start + r.randint(0, 7)
        dob = f"{2025-age}-{r.randint(1,12):02}-{r.randint(1,28):02}"
        while True:
            name = r.choice(FIRST) + " " + r.choice(LAST)
            if name not in people:
                break
        people.add(name)
        target = (
            mid + (high - mid) * 0.62
            if senior
            else low + (mid - low) * min(1.5, experience / 12)
        )
        pay = (
            round(
                r.triangular(low * 0.95, high * 1.08, min(target, high))
                * locality
                / 100
            )
            * 100
        )
        # Scenario hiring floors for a full-time position, independent of tipped pay.
        pay = max(pay, int(loc["hiringFloor"]) + r.randint(0, 15) * 100)
        title = band["title"]
        if i == 0 and not professional:
            title = "General manager"
        boss = (
            None
            if not i
            else (staff[1]["id"] if n >= 14 and 1 < i < n - admin else staff[0]["id"])
        )
        staff.append(
            dict(
                id=f"{key}-e{i+1:03}",
                name=name,
                job=title,
                soc=code,
                annualPay=pay,
                yearsHere=tenure,
                experience=experience,
                managerId=boss,
                siteId=key + "-site",
                wageArea=band["state"],
                dateOfBirth=dob,
            )
        )
        payroll[title].append(pay)
    jobs = [
        dict(
            job=j,
            people=len(p),
            averagePay=round(sum(p) / len(p)),
            lowPay=min(p),
            highPay=max(p),
            totalPay=sum(p),
        )
        for j, p in payroll.items()
    ]
    owners = []
    share = r.choice([51, 55, 60, 65, 70, 75, 80]) if r.random() < 0.39 else 100
    for person, pct in zip(staff, [share, 100 - share]):
        if not pct:
            continue
        owners.append(
            dict(
                employeeId=person["id"],
                name=person["name"],
                dateOfBirth=person["dateOfBirth"],
                job=person["job"],
                sharePercent=pct,
                homeCity=loc["city"] + ", " + loc["state"],
                yearsInIndustry=person["experience"],
                background=f"Joined in {2025-person['yearsHere']} and holds a {pct}% interest.",
                personalCreditScore=r.randint(625, 825),
                guaranteesLoan=pct >= 20,
            )
        )
    for person in staff:
        del person["dateOfBirth"]
    return (
        dict(
            total=n,
            employees=staff,
            jobs=jobs,
            payPerYear=sum(x["annualPay"] for x in staff),
            note="Full-year, full-time wage equivalents, including working owners. Benefits are separate.",
        ),
        owners,
        primary,
    )


MAILBOXES = ["office", "info", "hello", "contact", "sales"]


class Registry:
    def __init__(self, seed):
        self.names = set()
        self.domains = set()
        self.phones = {}
        r = random.Random(seed)
        for loc in CITIES:
            pool = [
                f"({area}) 555-01{i:02}"
                for area in loc["areaCodes"].split()
                for i in range(100)
            ]
            r.shuffle(pool)
            self.phones[loc["city"]] = pool
        self.offset = r.randrange(10000000)

    def identity(self, r, number, loc, t, owners):
        owner = owners[0]["name"].split()[-1]
        for attempt in range(500):
            a = r.choice(NOUNS)
            b = r.choice(PLACES)
            if a == b:
                continue
            prefix = r.choice(
                [
                    owner,
                    (
                        owner + " & " + owners[-1]["name"].split()[-1]
                        if len(owners) > 1
                        else owner + " Family"
                    ),
                    loc["city"],
                    r.choice(NEIGHBORHOODS),
                    *([a + " " + b] * 5),
                ]
            )
            if " & " in prefix and len(set(prefix.split(" & "))) < 2:
                continue
            if attempt > 50:
                prefix = r.choice(LAST) + " & " + r.choice(LAST)
                if len(set(prefix.split(" & "))) < 2:
                    continue
            base = prefix + " " + t["suffix"]
            domain = re.sub("[^a-z0-9]", "", base.lower())
            if base not in self.names and domain not in self.domains:
                break
        else:
            raise ValueError("Name pool exhausted. Use more trades or fewer companies.")
        self.names.add(base)
        self.domains.add(domain)
        # The city makes it unlikely that a real business uses the same web address
        place = loc["state"] if loc["city"].lower() in base.lower() else loc["city"]
        domain += re.sub("[^a-z0-9]", "", place.lower()) + ".com"
        pool = self.phones[loc["city"]]
        return dict(
            legalName=base + r.choice([", LLC", ", LLC", ", Inc."]),
            website="www." + domain,
            email=MAILBOXES[number % len(MAILBOXES)] + "@" + domain,
            phone=pool.pop() if pool else None,
            taxId=f"00-{(self.offset+number*7919)%10000000:07d}",
        )


def equipment(r, t, staff, primary, founded, key):
    specs = [
        (
            t["asset"],
            int(t["price"]),
            math.ceil(primary / int(t["leadsPerAsset"])),
            int(t["life"]),
            t["checkpoint"],
        )
    ]
    if t["key"] in OFFICE:
        specs[0] = (
            t["asset"],
            int(t["price"]),
            staff["total"],
            int(t["life"]),
            "Client work and administration",
        )
    else:
        specs.append(
            (
                "Office computer",
                1600,
                max(1, staff["total"] // 10),
                4,
                "Billing and scheduling",
            )
        )
    if t["key"] in {"metal", "machine", "produce", "cabinets", "bakery", "print"}:
        specs.append(
            (
                "Electric forklift",
                38500,
                math.ceil(staff["total"] / 30),
                9,
                "Receive and move stock",
            )
        )
    if t["key"] == "dental":
        specs[0] = (t["asset"], int(t["price"]), primary * 2, 10, "Patient treatment")
    if t["key"] == "hotel":
        specs.append(
            (
                "Guest room furnishings",
                8800,
                primary * 10,
                9,
                "Furnish all rentable rooms",
            )
        )
    if t["key"] == "restaurant":
        specs.append(
            (
                "Walk-in cooler",
                17500,
                math.ceil(primary / 8),
                12,
                "Chilled food storage",
            )
        )
    if t["key"] == "vet":
        specs.append(
            ("Exam room equipment", 12000, primary * 2, 8, "Outpatient examinations")
        )
    assets = []
    for label, price, count, life, use in specs:
        if len(assets) == 0 and t["key"] not in OFFICE | {"dental"}:
            use = "Support " + t["industry"].lower()
        # Stagger replacements across age cohorts.
        groups = min(3, count, life, 2025 - founded)
        for age, qty in zip(
            r.sample(range(1, min(life, 2025 - founded) + 1), groups),
            split(count, [1] * groups),
        ):
            cost = round(price * r.uniform(0.88, 1.12) / 50) * 50
            value = round(qty * cost * (1 - 0.9 * age / life))
            assets.append(
                dict(
                    id=f"{key}-a{len(assets)+1}",
                    siteId=key + "-site",
                    name=label,
                    maker="Unspecified",
                    model="Standard commercial grade",
                    year=2025 - age,
                    count=qty,
                    newPriceEach=cost,
                    valueNow=value,
                    quickSaleValue=round(value * r.uniform(0.48, 0.72)),
                    financed=False,
                    use=use,
                    usefulLife=life,
                    annualDepreciation=round(0.9 * qty * cost / life),
                )
            )
    for a in assets:
        a["responsibleEmployeeId"] = staff["employees"][
            0 if a["name"] == "Office computer" else 1
        ]["id"]
    return assets


def operations(r, t, loc, primary, staff, assets, key):
    kind = t["key"]
    n = staff["total"]
    space = round(n * int(t["spacePerStaff"]) * r.uniform(0.91, 1.12) / 10) * 10
    rate = float(loc["rentPerFoot"]) * (
        0.16 if kind == "farm" else 0.55 if int(t["spacePerStaff"]) >= 500 else 1
    )
    rent = round(rate * space / 12)
    site = dict(
        id=key + "-site",
        city=loc["city"] + ", " + loc["state"],
        use=SITE.get(kind, "Office" if kind in OFFICE else "Operations and storage"),
        squareFeet=space,
        owned=False,
        value=None,
        rentPerMonth=rent,
        shifts=3 if kind == "hotel" else 2 if kind in {"restaurant", "grocery"} else 1,
        details="Leased facility including administrative space.",
    )
    wage = staff["payPerYear"]
    expense = {
        "basePay": wage,
        "benefitsAndPayrollTaxes": round(wage * r.uniform(0.17, 0.31)),
        "rent": rent * 12,
        "depreciation": sum(a["annualDepreciation"] for a in assets),
        "utilitiesInsuranceAdmin": round(wage * r.uniform(0.11, 0.26)),
    }
    annual = sum(expense.values())
    fraction = int(t["inputPct"]) / 100
    capacity = primary * int(t["annualUnitsPerLead"])
    normal = 0.80
    if kind == "hotel":
        site["rooms"] = primary * 10
        capacity = 365 * site["rooms"]
        normal = 0.69
    if kind == "childcare":
        site["seats"] = primary * 13
        capacity = 12 * site["seats"]
        normal = 0.86
    # Cost-plus quote at normal load. Demand, pricing and input shocks vary independently.
    target = r.uniform(0.055, 0.16)
    price = max(
        1,
        round(
            annual
            / (capacity * normal * (1 - fraction) * (1 - target))
            * 100
            * r.uniform(0.95, 1.06)
        ),
    )
    shock = r.choices(["strong", "normal", "soft", "disrupted"], [22, 58, 15, 5])[0]
    utilization = (
        normal
        * dict(strong=1.12, normal=1, soft=0.85, disrupted=0.71)[shock]
        * r.uniform(0.96, 1.035)
    )
    peaks = PEAKS[t["season"]]
    weights = [
        (1.23 if i + 1 in peaks else 1) * r.uniform(0.95, 1.05) for i in range(12)
    ]
    units = split(round(capacity * utilization), weights)
    # Constrain actual monthly output to the available capacity.
    ceilings = split(
        capacity,
        (
            [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
            if kind == "hotel"
            else [1] * 12
        ),
    )
    units = [min(q, c) for q, c in zip(units, ceilings)]
    monthly = [
        dict(month=i + 1, capacity=c, units=q, sales=(q * price + 50) // 100)
        for i, (c, q) in enumerate(zip(ceilings, units))
    ]
    sales = sum(m["sales"] for m in monthly)
    inputs = round(sales * fraction * r.uniform(0.95, 1.055))
    op = dict(
        unit=t["unit"],
        priceCents=price,
        annualCapacity=capacity,
        unitsSold=sum(units),
        utilization=round(sum(units) / capacity, 4),
        demand=shock,
        monthly=monthly,
        expenses=expense,
        purchases=inputs,
        commercialSales=round(sales * int(t["businessPct"]) / 100),
    )
    return site, op, sales


def make_company(seed, number, kind, loc, registry):
    r = random.Random(f"{seed}:profile:{number}")
    t = TRADES[kind]
    key = f"co-{number:07}"
    city = loc["city"] + ", " + loc["state"]
    founded = r.randint(1992, 2021)
    staff, owners, primary = workforce(r, t, loc, key, founded)
    identity = registry.identity(r, number, loc, t, owners)
    assets = equipment(r, t, staff, primary, founded, key)
    site, op, sales = operations(r, t, loc, primary, staff, assets, key)
    inventory = round(op["purchases"] * int(t["stockDays"]) / 365)
    stock = (
        [
            dict(
                what=(
                    "Operating supplies"
                    if kind
                    in {
                        "restaurant",
                        "hotel",
                        "cleaning",
                        "therapy",
                        "dental",
                        "vet",
                        "childcare",
                        "laundry",
                    }
                    else "Materials and merchandise"
                ),
                value=inventory,
            )
        ]
        if inventory
        else []
    )
    product = t["products"].split(";")
    r.shuffle(product)
    leaders = [
        {k: e[k] for k in ["name", "job", "yearsHere"]} | {"employeeId": e["id"]}
        for e in staff["employees"][
            : 2 if staff["total"] >= 14 or len(owners) > 1 else 1
        ]
    ]
    lender = r.choice(
        [
            "Union Valley Bank",
            "Pine County Bank",
            "Heritage Commercial Bank",
            "Westfield Business Credit",
        ]
    )
    zip_codes = loc["zipCodes"].split()
    d = dict(
        **identity,
        id=key,
        synthetic=True,
        naics=t["naics"],
        trade=kind,
        sector=SECTORS[t["naics"][:2]],
        industry=t["industry"],
        location=city,
        address=f"{r.randint(100,9800)} {r.choice(NOUNS)} {r.choice(['Drive','Avenue','Street','Road'])}, {city} {zip_codes[number % len(zip_codes)]}",
        founded=founded,
        products=product,
        staff=staff,
        owners=", ".join(f"{o['name']} ({o['sharePercent']}%)" for o in owners),
        ownerList=owners,
        leaders=leaders,
        sites=[site],
        stock=stock,
        machines=assets,
        machinesValueNow=sum(a["valueNow"] for a in assets),
        operations=op,
        software=t["software"],
        yearEnd="December 31",
        permits=[t["permit"]],
        insurance=[
            "General liability",
            "Workers compensation",
            (
                "Professional liability"
                if kind in OFFICE | LICENSED
                else "Commercial property"
            ),
        ],
        customers=[],
        suppliers=[],
        lender=lender,
    )
    d["operations"]["sales"] = sales
    return d
