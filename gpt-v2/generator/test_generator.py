import sqlite3
import tempfile
import unittest
from pathlib import Path
from contextlib import closing
from generate import population
from checks import validate
from storage import write_database


class BusinessTests(unittest.TestCase):
    def test_repeatability(self):
        self.assertEqual(population(8, 11), population(8, 11))
        self.assertNotEqual(population(2, 11), population(2, 21))

    def test_network(self):
        companies, trades = population(384, 42)
        report = validate(companies, trades)
        self.assertGreater(report["reciprocalPairs"], 0)
        self.assertGreater(report["concentratedCompanies"], 0)
        self.assertGreater(report["health"]["problem"], 0)
        self.assertEqual(report["industries"], 32)
        self.assertTrue(
            all(
                i["description"] in d["products"]
                for d in companies
                for i in d["unpaidInvoices"]
            )
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.db"
            write_database(path, companies, trades)
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(
                    db.execute("select count(*) from reciprocal_trade").fetchone()[0],
                    report["reciprocalPairs"],
                )
                self.assertEqual(
                    db.execute("select count(*) from major_customers").fetchone()[0],
                    report["concentratedCompanies"],
                )
                self.assertEqual(
                    db.execute(
                        "select count(*) from companies c where payables != outside_payables+coalesce((select sum(amount) from invoices where customer_id=c.id),0)"
                    ).fetchone()[0],
                    0,
                )

    def test_small_and_single_trade(self):
        for n, seed, kinds in [
            (1, 3, ["dental"]),
            (37, 0, ["software"]),
            (71, 4, ["hotel", "laundry"]),
            (17, 42, ["farm", "produce", "restaurant"]),
        ]:
            ds, edges = population(n, seed, kinds)
            validate(ds, edges)
            for d in ds:
                if d["trade"] == "software":
                    self.assertFalse(d["stock"])
                    self.assertTrue(
                        all(a["name"] == "Developer workstation" for a in d["machines"])
                    )

    def test_mutations(self):
        ds, edges = population(48)
        broken = next(d for d in ds if d["status"] != "healthy")
        for obj, key, value in [
            (broken["unpaidInvoices"][0], "daysLate", 800),
            (broken["unpaidInvoices"][0], "amount", 1),
            (broken, "diagnosis", "unknown"),
            (broken["balance"], "owedByCustomers", 0),
            (edges[0], "annualAmount", 1),
        ]:
            with self.subTest(key=key):
                old = obj[key]
                obj[key] = value
                with self.assertRaises(ValueError):
                    validate(ds, edges)
                obj[key] = old


if __name__ == "__main__":
    unittest.main()
