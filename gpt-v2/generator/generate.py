"""Generate a reproducible population without network access."""

import argparse, csv, json, random, tempfile
from pathlib import Path
from model import Registry, TRADES, CITIES, make_company
from network import match, close_books
from ledger import issue_all


def population(count=2000, seed=42, trades=None):
    kinds = list(dict.fromkeys(trades or TRADES))
    if set(kinds) - TRADES.keys() or not 1 <= count <= 10000:
        raise ValueError(
            "Choose valid trade codes and 1–10000 companies per population."
        )
    registry = Registry(seed)
    r = random.Random(seed)
    locations = list(CITIES)
    r.shuffle(locations)
    result = []
    # Balanced trade coverage within each metro, so local procurement is possible.
    while len(result) < count:
        loc = locations[(len(result) // len(kinds)) % len(locations)]
        r.shuffle(kinds)
        for kind in kinds:
            result.append(make_company(seed, len(result) + 1, kind, loc, registry))
            if len(result) == count:
                break
    contracts = match(result, seed)
    for d in result:
        close_books(d, seed)
    issue_all(result, seed)
    return result, contracts


def export(root, companies, contracts, seed):
    from storage import write_database
    from checks import validate

    summary = validate(companies, contracts)
    with (root / "companies.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f)
        writer.writerow(
            "name industry city founded sales_2025 profit_2025 people machines_value health owners file id sector naics owed_by_customers overdue".split()
        )
        for i, d in enumerate(companies):
            path = Path("companies", f"{i//500:03}", d["id"] + ".json")
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(
                json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf8"
            )
            year = d["years"][-1]
            writer.writerow(
                [
                    d["legalName"],
                    d["industry"],
                    d["location"],
                    d["founded"],
                    year["sales"],
                    year["profit"],
                    d["staff"]["total"],
                    d["machinesValueNow"],
                    d["status"],
                    "; ".join(o["name"] for o in d["ownerList"]),
                    path.as_posix(),
                    d["id"],
                    d["sector"],
                    d["naics"],
                    d["aging"]["total"],
                    d["aging"]["overdue"],
                ]
            )
    for file, entries in [
        ("contracts", contracts),
        ("unpaid_invoices", (i for d in companies for i in d["unpaidInvoices"])),
    ]:
        with (root / (file + ".csv")).open("w", newline="", encoding="utf8") as f:
            columns = (
                "contractId annualAmount terms paysIn outstanding supplies sellerId buyerId"
                if file == "contracts"
                else "id sellerId customerId customerName external contractId issued due amount daysLate description"
            )
            w = csv.DictWriter(f, fieldnames=columns.split())
            w.writeheader()
            w.writerows(entries)
    write_database(root / "companies.sqlite", companies, contracts)
    report = dict(seed=seed, asOf="2025-12-31", synthetic=True, **summary)
    (root / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=Path("generated"))
    parser.add_argument("--trades", nargs="+", choices=TRADES)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(
            "Choose a new output directory. Existing datasets are never overwritten."
        )
    args.out.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
        root = Path(temp) / "population"
        root.mkdir()
        export(root, *population(args.count, args.seed, args.trades), args.seed)
        root.rename(args.out)
