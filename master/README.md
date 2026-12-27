# Master set of companies

2,355 made-up companies in one clean form: the 355 detailed profiles from `companies/` and the 2,000 from `gpt-v2/`.
GPT's first 1,645 profiles (`sim-...`) are left out, because `gpt-v2/` replaces them. They are still in `companies/`.

Every table has a `company_id`, which links it to `companies.csv`. Open the CSV files in Excel, or use `master.sqlite`, which
holds the same tables.

| Table | What it holds |
|---|---|
| `companies` | Name, industry, address, tax number, number of people, products |
| `owners` | Who owns it, date of birth, share |
| `jobs`, `employees` | Pay by job for every company; each person's pay for the `gpt-v2` companies |
| `sites`, `machines`, `stock` | Places, equipment and goods, with values |
| `customers`, `suppliers` | Who it sells to and buys from, with an ID when that company is also in this set |
| `yearly_results`, `balance_sheets` | Sales, costs and profit for 2023 to 2025, and what it has and owes |

The master set leaves out the assumptions: health labels, credit scores, loan requests, lending rules, risks and unpaid
invoices. Add those in separate tables that use the same `company_id`, so the facts never change.

A blank maker means the profile did not name one. The files are built by `python generator/make_master.py`, so change a company
in its own file and run that again, not here.
