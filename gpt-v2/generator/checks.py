"""Reconcile records and all internal edges, with errors naming the offending company."""

from collections import Counter, defaultdict
from datetime import date
import csv, json, sys
from pathlib import Path
from ledger import AS_OF


def validate(companies, contracts):
    by_id = {d["id"]: d for d in companies}
    for field in ("id", "taxId", "website", "legalName", "phone"):
        values = [d[field] for d in companies if d[field] is not None]
        if len(set(values)) != len(values):
            raise ValueError("Duplicate " + field)
    edges = {c["contractId"]: c for c in contracts}
    pairs = {(c["sellerId"], c["buyerId"]) for c in contracts}
    if len(pairs) != len(contracts) or len(edges) != len(contracts):
        raise ValueError("Duplicate contract")
    received = set()
    supplied = set()
    ids = set()
    major = 0
    pending = defaultdict(list)
    for d in companies:
        key = d["id"]

        def check(ok, msg):
            if not ok:
                raise ValueError(f"{key}: {msg}")

        op = d["operations"]
        staff = d["staff"]
        b = d["balance"]
        ext = op["externalMarket"]
        workers = {e["id"]: e for e in staff["employees"]}
        check(
            len(workers) == staff["total"] == sum(j["people"] for j in staff["jobs"]),
            "headcount",
        )
        check(
            sum(e["annualPay"] for e in workers.values())
            == staff["payPerYear"]
            == op["expenses"]["basePay"]
            == sum(j["totalPay"] for j in staff["jobs"]),
            "payroll",
        )
        check(
            sum(o["sharePercent"] for o in d["ownerList"]) == 100
            and all(
                workers[o["employeeId"]]["name"] == o["name"] for o in d["ownerList"]
            ),
            "ownership",
        )
        check(
            sum(a["valueNow"] for a in d["machines"])
            == b["machines"]
            == d["machinesValueNow"],
            "equipment",
        )
        check(sum(x["value"] for x in d["stock"]) == b["stock"], "inventory")
        check(
            b["cash"]
            + b["owedByCustomers"]
            + b["stock"]
            + b["machines"]
            + b["property"]
            + b["otherAssets"]
            == b["owedToSuppliers"]
            + b["bankLoans"]
            + b["otherDebts"]
            + b["ownersValue"],
            "balance sheet",
        )
        for y in d["years"]:
            check(y["sales"] - y["directCosts"] - y["otherCosts"] == y["profit"], "P&L")
        y = d["years"][-1]
        check(
            y["sales"] == sum(m["sales"] for m in op["monthly"]) == op["sales"], "sales"
        )
        check(
            y["directCosts"] == op["purchases"]
            and y["otherCosts"] == sum(op["expenses"].values()) + op["interest"],
            "annual costs",
        )
        check(
            all(
                0 <= m["units"] <= m["capacity"]
                and (m["units"] * op["priceCents"] + 50) // 100 == m["sales"]
                for m in op["monthly"]
            ),
            "capacity and price",
        )
        customers = {c["companyId"]: c for c in d["customers"]}
        check(len(customers) == len(d["customers"]), "duplicate customer")
        check(
            sum(c["annualAmount"] for c in customers.values()) + ext["consumerSales"]
            == y["sales"],
            "customer sales",
        )
        check(
            sum(c["annualAmount"] for c in customers.values() if c["external"])
            == ext["businessSales"],
            "outside revenue",
        )
        check(
            sum(c["annualAmount"] for c in d["suppliers"]) + ext["purchases"]
            == op["purchases"],
            "purchase budget",
        )
        check(
            sum(c["outstanding"] for c in d["suppliers"]) + ext["payable"]
            == b["owedToSuppliers"],
            "payables",
        )
        check(
            sum(c["outstanding"] for c in customers.values() if c["external"])
            == ext["receivable"],
            "outside receivables",
        )
        for side, records, seen in [
            ("sellerId", d["customers"], supplied),
            ("buyerId", d["suppliers"], received),
        ]:
            other = "sellerId" if side == "buyerId" else "buyerId"
            for c in records:
                if c.get("external"):
                    continue
                cid = c["contractId"]
                e = edges[cid]
                check(
                    cid not in seen
                    and key == e[side] != e[other] == c["companyId"]
                    and c["name"] == by_id[e[other]]["legalName"],
                    "trade endpoints",
                )
                check(
                    all(
                        e[k] == c[k]
                        for k in (
                            "annualAmount",
                            "outstanding",
                            "terms",
                            "paysIn",
                            "supplies",
                        )
                    ),
                    "trade mismatch",
                )
                seen.add(cid)
        check(
            d["asOf"] == AS_OF.isoformat() and d["unpaidInvoices"],
            "missing invoice snapshot",
        )
        totals = Counter()
        months = Counter()
        buckets = Counter()
        for inv in d["unpaidInvoices"]:
            check(
                inv["id"] not in ids and inv["sellerId"] == key and inv["amount"] > 0,
                "invoice ID or amount",
            )
            ids.add(inv["id"])
            c = customers[inv["customerId"]]
            check(
                inv["contractId"] == c["contractId"]
                and inv["customerName"] == c["name"]
                and inv["external"] == c["external"],
                "invoice counterparty",
            )
            issue = date.fromisoformat(inv["issued"])
            due = date.fromisoformat(inv["due"])
            late = max(0, (AS_OF - due).days)
            check(
                issue.year == 2025
                and issue <= AS_OF
                and (due - issue).days == int(c["terms"].split()[0])
                and late == inv["daysLate"],
                "invoice dates",
            )
            totals[inv["customerId"]] += inv["amount"]
            months[issue.month] += inv["amount"]
            buckets[
                (
                    "current"
                    if late == 0
                    else (
                        "late1to30"
                        if late <= 30
                        else "late31to60" if late <= 60 else "late61plus"
                    )
                )
            ] += inv["amount"]
            if not c["external"]:
                pending[c["companyId"]].append(inv["id"])
        check(
            all(months[m["month"]] <= m["sales"] for m in op["monthly"]),
            "monthly invoice cap",
        )
        check(
            sum(totals.values()) == b["owedByCustomers"] == d["aging"]["total"],
            "invoice total",
        )
        check(
            all(
                d["aging"][k] == buckets[k]
                for k in ("current", "late1to30", "late31to60", "late61plus")
            )
            and d["aging"]["overdue"] == sum(totals.values()) - buckets["current"],
            "aging",
        )
        for uid, c in customers.items():
            check(
                totals[uid] == c["outstanding"] <= c["annualAmount"],
                "customer receivables",
            )
            check(
                c["share"] == round(100 * c["annualAmount"] / op["sales"], 4)
                and c["share"] <= 60,
                "sales share",
            )
        anchors = [c for c in customers.values() if c["share"] >= 30]
        check(
            len(anchors) <= 1 and all(not c["external"] for c in anchors),
            "concentration",
        )
        major += bool(anchors)
        margin = y["profit"] / y["sales"]
        expected = (
            "serious"
            if margin < -0.085 or b["ownersValue"] < 0
            else "problem" if margin < 0.025 else "healthy"
        )
        check(d["status"] == expected, "risk classification")
        if expected != "healthy":
            reason = d.get("diagnosis", "")
            check(
                f"${abs(y['profit']):,}" in reason
                and f"${d['aging']['overdue']:,}" in reason
                and any(a["answer"] == reason for a in d["answers"]),
                "unsupported risk explanation",
            )
    for d in companies:
        if sorted(pending[d["id"]]) != sorted(d["payableInvoiceIds"]):
            raise ValueError(d["id"] + " payable invoice references")
    if supplied != received or supplied != edges.keys():
        raise ValueError("missing trade mirror")
    return dict(
        companies=len(companies),
        sectors=len({d["sector"] for d in companies}),
        industries=len({d["trade"] for d in companies}),
        employees=sum(d["staff"]["total"] for d in companies),
        contracts=len(contracts),
        reciprocalPairs=sum((b, a) in pairs for a, b in pairs) // 2,
        concentratedCompanies=major,
        unpaidInvoices=len(ids),
        receivables=sum(d["aging"]["total"] for d in companies),
        overdue=sum(d["aging"]["overdue"] for d in companies),
        health=dict(Counter(d["status"] for d in companies)),
    )


if __name__ == "__main__":
    root = Path(sys.argv[1])
    with (root / "companies.csv").open(encoding="utf8") as f:
        companies = [
            json.loads((root / r["file"]).read_text(encoding="utf8"))
            for r in csv.DictReader(f)
        ]
    with (root / "contracts.csv").open(encoding="utf8") as f:
        contracts = list(csv.DictReader(f))
    for c in contracts:
        for field in ("annualAmount", "outstanding", "paysIn"):
            c[field] = int(c[field])
    print(json.dumps(validate(companies, contracts), indent=2))
