"""SQLite export for ad hoc analysis. All link columns use the IDs from JSON."""

import sqlite3
from contextlib import closing

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE companies (
 id TEXT PRIMARY KEY, name TEXT UNIQUE, trade TEXT, naics TEXT, sector TEXT, location TEXT,
 status TEXT, payroll INTEGER, sales INTEGER, profit INTEGER,
 receivables INTEGER, payables INTEGER, outside_payables INTEGER, diagnosis TEXT
);
CREATE TABLE sites (id TEXT PRIMARY KEY, company_id REFERENCES companies, use TEXT,
 square_feet INTEGER, monthly_rent INTEGER);
CREATE TABLE employees (id TEXT PRIMARY KEY, company_id REFERENCES companies,
 site_id REFERENCES sites, name TEXT, role TEXT, soc TEXT, salary INTEGER,
 manager_id REFERENCES employees, years_here INTEGER, wage_area TEXT);
CREATE TABLE owners (company_id REFERENCES companies, employee_id REFERENCES employees,
 share_percent INTEGER, PRIMARY KEY(company_id,employee_id));
CREATE TABLE assets (id TEXT PRIMARY KEY, company_id REFERENCES companies, site_id REFERENCES sites,
 name TEXT, year INTEGER, units INTEGER, purchase_price_each INTEGER, book_value INTEGER, depreciation INTEGER, responsible_employee_id REFERENCES employees);
CREATE TABLE annual_results (company_id REFERENCES companies, year INTEGER, sales INTEGER,
 direct_costs INTEGER, other_costs INTEGER, profit INTEGER, PRIMARY KEY(company_id,year));
CREATE TABLE monthly_sales (company_id REFERENCES companies, month INTEGER, unit TEXT,
 capacity INTEGER, units_sold INTEGER, sales INTEGER, PRIMARY KEY(company_id,month));
CREATE TABLE contracts (id TEXT PRIMARY KEY, seller_id REFERENCES companies,
 buyer_id REFERENCES companies, supplies TEXT, annual_amount INTEGER,
 terms_days INTEGER, actual_days INTEGER, outstanding INTEGER, UNIQUE(seller_id,buyer_id));
CREATE TABLE customers (seller_id REFERENCES companies, customer_id TEXT, name TEXT,
 external INTEGER, annual_amount INTEGER, share_pct REAL, outstanding INTEGER,
 PRIMARY KEY(seller_id,customer_id));
CREATE TABLE invoices (id TEXT PRIMARY KEY, seller_id REFERENCES companies, customer_id TEXT,
 contract_id REFERENCES contracts, issued TEXT, due TEXT, amount INTEGER, days_late INTEGER,
 FOREIGN KEY(seller_id,customer_id) REFERENCES customers(seller_id,customer_id));
CREATE INDEX receivables_by_seller ON invoices(seller_id);
CREATE INDEX payables_by_buyer ON invoices(customer_id);
CREATE INDEX employees_by_company ON employees(company_id);
CREATE INDEX purchases ON contracts(buyer_id);
CREATE VIEW reciprocal_trade AS SELECT a.seller_id AS first_company, a.buyer_id AS second_company,
 a.annual_amount AS forward_sales, b.annual_amount AS reverse_sales
 FROM contracts a JOIN contracts b ON b.buyer_id=a.seller_id AND b.seller_id=a.buyer_id
 WHERE a.seller_id<a.buyer_id;
CREATE VIEW major_customers AS SELECT * FROM customers WHERE share_pct BETWEEN 30 AND 60;
CREATE VIEW aging AS SELECT seller_id, sum(amount) AS total,
 sum(CASE WHEN days_late=0 THEN amount ELSE 0 END) AS current_amount,
 sum(CASE WHEN days_late BETWEEN 1 AND 30 THEN amount ELSE 0 END) AS late_1_30,
 sum(CASE WHEN days_late BETWEEN 31 AND 60 THEN amount ELSE 0 END) AS late_31_60,
 sum(CASE WHEN days_late>60 THEN amount ELSE 0 END) AS late_61_plus FROM invoices GROUP BY seller_id;
"""


def write_database(path, companies, contracts):
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript(SCHEMA)
        for d in companies:
            key = d["id"]
            op = d["operations"]
            b = d["balance"]
            db.execute(
                "INSERT INTO companies VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    key,
                    d["legalName"],
                    d["trade"],
                    d["naics"],
                    d["sector"],
                    d["location"],
                    d["status"],
                    d["staff"]["payPerYear"],
                    op["sales"],
                    d["years"][-1]["profit"],
                    b["owedByCustomers"],
                    b["owedToSuppliers"],
                    op["externalMarket"]["payable"],
                    d.get("diagnosis"),
                ),
            )
            db.executemany(
                "INSERT INTO sites VALUES (?,?,?,?,?)",
                [
                    (s["id"], key, s["use"], s["squareFeet"], s["rentPerMonth"])
                    for s in d["sites"]
                ],
            )
            db.executemany(
                "INSERT INTO employees VALUES (?,?,?,?,?,?,?,?,?,?)",
                [
                    (
                        e["id"],
                        key,
                        e["siteId"],
                        e["name"],
                        e["job"],
                        e["soc"],
                        e["annualPay"],
                        e["managerId"],
                        e["yearsHere"],
                        e["wageArea"],
                    )
                    for e in d["staff"]["employees"]
                ],
            )
            db.executemany(
                "INSERT INTO owners VALUES (?,?,?)",
                [(key, e["employeeId"], e["sharePercent"]) for e in d["ownerList"]],
            )
            db.executemany(
                "INSERT INTO assets VALUES (?,?,?,?,?,?,?,?,?,?)",
                [
                    (
                        a["id"],
                        key,
                        a["siteId"],
                        a["name"],
                        a["year"],
                        a["count"],
                        a["newPriceEach"],
                        a["valueNow"],
                        a["annualDepreciation"],
                        a["responsibleEmployeeId"],
                    )
                    for a in d["machines"]
                ],
            )
            db.executemany(
                "INSERT INTO annual_results VALUES (?,?,?,?,?,?)",
                [
                    (
                        key,
                        y["year"],
                        y["sales"],
                        y["directCosts"],
                        y["otherCosts"],
                        y["profit"],
                    )
                    for y in d["years"]
                ],
            )
            db.executemany(
                "INSERT INTO monthly_sales VALUES (?,?,?,?,?,?)",
                [
                    (key, m["month"], op["unit"], m["capacity"], m["units"], m["sales"])
                    for m in op["monthly"]
                ],
            )
            db.executemany(
                "INSERT INTO customers VALUES (?,?,?,?,?,?,?)",
                [
                    (
                        key,
                        c["companyId"],
                        c["name"],
                        c["external"],
                        c["annualAmount"],
                        c["share"],
                        c["outstanding"],
                    )
                    for c in d["customers"]
                ],
            )
        db.executemany(
            "INSERT INTO contracts VALUES (?,?,?,?,?,?,?,?)",
            [
                (
                    c["contractId"],
                    c["sellerId"],
                    c["buyerId"],
                    c["supplies"],
                    c["annualAmount"],
                    int(c["terms"].split()[0]),
                    c["paysIn"],
                    c["outstanding"],
                )
                for c in contracts
            ],
        )
        db.executemany(
            "INSERT INTO invoices VALUES (?,?,?,?,?,?,?,?)",
            [
                (
                    i["id"],
                    i["sellerId"],
                    i["customerId"],
                    i["contractId"],
                    i["issued"],
                    i["due"],
                    i["amount"],
                    i["daysLate"],
                )
                for d in companies
                for i in d["unpaidInvoices"]
            ],
        )
        if db.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("Broken SQLite references")
        if db.execute(
            "SELECT id FROM companies LEFT JOIN aging ON seller_id=id WHERE total IS NULL OR total<>receivables"
        ).fetchone():
            raise ValueError("SQLite receivables mismatch")
