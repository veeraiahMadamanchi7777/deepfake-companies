# Task: a general master set of 100,000 made-up US companies

This is the full task. It replaces every earlier message about gpt-v3.

Work on a new branch named `gpt-v3`, in a new folder named `gpt-v3`. Do not change `main` or any existing file or folder.
Read [the sector and story guide](gpt-v3-sectors.md), which is part of this task, then `master/README.md`, `gpt-v2/`, `companies/` and `questions/` first.

## Goal

Realistic made-up US companies that can be used for anything: testing apps, sales, marketing, HR, finance, strategy. Facts only.
Do not design them around one use. No status labels, credit scores, loan requests, lender notes, unpaid invoices or predictions.
The ordinary bank loans a company has are facts, so keep those.

## Order of work. Stop after each step until the owner says go.

1. **20 companies**, from 20 different industries. Read all 20 yourself and fix what looks fake.
2. **2,000 companies**, with every check below passing, and their documents.
3. **100,000 companies**, from the same generator. No documents for these; make those only for companies the owner names.

## The mix

| Kind of company | Of 2,000 | Of 100,000 | What gpt-v2 has today |
|---|---|---|---|
| Manufacturing | 240 | 12,000 | 5 kinds |
| Professional services: law, consulting, engineering, marketing, accounting, design, research | 240 | 12,000 | 6 kinds |
| Construction and building trades | 200 | 10,000 | 5 kinds |
| Shops and online stores | 200 | 10,000 | groceries only |
| Health and care: clinics, home care, labs, pharmacies, elder care | 190 | 9,500 | 3 kinds |
| Personal and repair services: salons, gyms, car repair, pet care, funeral homes | 150 | 7,500 | 3 kinds |
| Hotels, restaurants, catering and bars | 150 | 7,500 | 2 kinds |
| Wholesale and distribution | 140 | 7,000 | produce only |
| Business support: staffing, cleaning, security, waste, call centers, travel, events | 130 | 6,500 | 3 kinds |
| Transport, warehousing and logistics | 90 | 4,500 | 2 kinds |
| Real estate and rental | 80 | 4,000 | none |
| Finance and insurance: agencies, brokers, advisers, credit unions | 60 | 3,000 | none |
| Farming, fishing and forestry | 40 | 2,000 | greenhouses only |
| Entertainment, sport and arts | 30 | 1,500 | none |
| Software products, media, publishing and telecom | 30 | 1,500 | none |
| Private schools, training and tutoring | 20 | 1,000 | childcare only, counted under health |
| Mining, oil, gas, power and water | 10 | 500 | none |

- Use at least 250 industries in the 2,000 and at least 600 in the 100,000. Give each its NAICS code.
- Sizes: about 55% have 1 to 19 people, 28% have 20 to 99, 13% have 100 to 499, 4% have 500 to 5,000.
- Ages: from first-year startups to companies more than 100 years old.
- Kinds of owner: families, partners, single owners, investors, employee-owned, franchises, nonprofits and small groups with a
  parent company and its subsidiaries.
- Places: all 50 states, 250+ cities in the 2,000 and 2,000+ in the 100,000, including small towns.

## What every company must have

Name, industry, story, addresses with ZIP codes, contacts, opening hours, social media names, languages, owners (birth date, share,
background), managers, every employee with job and pay, products or services with prices, customers, suppliers, competitors, sites,
machines and vehicles, stock, software, permits, insurance, bank loans, 3 years of results with a balance sheet each year, history,
risks, plans for 3 years, staff benefits, how it finds workers, safety record, union or not, who takes over, quality checks,
warranty, complaints or disputes, tax status, what went wrong recently, how this year is going, and 15 or more questions with answers.

Service companies also need: contract length, active clients, how many clients stay each year, how busy their people are, and
certificates. Do not give them stock or heavy machines they would not have.

## Problems in gpt-v2 to fix

1. 32 industries with 62 or 63 companies each, 20 cities, 18 states.
2. Half the companies have sales under $3 million, and the largest is about $26 million.
3. Ordinary names that could match a real business. Use rare, invented names, also for customers, suppliers and banks.
4. No ZIP codes, repeated street names, and only 4 banks. Use at least 40 banks, and 300 in the large set.
5. One rented site for every company. Vary the number of sites, and rented and owned. Show owned property on the balance sheet.
6. Every machine has the maker "Unspecified", and there are only 36 machine names. Give each an invented maker, a model, year,
   condition, value and a serial number starting with TEST.
7. Only 2 stock names. Give real item names, quantities and costs.
8. Owners have government job titles, such as "Maids and Housekeeping Cleaners". Use real titles.
9. "Other debts" and "other assets" are always zero.
10. 2023 and 2024 were worked out backwards from 2025. Build 2023 first. Each year follows from the last.
11. Every company's year ends on December 31. Let about 10% differ.
12. History is only sales figures. Write a real story: why the owner started, the first customer, a hard time, a big change, today.
13. Risks, permits, insurance, work steps and answers repeat across companies. Write them from each company's own facts.

## Rules

- Keep the gpt-v2 JSON field names. List any new fields.
- Every sale between two companies in the set appears on both sides with the same amount.
- Everything adds up: assets equal debts plus the owners' part, sales minus costs equal profit, and staff, pay, machines, stock and
  property equal their totals.
- Company names, owner names, IDs and tax numbers never repeat. Tax numbers start with 00. Phones use 555-01xx, so in the large set
  a phone number may repeat.
- Emails and websites look normal, such as office@redfishbayscaffold.com. Never use `.example`. Build them from the rare company name
  plus a word for the business, so they do not match a real company. Vary the first part: info, sales, office, or a person's name.
  Save a list of all the web addresses, so they can be checked later. Never send mail to them.
- Addresses look normal: street number, street, suite if any, real city, state and a ZIP code that belongs to that city.
- No real companies or people.
- The same seed gives the same files. No internet or API calls. Use only open source tools with a free license, and list them.

## For 100,000 companies

- gpt-v2 stops at 10,000 and its files would take about 5 GB. Work in batches, so memory stays under 8 GB, and let companies in
  different batches trade with each other.
- Save compressed files of up to 1,000 companies, plus one index table and one SQLite file. Do not make 100,000 separate files.
- Group the files by sector, in parts of at most 1 GB, so each part can go in its own repo if the owner wants that.
- Commit the generator, the 2,000 and the index. Do not commit the full 100,000. Report the size of each part, the most memory
  used and the time taken, then ask the owner where to keep it.

## Documents, for the 2,000

Put them in the `deepfake-documents` repo, on a branch named `gpt-v3`, in a folder named `gpt-v3`, with one folder for each company ID.

- PDF: 5 sales invoices, 3 supplier bills, 2 purchase orders, 2 delivery notes or signed work reports, 1 bank statement, 3 years of
  results, and a company profile.
- Excel: employees and pay, machines, stock if any, customers, suppliers.
- Everything matches the company file. When two companies trade, the seller's invoice and the buyer's bill are the same document.
- At least 8 page designs. Every page and sheet says "Made-up company. Test data only." Account numbers start with TEST.
- Under 500 MB in total and 5 MB a file. You may start from `generator/` in this repo.
- Make 5 companies first, turn the pages into pictures and look at them.

## Checks

Write a separate checker that reads only the finished files, tests every point above and prints the count for each. Also:

- Every company answers all the questions in `questions/questions.csv` from its own facts.
- No two companies share the same story. No sentence, ignoring names and numbers, appears in more than 1% of companies.
- Compare 50 random companies side by side and report how many feel alike.

Finish each step with a table: the point, fixed or not, and the count that proves it. Be honest about anything unfinished.
