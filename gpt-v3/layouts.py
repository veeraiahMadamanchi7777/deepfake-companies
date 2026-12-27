"""Single-page vector layouts and worksheet row models."""

from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.lib.utils import simpleSplit
from source import MARK, ASSETS, DEBTS
from datetime import date

STYLES = [
    ("16475A", "097D77", "E3F3F1"),
    ("57294A", "A44D58", "FCEEF0"),
    ("213664", "424EAC", "EBEFFB"),
    ("263D33", "367352", "EAF3EB"),
    ("643414", "A45020", "FCF1E4"),
    ("473069", "7053AD", "F2EEFA"),
    ("183F51", "1C6B94", "E6F3F9"),
    ("33353B", "9E3049", "FAEBEF"),
]
H = "Helvetica"
B = "Helvetica-Bold"
S = "Times-Bold"
INK = "192A36"
MUTED = "475D6B"
WHITE = "FFFFFF"
LINE = "CDDBE1"


def money(x):
    return ("-" if x < 0 else "") + f"${abs(x):,.2f}"


def unit(x):
    return ("-" if x < 0 else "") + f"${abs(x):,}"


class Page:
    def __init__(self, c, x, title, ref):
        self.draw = []
        self.title = title
        self.idx = x["design"]
        self.ink, self.accent, self.pale = STYLES[self.idx - 1]
        self.face = S if self.idx in [2, 4, 5, 8] else B
        self.header(c, title, ref)
        self.line(42, 744, 570)
        self.text(42, 765, MARK, 9, B, self.ink)
        self.text(
            570, 765, c["id"] + "    /    " + c["legalName"], 8, H, MUTED, "r", 315
        )

    def box(self, x, y, w, h, color):
        assert 0 <= x < x + w <= 612 and 0 <= y < y + h <= 792
        self.draw.append(("box", x, y, w, h, color))

    def line(self, x, y, end, color=LINE, thick=0.65):
        self.box(x, y, end - x, thick, color)

    def text(self, x, y, msg, size=10, font=H, color=INK, align="l", width=528):
        msg = str(msg)
        if not msg:
            return
        w = stringWidth(msg, font, size)
        if w > width:
            size = size * width / w
            w = width
        if align == "r":
            x -= w
        if align == "c":
            x -= w / 2
        assert size >= 7.4 and 0 <= x < x + w <= 612 and size <= y <= 780, (
            msg,
            size,
            x,
            y,
            w,
        )
        self.draw.append(("text", x, y, msg, size, font, color))

    def para(self, x, y, msg, width, sz=11, leading=16):
        for s in simpleSplit(msg, H, sz, width):
            self.text(x, y, s, sz, width=width)
            y += leading
        return y

    def band(self, y, label):
        if self.idx in (1, 4, 6):
            self.box(42, y, 528, 24, self.ink)
            fg = WHITE
        elif self.idx in (2, 5, 7):
            self.box(42, y, 528, 24, self.pale)
            self.box(42, y, 3, 24, self.accent)
            fg = self.ink
        else:
            self.line(42, y + 23, 570, self.accent, 1.3)
            fg = self.accent
        self.text(53, y + 16, label.upper(), 9, B, fg)

    def header(self, c, title, ref):
        T = self.text
        Q = self.box
        name = c["legalName"]
        f = self.face
        i = self.idx
        a = self.accent
        k = self.ink
        p = self.pale
        if i == 1:
            Q(0, 0, 612, 115, k)
            Q(0, 115, 612, 5, a)
            T(42, 37, name, 14, B, WHITE)
            T(42, 88, title, 29, f, WHITE, width=335)
            T(570, 87, ref, 11, B, WHITE, "r", 180)
        if i == 2:
            self.line(42, 22, 570, a, 2)
            T(306, 48, name, 15, f, k, "c")
            T(306, 85, title, 31, f, k, "c")
            T(306, 108, ref, 10, B, a, "c")
            self.line(42, 120, 570, a)
        if i == 3:
            Q(0, 0, 14, 792, k)
            Q(14, 0, 6, 142, a)
            T(42, 48, title, 29, f, k)
            T(42, 78, name, 15, H, k)
            T(42, 103, ref, 11, B, a)
            for j in range(4):
                Q(508 + 16 * j, 70 - 10 * j, 11, 30 + 10 * j, a if j < 3 else k)
        if i == 4:
            Q(0, 0, 612, 124, p)
            Q(42, 32, 53, 56, k)
            T(68, 70, name[0], 30, f, WHITE, "c")
            T(112, 45, name, 14, B, k, width=451)
            T(112, 84, title, 28, f, k, width=280)
            T(570, 84, ref, 10, B, a, "r", 166)
            self.line(42, 111, 570, k)
        if i == 5:
            Q(42, 23, 81, 5, a)
            T(42, 55, name, 15, f, k)
            T(42, 96, title, 31, f, k, width=330)
            Q(391, 74, 179, 30, p)
            T(480, 94, ref, 10, B, k, "c", 162)
            self.line(42, 119, 570, k, 1.3)
        if i == 6:
            Q(0, 0, 612, 52, k)
            Q(0, 52, 612, 73, p)
            T(42, 33, name, 14, B, WHITE)
            T(42, 99, title, 26, B, k, width=335)
            T(570, 98, ref, 10, B, a, "r", 167)
        if i == 7:
            Q(42, 24, 12, 79, a)
            T(70, 45, ref, 11, B, a)
            T(70, 87, title, 28, B, k, width=282)
            T(570, 75, name, 13, B, k, "r", 210)
            self.line(42, 119, 570, k, 2)
        if i == 8:
            Q(0, 0, 612, 8, a)
            T(570, 42, name, 14, B, k, "r")
            self.line(42, 55, 570, k)
            T(42, 97, ref, 11, B, a, width=182)
            T(570, 100, title, 32, f, k, "r", 335)
            self.line(42, 118, 570, k, 2)


def trade(c, x, i, parties, kind, order=None):
    po = kind == "Purchase order"
    delivery = kind == "Delivery note"
    title = kind
    ref = order["orderId"] if po else order["deliveryId"] if delivery else i["id"]
    p = Page(c, x, title, ref)
    T = p.text
    amt = money(i["amount"])
    seller = parties[i["sellerId"]]
    buyer = parties.get(i["customerId"], dict(name=i["customerName"]))
    for pos, role, entity, uid in [
        (42, "SUPPLIER", seller, i["sellerId"]),
        (315, "CUSTOMER", buyer, i["customerId"]),
    ]:
        T(pos, 157, role, 9, B, p.accent)
        T(pos, 182, entity["name"], 13, B, p.ink, width=249)
        T(pos, 203, uid, 10, H, MUTED)
        if entity.get("address"):
            T(pos, 223, entity["address"], 10, H, MUTED, width=248)
    p.box(42, 253, 528, 66, p.pale)
    fields = [
        ("Invoice number", i["id"]),
        ("Invoice date", i["issued"]),
        ("Due date", i["due"]),
    ]
    if order:
        fields = [
            ("Invoice reference", i["id"]),
            ("Ordered", order["ordered"]),
            ("Delivery date", order["delivered"]),
        ]
    for pos, (name, v) in zip([54, 297, 440], fields):
        T(pos, 275, name.upper(), 8.5, B, p.accent)
        T(pos, 299, v, 11, B, p.ink, width=225 if pos == 54 else 116)
    p.band(353, "Goods and services")
    for pos, msg in [
        (52, "Description"),
        (337, "Qty"),
        (381, "Unit price"),
        (496, "Line total"),
    ]:
        T(pos, 401, msg, 9, B, MUTED)
    p.line(42, 411, 570)
    T(52, 441, i["description"], 12, B, width=265)
    T(345, 441, 1, 11, H)
    for pos in [454, 560]:
        T(pos, 441, amt, 11, H, INK, "r", 95)
    p.line(42, 461, 570)
    label = {
        "Sales invoice": "Amount due",
        "Supplier bill": "Amount payable",
        "Purchase order": "Order total",
        "Delivery note": "Delivered value",
    }[kind]
    p.box(245, 492, 325, 62, p.ink)
    T(259, 529, label, 12, B, WHITE, width=119)
    T(554, 531, amt, 20, B, WHITE, "r", 168)
    if order:
        T(42, 611, "ORDER REFERENCE", 9, B, p.accent)
        T(42, 634, order["orderId"] + "    /    " + order["deliveryId"], 12, B)
        T(
            42,
            668,
            "One lot covers the complete line shown above. Values are in US dollars.",
            10,
            H,
            MUTED,
        )
    else:
        T(42, 611, "PAYMENT TERMS", 9, B, p.accent)
        days = (date.fromisoformat(i["due"]) - date.fromisoformat(i["issued"])).days
        T(42, 634, f"Net {days} days    /    Unpaid at {c['asOf']}", 12, B)
        T(
            42,
            668,
            "Use the invoice number as the payment reference. All amounts are in US dollars.",
            10,
            H,
            MUTED,
        )
    return p


def statement(c, x):
    bank = x["bank"]
    p = Page(c, x, "Bank statement", bank["account"])
    T = p.text
    T(42, 160, bank["name"], 17, p.face, p.ink)
    T(570, 160, bank["fromDate"] + "   to   " + bank["through"], 11, B, MUTED, "r")
    T(42, 184, c["address"], 11)
    p.box(42, 211, 528, 62, p.pale)
    for pos, label, val in [
        (54, "OPENING BALANCE", bank["opening"]),
        (320, "CLOSING BALANCE", bank["closing"]),
    ]:
        T(pos, 232, label, 9, B, p.accent)
        T(pos, 258, money(val), 16, B, p.ink)
    p.band(298, "Account activity  /  USD")
    for pos, label in [
        (46, "Date"),
        (128, "Description"),
        (386, "Paid out"),
        (475, "Paid in"),
        (566, "Balance"),
    ]:
        T(pos, 348, label, 9, B, MUTED, "r" if pos > 300 else "l")
    for n, t in enumerate(bank["transactions"]):
        y = 373 + 27 * n
        p.line(42, y - 17, 570)
        T(46, y, t["date"], 9.5)
        T(128, y, t["memo"], 9.5, width=166)
        T(
            386 if t["change"] < 0 else 475,
            y,
            money(abs(t["change"])),
            10,
            H,
            INK,
            "r",
            85,
        )
        T(566, y, money(t["balance"]), 10, B, p.ink, "r", 88)
    p.line(42, 636, 570, p.ink)
    T(46, 658, "December totals", 10, B)
    for pos, value in [
        (386, -sum(min(0, t["change"]) for t in bank["transactions"])),
        (475, sum(max(0, t["change"]) for t in bank["transactions"])),
        (566, bank["closing"]),
    ]:
        T(pos, 658, money(value), 10, B, p.ink, "r", 85)
    T(42, 704, "Simulated account activity reconciled to year-end cash.", 10, H, MUTED)
    return p


def profile(c, x):
    p = Page(c, x, "Company profile", c["id"])
    T = p.text
    T(42, 154, c["industry"], 15, p.face, p.ink)
    T(570, 154, "Founded " + str(c["founded"]), 11, B, p.accent, "r")
    y = p.para(42, 180, c["about"], 522)
    p.band(240, "Ownership")
    for j, o in enumerate(c["ownerList"]):
        y = 286 + 24 * j
        T(52, y, o["name"], 11, B, width=148)
        T(209, y, o["job"], 10, width=300)
        T(560, y, str(o["sharePercent"]) + "%", 10, B, p.ink, "r")
    p.band(332, "Management")
    for j, o in enumerate(c["leaders"]):
        y = 377 + 23 * j
        T(52, y, o["name"], 11, B, width=139)
        T(198, y, o["job"], 10, width=278)
        T(560, y, str(o["yearsHere"]) + " years", 10, H, MUTED, "r")
    p.band(424, "Products and services")
    for j, prod in enumerate(c["products"]):
        T(52, 471 + 22 * j, prod, 11)
    p.band(540, "Business location")
    site = c["sites"][0]
    T(52, 587, c["address"], 12, B)
    T(
        52,
        610,
        f"{site['use']}    /    {site['squareFeet']:,} square feet    /    {c['staff']['total']} employees",
        11,
    )
    T(52, 644, "Operating since " + str(c["founded"]), 10, B, p.accent)
    T(52, 665, c["season"], 10)
    T(52, 704, c["website"] + "     /     " + c["email"], 10, H, MUTED, width=514)
    return p


LABELS = [
    "Cash",
    "Accounts receivable",
    "Inventory",
    "Equipment and vehicles",
    "Property",
    "Other assets",
    "Total assets",
    "Accounts payable",
    "Bank loans",
    "Other debts",
    "Owners’ equity",
    "Liabilities and equity",
]


def financial_rows(c, x):
    income = [
        [name] + [y[k] for y in c["years"]]
        for name, k in zip(
            ["Sales", "Direct costs", "Other costs", "Pre-tax profit"],
            ["sales", "directCosts", "otherCosts", "profit"],
        )
    ]
    bs = list(x["balances"].values())
    balance = [
        [label] + [b[k] if k else sum(b[v] for v in keys) for b in bs]
        for j, (label, k) in enumerate(
            zip(LABELS, ASSETS + [None] + DEBTS + ["ownersValue", None])
        )
        for keys in [ASSETS if j == 6 else DEBTS + ["ownersValue"]]
    ]
    return income, balance


def financials(c, x):
    p = Page(c, x, "Annual financials", "USD   /   2023 - 2025")
    T = p.text
    for pos, y in zip([315, 438, 561], c["years"]):
        T(pos, 151, y["year"], 12, B, p.ink, "r")
    for section, rows, top in zip(
        ["Results", "Balance sheet  /  December 31"], financial_rows(c, x), [166, 325]
    ):
        p.band(top, section)
        for n, row in enumerate(rows):
            y = top + 46 + 25 * n
            bold = n == len(rows) - 1 or n == 6
            if bold:
                p.box(42, y - 16, 528, 23, p.pale)
            T(51, y, row[0], 10.5, B if bold else H)
            for pos, v in zip([315, 438, 561], row[1:]):
                T(pos, y, unit(v), 10.5, B if bold else H, p.ink, "r", 115)
    T(
        42,
        691,
        "The 2023 and 2024 balance sheets are estimates based on annual sales and the 2025 balance sheet.",
        10,
        H,
        MUTED,
    )
    T(
        42,
        712,
        "Amounts shown in whole US dollars. Profit is before income taxes.",
        10,
        H,
        MUTED,
    )
    return p
