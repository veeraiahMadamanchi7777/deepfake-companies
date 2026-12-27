# Connected companies review set

This folder contains a separate, fictional population as of December 31, 2025. Its IDs apply only inside this folder. The files at the repository root describe the earlier population. The root documents do not belong to these companies.

- [Generator source, wage benchmarks and tests](generator/)
- [Company index](dataset/companies.csv) and [2,000 JSON profiles](dataset/companies/)
- [Contracts](dataset/contracts.csv) and [unpaid invoices](dataset/unpaid_invoices.csv)
- [SQLite database](dataset/companies.sqlite), [example queries](dataset/examples.sql) and [run totals](dataset/summary.json)

## Verify this snapshot

From the repository root with Python 3.10 or later, run the following commands.

```sh
cd gpt-v2/generator
python3 -m unittest -v
python3 verify_exports.py ../dataset
```

To generate a fresh copy, run `python3 generate.py --count 2000 --seed 42 --out population` in the generator folder. The published sample used Python 3.12.14.

## Compare invoices

Of the 50,423 open invoices, 16,979 are between two companies in this population. Their balances total $92,786,911. The other 33,444 are owed by outside customers. The 236 reciprocal pairs count company pairs with contracts in both directions. One pair can have several invoices.

Run this query against the SQLite file to separate internal and outside invoices by matching customer IDs.

```sql
SELECT CASE WHEN buyer.id IS NULL THEN 'outside' ELSE 'internal' END AS customer_type,
       COUNT(*) AS open_invoices, SUM(i.amount) AS dollars_owed
FROM invoices AS i
LEFT JOIN companies AS buyer ON buyer.id = i.customer_id
GROUP BY 1;
```
