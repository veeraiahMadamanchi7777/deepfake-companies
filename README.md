# Deepfake companies

2,000 made-up companies with full profiles, for testing apps, marketing and strategy ideas.

**None of these companies are real.** Every company, person, date of birth, customer, supplier, address, phone number and
amount is invented. If a name matches a real business or person, that is by accident. Do not present them as real.

## What is here

- `companies.csv`: the list of all companies. Open it in Excel or Google Sheets.
- `companies/`: one file for each company.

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

All money is in US dollars. Tax numbers start with `00-` and websites end in `.example`, so they cannot be real.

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
