# Deepfake companies

This repository contains two separate collections. [GPT v2](gpt-v2/) includes its own generator and 2,000 connected companies. The description below covers the original collection.

2,000 made-up companies with full profiles, for testing apps, marketing and strategy ideas.

**None of these companies are real.** Every company, person, date of birth, customer, supplier, address, phone number and
amount is invented. If a name matches a real business or person, that is by accident. Do not present them as real.

## What is here

- `companies.csv`: the list of all companies. Open it in Excel or Google Sheets.
- `master/`: start here. The clean master set: 2,355 companies in simple tables.
- `companies/`: one file for each company.
- `questions/`: 104 questions, and a small tool that lets any company answer them.
- `records/`: unpaid invoices, bills, machines and links between companies, for all 2,000. Open them in Excel.
- `documents/`: ready-made PDF and Excel documents for 20 companies.
- `generator/`: the program that makes the records and the documents.

## What each file holds

- The business: what it sells, its history, sites, permits, software and busy season
- People: owners with dates of birth and shares, leaders, and every job with number of people and pay
- Things it owns: machines and vehicles with maker, model, year and value, and stock
- Money: three years of sales, costs and profit, what it owns and owes, and the loan it wants
- Customers and suppliers, with how fast customers pay
- Insurance, risks and lender notes
- `answers`: questions and answers in the owner's own words
- `estimates` and `sources`: what was guessed, and the public pages behind typical prices and pay. A source describes the trade,
  never the made-up company.

All money is in US dollars. Tax numbers start with `00-`, so they cannot be real.
Emails and websites look real, but the companies are not. The web addresses were free when checked in December 2026 (all of the 355
detailed companies, and a sample of 50 from `gpt-v2/`). Someone may own one now, so never send mail to them.

## Generated profiles

Of the 2,000 companies, 355 were already in the collection and 1,645 are
generated variations on 131 profiles across 61 industries. Generated files
start with `sim-`. The first entry in `estimates` identifies the original
profile used for each variation.

Related profiles can share products, equipment, interview wording and
trade references. The source links were inherited without independent
review. For model evaluation, keep each original profile and its variations
in the same split.

Use `id` as the unique key. Two original profiles share tax ID 00-4817263.

## Records and documents

The records match the company files. For example, a company's unpaid invoices add up to what its customers owe it, and
`links.csv` shows which companies here sell to each other: one company's invoice is the other company's bill. All records are at
December 31, 2025. The loan rules in `borrowing_base.csv` are samples, not any real lender's rules.

For each company the generator makes invoices, a customer aging list, a supplier aging list, a machine list, payroll and stock,
financial statements, a loan request and a borrowing base. Every page says "Made-up company. Test data only."

```bash
pip install -r generator/requirements.txt
python generator/make_records.py
python generator/check.py
python generator/make_documents.py abrego-garage-doors
```

For the companies in `gpt-v2/`, run `python generator/records_from_v2.py`, then add `--v2` to the last command.

Run `make_records.py` again after companies are added or changed. To change how a document looks, edit its page in
`generator/templates/`.

The generator uses these open source tools: Faker (MIT license), Jinja2, WeasyPrint and XlsxWriter (BSD licenses).
The font is a smaller copy of Liberation Sans (SIL Open Font License, in `generator/fonts/LICENSE.txt`).
WeasyPrint also needs the free Pango library on your computer.
