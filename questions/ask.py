"""Ask a made-up company questions. Standard library only; every answer comes from the company's own file.

python questions/ask.py abrego-garage-doors                          all questions
python questions/ask.py abrego-garage-doors --question "your email"  one question
python questions/ask.py --all                                        write questions/results.csv
"""
import argparse, csv, json, math, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
UNKNOWN = "We don't have that written down."
ANSWERS = {}  # question id -> function(company) returning a sentence, or None


def answer(*ids):
    def add(fn):
        for i in ids:
            ANSWERS[i] = fn
        return fn
    return add


# ---------- small helpers ----------

def money(n):
    return f"-${-round(n):,}" if n < 0 else f"${round(n):,}"


def join(items):
    """'a, b and c', using semicolons when the items have commas of their own."""
    items = [str(i).strip() for i in items]
    if len(items) < 2:
        return "".join(items)
    if any("," in i or " and " in i for i in items):
        return "; ".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def sentence(text):
    text = text.strip()
    return text if text.endswith((".", "!", "?", '."')) else text + "."


def profit_words(n):
    return f"a loss of {money(-n)}" if n < 0 else f"a profit of {money(n)}"


def said(c, asks, skip=r"$^"):
    """An answer the company already gave to a matching question. Skips ones that talk to a lender."""
    for a in c["answers"]:
        if re.search(asks, a["ask"], re.I) and not re.search(skip, a["ask"], re.I):
            if not re.search(r"\bloan\b|\blender\b|you asked|because you|you may|your (bank|money)", a["answer"], re.I):
                # a leading yes or no belonged to the original wording, which may have asked the opposite
                text = re.sub(r"^(Yes\.|Yes,|No\.)\s+", "", a["answer"])
                return text[:1].upper() + text[1:]


def mentions(texts, words):
    """Sentences from the given texts that mention the words."""
    found = [s for t in texts for s in re.split(r"(?<=[.!?])\s+", t) if re.search(words, s, re.I)]
    return " ".join(dict.fromkeys(sentence(s) for s in found[:3])) or None


def full_month(text):
    for short, full in zip("Jan Feb Mar Apr Jun Jul Aug Sep Oct Nov Dec".split(),
                           "January February March April June July August September October November December".split()):
        text = re.sub(rf"^{short}\b(?= had)", full, text)
    return text


def history(c):
    return [{"year": h["year"], "what": full_month(h["what"])} for h in sorted(c["history"], key=lambda h: h["year"])]


def latest(c):
    return max(c["years"], key=lambda y: y["year"])


def last_year(c):
    return latest(c)["year"]


def employees(c):
    return c["staff"].get("employees", [])


def named_person(c, job_words):
    """People whose job title matches, taken from the leaders first and then from the payroll."""
    for group in (c["leaders"], employees(c)):
        found = [p for p in group if re.search(job_words, p["job"], re.I)]
        if found:
            return found[:3]
    return []


# ---------- contact ----------

@answer("email")
def _(c): return f"Our email is {c['email']}."

@answer("phone")
def _(c): return f"Our phone number is {c['phone']}."

@answer("website")
def _(c): return f"Our website is {c['website']}."

@answer("address")
def _(c): return f"You can find us at {c['address']}."

@answer("city")
def _(c): return f"We are based in {c['location']}."

@answer("contact_all")
def _(c): return f"Call us on {c['phone']}, email {c['email']}, or visit us at {c['address']}."

@answer("hours", "social")
def _(c): return None

@answer("languages")
def _(c): return mentions(c["howWorkFlows"] + [c["staff"]["note"]], r"\b(Spanish|Vietnamese|Portuguese|Polish|Mandarin|languages?)\b")


# ---------- story ----------

@answer("story")
def _(c):
    steps = " ".join(f"In {h['year']}: {sentence(h['what'])}" for h in history(c))
    return f"We started in {c['founded']}. {steps}"

@answer("founded")
def _(c): return f"We were founded in {c['founded']}."

@answer("start")
def _(c):
    told = said(c, r"how did (you|it|this|the company|your family)\b.*(start|begin|get into|get started)")
    if told:
        return told
    first = history(c)[0]
    return f"It began in {first['year']}: {sentence(first['what'])}" if first["year"] == c["founded"] else None

@answer("milestones")
def _(c): return "The big moments for us: " + join(f"{h['year']}, {h['what'].rstrip('.')}" for h in history(c)) + "."

@answer("recent")
def _(c):
    h = history(c)[-1]
    return f"The latest entry in our history is from {h['year']}: {sentence(h['what'])}"

@answer("this_year")
def _(c): return said(c, r"how is (this year|2026)")

@answer("why_name")
def _(c): return f"Our legal name is {c['legalName'].rstrip('.')}."

@answer("tax_id")
def _(c): return f"Our tax number is {c['taxId']}."


# ---------- what we do ----------

@answer("what")
def _(c):
    about, name = c["about"], c["legalName"]
    if about.startswith(name + " operates"):  # the gpt-v2 profiles
        about = about.replace(name + " operates", "We operate").replace(" Its ", " Our ")
        return f"We are in {c['industry'].lower() if not c['industry'].startswith('IT') else c['industry']}. {about}"
    return f"Here is who we are. {about}"

@answer("industry")
def _(c): return f"Our line of business is {c['industry'] if c['industry'].startswith('IT') else c['industry'].lower()}."

@answer("how_work")
def _(c): return "This is how our work goes. " + " ".join(sentence(s) for s in c["howWorkFlows"])

@answer("season")
def _(c):
    text = full_month(c["season"])
    if text != c["season"]:
        text = f"In {last_year(c)}, {text}"
    return sentence(text)

@answer("quality")
def _(c): return said(c, r"quality|scrap rate|check before signing", r"scrap (worth|cost|come|price)|plain words")

@answer("busy")
def _(c):
    op = c.get("operations")
    if op:
        return f"In {last_year(c)} we used {op['utilization']:.1%} of our capacity, and demand was {op['demand']}."
    return said(c, r"how (busy|full)")

@answer("competition")
def _(c): return said(c, r"who (are|do|is|competes)\b.*compet|is there competition")


# ---------- products ----------

@answer("products")
def _(c): return "What we offer: " + "; ".join(c["products"]) + "."

@answer("prices")
def _(c):
    told = said(c, r"^what do you charge|what are your prices|what do your (products|services) cost|how do you price")
    op = c.get("operations")
    if told or not op:
        return told
    return f"On average we get {'$%.2f' % (op['priceCents'] / 100)} per {op['unit']}."

@answer("best")
def _(c): return said(c, r"makes (the )?(most )?money|most profitable|best (product|work)|what still makes money")

@answer("warranty")
def _(c): return said(c, r"warranty", r"guarantee the loan")

@answer("volume")
def _(c):
    op = c.get("operations")
    return op and f"In {last_year(c)} we sold {op['unitsSold']:,} units, counted as one {op['unit']} each, out of a capacity of {op['annualCapacity']:,}."


# ---------- owners ----------

def biggest_first(c):
    return sorted(c["ownerList"], key=lambda o: -o["sharePercent"])

@answer("owners")
def _(c): return "The company is owned by " + join(o["name"] for o in biggest_first(c)) + "."

@answer("shares")
def _(c): return "Ownership is split like this: " + join(f"{o['name']} {o['sharePercent']:g}%" for o in biggest_first(c)) + "."

@answer("owner_count")
def _(c):
    n = len(c["ownerList"])
    return "We have one owner." if n == 1 else f"We have {n} owners."

@answer("main_owner")
def _(c):
    top = biggest_first(c)
    tied = [o for o in top if o["sharePercent"] == top[0]["sharePercent"]]
    if len(tied) > 1:
        return f"No single one: {join(o['name'] for o in tied)} each hold {top[0]['sharePercent']:g}%."
    return f"{top[0]['name']} holds the largest share, {top[0]['sharePercent']:g}%."

@answer("owner_background")
def _(c): return " ".join(f"{o['name']}: {sentence(o['background'])}" for o in biggest_first(c)[:4])

@answer("owner_years")
def _(c): return "Years in this line of work: " + join(f"{o['name']} {o['yearsInIndustry']}" for o in biggest_first(c)) + "."

@answer("owner_age")
def _(c):
    people = [f"{o['name']}, {2025 - int(o['dateOfBirth'][:4])} (born {o['dateOfBirth']})" for o in c["ownerList"]]
    return "Ages at the end of 2025: " + "; ".join(people) + "."

@answer("owner_home")
def _(c): return "Home towns of our owners: " + join(f"{o['name']}, {o['homeCity']}" for o in biggest_first(c)) + "."

@answer("succession")
def _(c): return said(c, r"who takes over|when (will|do) you retire|when you retire|take over\?|about retirement", r"biggest customer")


# ---------- managers ----------

@answer("boss")
def _(c):
    p = c["leaders"][0]
    return f"{p['name']} runs the company, as {p['job']}."

@answer("managers")
def _(c): return "Our leaders are " + join(f"{p['name']} ({p['job']})" for p in c["leaders"]) + "."

def who(words):
    def find(c):
        people = named_person(c, words)
        return people and "That would be " + join(f"{p['name']} ({p['job']})" for p in people) + "." or None
    return find

ANSWERS["office"] = who(r"^(?!Secretaries).*(\boffice\b|administrator)")
ANSWERS["operations"] = who(r"operations|production|plant (manager|super)|shop (manager|foreman|super)|foreman")
ANSWERS["sales_person"] = who(r"\bsales\b|estimat")
ANSWERS["books"] = who(r"book ?keep|account|financ|controller")

@answer("manager_years")
def _(c):
    group = c["leaders"] + employees(c)
    top = max(p["yearsHere"] for p in group)
    names = dict.fromkeys(p["name"] for p in group if p["yearsHere"] == top)
    return f"The longest here: {join(names)}, {top} years."


# ---------- people and pay ----------

@answer("headcount")
def _(c): return f"{c['staff']['total']:,} people work here."

@answer("jobs")
def _(c):
    jobs = sorted(c["staff"]["jobs"], key=lambda j: -j["people"])
    return "Our jobs, with the number of people in each: " + join(f"{j['job']} ({j['people']})" for j in jobs) + "."

@answer("payroll")
def _(c): return f"We pay {money(c['staff']['payPerYear'])} a year in wages."

@answer("average_pay")
def _(c): return f"Across everyone, pay averages about {money(c['staff']['payPerYear'] / c['staff']['total'])} a year."

@answer("top_pay")
def _(c):
    j = max(c["staff"]["jobs"], key=lambda j: j["highPay"])
    return f"Our highest pay is {money(j['highPay'])} a year, in the job of {j['job']}."

@answer("low_pay")
def _(c):
    j = min(c["staff"]["jobs"], key=lambda j: j["lowPay"])
    return f"Our lowest pay is {money(j['lowPay'])} a year, in the job of {j['job']}."

@answer("benefits")
def _(c):
    cost = c.get("operations", {}).get("expenses", {}).get("benefitsAndPayrollTaxes")
    if cost:  # the gpt-v2 profiles give only the total
        return f"Benefits and payroll taxes cost us {money(cost)} a year. We don't have the list of benefits written down."
    return mentions([c["staff"]["note"]], r"health|401|pension|retirement|\bbonus|vacation|paid (time|leave)|benefit")

@answer("hiring")
def _(c): return said(c, r"find (and keep )?(workers|people)|hard to hire|is hiring|hiring hard|keep (people|workers)")

@answer("safety")
def _(c): return said(c, r"(anyone|anybody)\b.*(hurt|injur)|been hurt|hurt (anyone|anybody)|accident|safety|injur",
                r"what if|cover injur|lease|hurt you")

@answer("union")
def _(c):
    says = (r"\b(no|not a|non-) ?union\b|unionized|union (shop|contract|members|agreement|carpenters)|(in|joined|belong to|against) a union"
            r"|union represents|(staff|workers) are union\b|under a union")
    return mentions([c["staff"]["note"]], says) or mentions([a["answer"] for a in c["answers"]], says)


# ---------- places ----------

@answer("sites")
def _(c):
    return " ".join(f"{s['use']} in {s['city']}: {sentence(s['details'])}" for s in c["sites"])

def place(s):
    return f"{s['use']} in {s['city']}"

@answer("owned")
def _(c):
    mine = [place(s) for s in c["sites"] if s["owned"]]
    let = [place(s) for s in c["sites"] if not s["owned"]]
    return " ".join(f"{label}: {join(found)}." for label, found in (("We own", mine), ("We rent", let)) if found)

@answer("rent")
def _(c):
    rented = [s for s in c["sites"] if s["rentPerMonth"]]
    if not rented:
        return "We pay no rent; we own our places." if all(s["owned"] for s in c["sites"]) else None
    return "Rent each month: " + join(f"{money(s['rentPerMonth'])} for {place(s)}" for s in rented) + "."

@answer("size")
def _(c):
    sizes = [s for s in c["sites"] if s["squareFeet"]]
    return sizes and "Our space: " + join(f"{place(s)}: {s['squareFeet']:,} square feet" for s in sizes) + "." or None

@answer("building_value")
def _(c):
    owned = [s for s in c["sites"] if s["owned"] and s["value"]]
    if owned:
        return "Property we own: " + join(f"{s['use']} in {s['city']}, worth about {money(s['value'])}" for s in owned) + "."
    return "We don't own any property." if not any(s["owned"] for s in c["sites"]) and not c["balance"]["property"] else None

@answer("shifts")
def _(c):
    return "Shifts a day: " + join(f"{place(s)}: {s['shifts']}" for s in c["sites"]) + "." if all(s["shifts"] for s in c["sites"]) else None


# ---------- machines ----------

def machine(m):
    maker = "" if m["maker"] == "Unspecified" else f"{m['maker']} {m['model']}, "
    count = f"{m['count']} of them, " if m["count"] > 1 else ""
    return f"{m['name']} ({maker}{count}{m['year']})"

@answer("machines")
def _(c): return "We have: " + "; ".join(machine(m) for m in c["machines"]) + "." if c["machines"] else None

@answer("machine_value")
def _(c): return f"Our machines and vehicles are worth about {money(c['machinesValueNow'])} today."

@answer("quick_sale")
def _(c): return f"Sold in a hurry, our equipment would bring about {money(sum(m['quickSaleValue'] for m in c['machines']))}." if c["machines"] else None

@answer("financed")
def _(c):
    owing = [m for m in c["machines"] if m["financed"]]
    return "We are still paying for: " + "; ".join(machine(m) for m in owing) + "." if owing else "None of our equipment is financed."

@answer("oldest")
def _(c): return c["machines"] and f"Our oldest: {machine(min(c['machines'], key=lambda m: m['year']))}." or None

@answer("newest")
def _(c): return c["machines"] and f"Our newest: {machine(max(c['machines'], key=lambda m: m['year']))}." or None

@answer("makers")
def _(c):
    makers = dict.fromkeys(m["maker"] for m in c["machines"] if m["maker"] != "Unspecified")
    return makers and "Our equipment comes from " + join(makers) + "." or None


# ---------- stock ----------

def stock_items(c):
    return [s for s in c["stock"] if s.get("what")]

@answer("stock")
def _(c): return stock_items(c) and "We keep: " + "; ".join(s["what"] for s in stock_items(c)) + "." or None

@answer("stock_value")
def _(c): return f"Our stock is worth about {money(c['balance']['stock'])}."


# ---------- customers ----------

def top_customers(c):
    return sorted(c["customers"], key=lambda x: -x["share"])

@answer("customers")
def _(c):
    top = top_customers(c)
    lead = "Our largest customers are " if len(top) > 6 else "Our customers are "
    return lead + join(f"{x['name']} ({x['share']:.3g}% of sales)" for x in top[:6]) + "."

@answer("top_customer")
def _(c):
    x = top_customers(c)[0]
    return f"Our biggest share of sales comes from {x['name']}: {x['share']:.3g}%."

@answer("terms")
def _(c): return "Our terms: " + "; ".join(f"{x['name']}: {x['terms']}" for x in top_customers(c)[:6]) + "."

@answer("pay_speed")
def _(c):
    days = sum(x["share"] * x["paysIn"] for x in c["customers"]) / sum(x["share"] for x in c["customers"])
    return f"Our customers take about {round(days)} days to pay, weighted by how much they buy."

@answer("late")
def _(c):
    told = said(c, r"pays (you )?(late|slow)|slowest|trouble collecting|slow to pay")
    if told:
        return told
    def days_over(x):
        agreed = re.match(r"(\d+) days", x["terms"])
        return x["paysIn"] - int(agreed[1]) if agreed else None
    timed = [x for x in c["customers"] if days_over(x) is not None]
    if not timed:
        return None
    x = max(timed, key=days_over)
    if days_over(x) <= 0:
        return "None of our customers with a set number of days usually pays beyond it."
    return f"The furthest past terms is {x['name']}: {x['paysIn']} days to pay, against terms of {x['terms']}."

@answer("owed_us")
def _(c): return f"Customers owe us {money(c['balance']['owedByCustomers'])}."

@answer("overdue")
def _(c):
    a = c.get("aging")
    if a and not a["overdue"]:
        return "Nothing customers owe us is past due."
    return a and f"{money(a['overdue'])} of the {money(a['total'])} customers owe us is past due."


# ---------- suppliers ----------

@answer("suppliers")
def _(c): return "Our suppliers: " + join(x["name"] for x in c["suppliers"]) + "."

@answer("supplies")
def _(c): return "What each supplier sells us. " + " ".join(sentence(f"{x['name']}: {x['supplies']}") for x in c["suppliers"])

@answer("supplier_terms")
def _(c): return "Our suppliers' terms: " + "; ".join(f"{x['name']}: {x['terms']}" for x in c["suppliers"]) + "."

@answer("owed_them")
def _(c): return f"We owe our suppliers {money(c['balance']['owedToSuppliers'])}."


# ---------- money ----------

@answer("sales")
def _(c): return f"Our sales in {last_year(c)} were {money(latest(c)['sales'])}."

@answer("profit")
def _(c): return f"In {last_year(c)} we made {profit_words(latest(c)['profit'])}."

@answer("trend")
def _(c):
    return "Year by year: " + " ".join(f"In {y['year']} sales were {money(y['sales'])}, with {profit_words(y['profit'])}."
                                       for y in sorted(c["years"], key=lambda y: y["year"]))

@answer("costs")
def _(c):
    y = latest(c)
    return f"In {y['year']} our direct costs were {money(y['directCosts'])} and our other costs were {money(y['otherCosts'])}."

@answer("margin")
def _(c):
    y = latest(c)
    return f"In {y['year']} our profit margin was {y['profit'] / y['sales']:.1%} of sales." if y["sales"] else None

@answer("cash")
def _(c): return f"We have {money(c['balance']['cash'])} in cash."

@answer("debts")
def _(c):
    b = c["balance"]
    owed = [f"{money(b[key])} {label}" for key, label in (("owedToSuppliers", "to suppliers"), ("bankLoans", "on bank loans"),
                                                          ("otherDebts", "in other debts")) if b[key]]
    return "We owe " + join(owed) + "." if owed else "We owe nothing on our books."

@answer("loans")
def _(c):
    others = [o for o in c["loan"]["otherLenders"] if not o.lower().startswith("none")]
    if others:
        owed = c["balance"]["bankLoans"]
        total = f" Bank loans on our books: {money(owed)}." if owed and "$" not in "".join(others) else ""
        return "Who we borrow from: " + " ".join(sentence(o[:1].upper() + o[1:]) for o in others) + total
    return "We have no bank loans." if not c["balance"]["bankLoans"] else f"Our bank loans total {money(c['balance']['bankLoans'])}."

@answer("worth")
def _(c):
    value = c["balance"]["ownersValue"]
    if value < 0:
        return f"We owe {money(-value)} more than the business is worth on our books."
    return f"On our books, the owners' share of the business is worth {money(value)}."

@answer("borrow")
def _(c):
    loan = c["loan"]
    if not loan["asked"]:
        return "No, we are not asking for new money."
    return f"Yes, we are looking for {money(loan['asked'])}. The purpose: {sentence(loan['why'])}"

@answer("year_end")
def _(c): return f"Our financial year ends on {c['yearEnd']}."

@answer("taxes")
def _(c): return said(c, r"\btax(es)?\b", r"margin|allowance|use sales tax")


# ---------- software, permits, insurance ----------

@answer("software")
def _(c): return f"We use {sentence(c['software'])}"

@answer("payments_software")
def _(c):
    books = re.findall(r"QuickBooks[\w ]*|Sage ?\d*[\w ]*|Xero[\w ]*|NetSuite[\w ]*|FreshBooks[\w ]*|Wave\b", c["software"])
    return books and f"For the books we use {join(b.split(' for ')[0].split(' and ')[0].strip() for b in books)}." or None

@answer("permits")
def _(c): return "Our permits and licences: " + "; ".join(c["permits"]) + "." if c["permits"] else None

@answer("insurance")
def _(c): return "We carry: " + "; ".join(c["insurance"]) + "." if c["insurance"] else None

def cover(words):
    def find(c):
        found = [i for i in c["insurance"] if re.search(words, i, re.I)]
        return "Yes, we carry this: " + "; ".join(found) + "." if found else None
    return find

ANSWERS["liability"] = cover(r"liability")
ANSWERS["workers_comp"] = cover(r"workers|work injury")


# ---------- problems ----------

@answer("risks")
def _(c): return "The risks we see: " + " ".join(sentence(r) for r in c["risks"]) if c["risks"] else None

@answer("worry")
def _(c): return said(c, r"worr|keeps you (up|awake)") or (c["risks"] and f"Our first concern: {sentence(c['risks'][0])}") or None

@answer("pressure")
def _(c): return c.get("diagnosis") or said(c, r"^what went wrong( (in 2025|recently|lately|last year))?\?|under pressure|"
                                        r"^what happened to (sales|the business|the company)|"
                                        r"^why (are|did|have) (you|sales|profits?)\b.*(fall|fell|drop|down|los|collapse)")

@answer("plans")
def _(c): return said(c, r"your plans|next (few|two|three|five) years")

@answer("complaints")
def _(c):
    told = said(c, r"lawsuit|\bsued\b|any (claims|disputes)|claims (or|open|against)", r"how|what|who")
    return None if told and re.match(r"(By|His|Her|They)\b", told) else told


# ---------- matching a question typed by a person ----------

STOP = set("a an the is are was were do does did you your yours we our us i me my of for to in on at it its there their "
           "them and or any have has had can could would will be been please tell about what which s".split())
SAME = {"mail": "email", "emails": "email", "telephone": "phone", "employee": "people", "employees": "people",
        "staff": "people", "worker": "people", "workers": "people", "client": "customer", "clients": "customer",
        "vendor": "supplier", "vendors": "supplier", "inventory": "stock", "equipment": "machine", "revenue": "sales",
        "licence": "license", "licences": "license", "licenses": "license", "located": "location", "facility": "building",
        "begin": "start", "began": "start", "started": "start", "earn": "make"}


def words(text):
    text = re.sub(r"e-mail", "email", text.lower())
    out = []
    for w in re.findall(r"[a-z0-9]+", text):
        w = SAME.get(w, w)
        if w in STOP:
            continue
        if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        out.append(SAME.get(w, w))
    return set(out)


def load_questions():
    with open(HERE / "questions.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def plain(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def closest(text, questions):
    """Questions ranked by how well their wording matches; rarer words count for more."""
    wordings = [(q, words(w)) for q in questions for w in [q["question"], *q["other_wordings"].split(";")]]
    used = {}
    for q, ws in wordings:
        for w in ws:
            used.setdefault(w, set()).add(q["id"])
    weight = lambda w: math.log(1 + len(questions) / len(used.get(w, [1])))
    asked, best = words(text), {}
    for q, ws in wordings:
        both = sum(map(weight, asked & ws))
        total = sum(map(weight, asked)) + sum(map(weight, ws))
        score = 2 * both / total if total else 0
        if score and asked == ws and len(asked) > 1:
            score = 2
        if plain(text) in map(plain, [q["question"], *q["other_wordings"].split(";")]):
            score = 3
        if score > best.get(q["id"], (0, None))[0]:
            best[q["id"]] = (score, q)
    return sorted(best.values(), key=lambda pair: -pair[0])


# ---------- running ----------

def company_files():
    with open(ROOT / "master" / "companies.csv", newline="", encoding="utf-8") as f:
        return {r["company_id"]: ROOT / r["source_file"] for r in csv.DictReader(f)}


def reply(question_id, company):
    text = ANSWERS[question_id](company) or UNKNOWN
    return re.sub(r"(?<!\.)\.\.(?!\.)", ".", text)


def write_results(questions, files):
    kinds = ("detailed", "gpt_v2")
    seen = {q["id"]: {"detailed": 0, "gpt_v2": 0, "sample": ""} for q in questions}
    totals = dict.fromkeys(kinds, 0)
    for company_id, path in files.items():
        company = json.loads(path.read_text(encoding="utf-8"))
        kind = "gpt_v2" if company_id.startswith("co-") else "detailed"
        totals[kind] += 1
        for q in questions:
            text = reply(q["id"], company)
            if text != UNKNOWN:
                seen[q["id"]][kind] += 1
                seen[q["id"]]["sample"] = seen[q["id"]]["sample"] or f"[{company_id}] {text}"
    with open(HERE / "results.csv", "w", newline="", encoding="utf-8") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow("id topic question answered not_answered answered_detailed answered_gpt_v2 sample_answer".split())
        for q in questions:
            r = seen[q["id"]]
            done = r["detailed"] + r["gpt_v2"]
            out.writerow([q["id"], q["topic"], q["question"], done, len(files) - done, r["detailed"], r["gpt_v2"], r["sample"]])
    print(f"Wrote results.csv: {len(questions)} questions, {totals['detailed']} detailed and {totals['gpt_v2']} gpt-v2 companies.")


def main():
    p = argparse.ArgumentParser(description="Ask a made-up company questions.")
    p.add_argument("company", nargs="?", help="company_id from master/companies.csv")
    p.add_argument("--question", "-q", help="one question in your own words")
    p.add_argument("--all", action="store_true", help="write results.csv for every company")
    args = p.parse_args()
    questions, files = load_questions(), company_files()
    if args.all:
        return write_results(questions, files)
    if args.company not in files:
        sys.exit("Give a company_id from master/companies.csv, or use --all.")
    company = json.loads(files[args.company].read_text(encoding="utf-8"))
    if args.question:
        ranked = closest(args.question, questions)
        score, q = ranked[0] if ranked else (0, None)
        if score >= 0.6:
            print(reply(q["id"], company))
        else:
            if not ranked:
                print("I am not sure what you are asking. Run without --question to see every question.")
                return
            print("I am not sure what you are asking. The closest questions are:")
            for _, q in ranked[:3]:
                print("  " + q["question"])
        return
    topic = None
    for q in questions:
        if q["topic"] != topic:
            topic = q["topic"]
            print(f"\n## {topic}")
        print(f"Q: {q['question']}\nA: {reply(q['id'], company)}")


if __name__ == "__main__":
    main()
