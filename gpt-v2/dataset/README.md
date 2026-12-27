# Connected company generator

Create a fictional US business population for application testing, demonstrations and accounting exercises. A run creates new identities. It leaves existing company files alone. A name may coincidentally resemble a real person or business. No record represents a real borrower or a verified commercial relationship.

## Run offline

Use Python 3.10 or later. Run the following from the folder that contains `generate.py`. No API key, installed model or third-party runtime package is needed.

```sh
python3 generate.py --count 2000 --seed 42 --out population
python3 verify_exports.py population
python3 -m unittest -v
```

For a smaller set of linked trades, use a fresh output folder.

```sh
python3 generate.py --count 120 --seed 17 --trades farm produce grocery restaurant bakery freight --out food
```

The generator validates before publishing files and refuses to overwrite a folder. Each run is a separate population. IDs are unique within a run and repeat across runs. Keep the seed, count, selected trades, source files and Python version together for reproducibility. This in-memory version accepts up to 10,000 profiles per run. Very narrow trade selections may exhaust the generic name pool. Small or single-trade samples may lack reciprocal trade or concentrated customers.

## Where to start

- `companies.csv` indexes profiles, including annual sales, profit, staff count, open receivables and overdue dollars. Follow the relative file path for the detailed JSON.
- `companies.sqlite` holds company, staff, ownership, facility, asset, sales, customer, contract and invoice tables. Try the read-only queries in `examples.sql`. The views are `aging`, `major_customers` and `reciprocal_trade`.
- `contracts.csv` contains one annual agreement per directed pair of companies. `unpaid_invoices.csv` contains every open invoice. Do not add an annual contract amount to its unpaid invoices. The invoices are included in that amount.
- `summary.json` reports population counts. `verify_exports.py` reloads the JSON and compares the CSV and SQLite records. It also checks trade mirrors, monthly capacity, payroll, assets, earnings, invoice aging and balance sheets.

## How the model works

1. Each metro gets a mix of trades. The mix is balanced for testing and does not estimate industry prevalence. `trades.psv` defines each production or service unit, staff mix, annual output per lead worker, major assets, useful life, seasonal peaks, purchasing mix, commercial sales share, likely vendors and operating checks. `locations.csv` supplies illustrative rents, wage floors and local area codes. NAICS codes are illustrative classifications.
2. Each business has one leased site, working owners and full-year employees. `staff.employees[].managerId` references a local employee. Owners and leaders reference employees already included in payroll. Sum individual annual pay or job `totalPay` for exact totals. Job averages are rounded. The site and responsible employee connect assets to the business. Asset values use straight-line depreciation with 10% residual value. The model records asset groups rather than serial numbers.
3. Staff and equipment scale together. A hotel sells room nights, a freight carrier sells loaded miles and a software shop sells engineering hours. Quotes cover estimated operating costs at normal utilization plus a target margin. Actual volume, seasonality and input costs vary. Each month's sales are rounded to dollars from units times `priceCents` divided by 100. Purchased inputs are direct costs. Payroll, benefits, rent, depreciation, overhead and interest are other costs. Profit is before tax. The two earlier years are estimates derived from 2025, not independently simulated ledgers.
4. Buyers select plausible suppliers locally, with remote options for selected trades. Each internal contract appears in both the seller's `customers` and the buyer's `suppliers`. A reverse sale has a separate contract. The buying budget and available commercial sales limit every match. A sufficiently large buyer may take 30–60% of a smaller supplier's total annual sales. The share denominator includes consumers.
5. `ext-` IDs represent outside customers without company profiles. Consumers settle at sale. Remaining third-party purchases and payables are aggregated under `operations.externalMarket`. Customer records already include outside business accounts. The external summary is a breakdown, not an additional source of revenue.
6. Open invoices are fully unpaid at 2025-12-31. Dates use ISO format. Days late equal the positive part of the snapshot date minus the due date. Zero includes items due today. Sum `unpaidInvoices[].amount` to obtain `balance.owedByCustomers`. The four aging buckets add to that total. The last three add to overdue. The internal buyer keeps the same IDs in `payableInvoiceIds`. These invoices plus outside payables equal `balance.owedToSuppliers`. Payment lags estimate annual collection behavior. The snapshot excludes settled invoices and partial payments.
7. A loss exceeding 8.5% of sales or negative book equity is classified as `serious`. Remaining firms with pre-tax margin below 2.5% are `problem`. Others are `healthy`. For every flagged firm, the diagnosis and interview cite the loss, low margin or balance-sheet deficit and summarize collection exposure. Equity is the difference between assets and liabilities. These labels are scenario rules, unsuitable for real lending decisions.

## Data source and assumptions

The bundled wage extract comes from [BLS Occupational Employment and Wage Statistics, May 2025](https://www.bls.gov/oes/tables.htm). It uses the [national](https://www.bls.gov/oes/special-requests/oesm25nat.zip) and [state](https://www.bls.gov/oes/special-requests/oesm25st.zip) cross-industry spreadsheets. The SOC code identifies the occupation. The simulation draws around the 25th percentile, median and 75th percentile with adjustments for experience, employer variation and assumed hiring floors. A missing state occupation falls back to the US row. Missing quartiles use 82% and 125% of the median. Each employee records the selected wage area. Wage data approximates compensation for working owners as well. Hiring floors are modeling assumptions, not legal minimum wage guidance.

Only wage benchmarks come from BLS. Commercial terms, activity and assets, rent, prices, credit scores, interview wording, permit prompts and financial histories are fictional assumptions. The generator uses structured rules, so related companies can have similar language. Do not treat the data as evidence about real companies, fraud or default risk. For predictive exercises, remove labels and their direct explanations from model inputs.

To rebuild the extract only, install openpyxl, unpack the two linked spreadsheets, and run `python3 import_wages.py national_M2025_dl.xlsx state_M2025_dl.xlsx`. Generation and validation use the Python standard library.
