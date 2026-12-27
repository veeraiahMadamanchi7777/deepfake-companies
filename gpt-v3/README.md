# GPT v3 document generator

This folder contains the generator and supplemental JSON for the 2,000 connected companies from [GPT v2](../gpt-v2/dataset/). The PDF and Excel files live exclusively in [deepfake-documents on the gpt-v3 branch](https://github.com/veeraiahMadamanchi7777/deepfake-documents/tree/gpt-v3/gpt-v3). Each company has its own folder. All records and transactions are fictional.

## Reproduce the files

Use Python 3.12 with both repositories checked out side by side. Start in this folder. Choose an empty output folder outside the code repository. Generation rewrites files with the specified names. Use the check-only command for an existing set.

```sh
python -m pip install -r requirements.txt
python source.py
python build.py ../../pilot --first 1 --last 5
python preview.py ../../pilot ../../preview
```

Review the PNGs and contact sheets before the full run. Then use a separate output path.

```sh
python build.py ../../output/gpt-v3
python audit.py ../../output/gpt-v3
```

Use `--first 251 --last 500` with the build command to generate one 250-company batch. Run the following against the published set without rewriting it.

```sh
python build.py ../../deepfake-documents/gpt-v3 --check
python audit.py ../../deepfake-documents/gpt-v3
```

Run checks with Python assertions enabled. The program never pushes by itself. The publication run used eight separate pushes of 250 folders each. [Tools, fonts and licenses](LICENSES.md) lists the software used.

## Where the figures come from

Each company's complete source consists of the unmodified JSON linked in the `source` field of [data](data/) and the supplemental record itself. For example, [co-0000001](data/co-0000001.json) references the [original profile](../gpt-v2/dataset/companies/000/co-0000001.json). Source commit in this repository is `1324839b0084b6fb72ca864fcac15de6b480bee3`.

- `source.py` runs the GPT v2 export checker before making the supplements. Existing IDs, counterparties, sales invoices, personnel, equipment groups, inventory, annual results and the 2025 balance sheet come from GPT v2. The design number cycles from 1 through 8.
- `salesIds` and `billIds` are ordered lists. Position 1 maps to invoice-01 or bill-01. Every selected internal trade is resolved from the seller's invoice. The seller and buyer receive the same ID, issue and due dates, description and amount. The layout follows the company keeping the copy. Samples represent a subset of open items. The Excel party lists cover all business accounts. Consumer purchases settled at sale do not create receivables.
- Each seller has five invoice slots and each buyer has three bill slots. The source population has just 3,696 eligible internal invoice slots across sellers under that cap. Round-robin matching pairs 3,261 of the 6,000 bill slots. Remaining sales are existing invoices to outside accounts. The 2,739 other bills itemize the existing aggregate outside payable using synthetic supplier names, IDs, dates and amounts recorded in `outsideSuppliers`. Whole-dollar splits preserve the annual purchase budget and open balance exactly. When all three bills are internal, the outside amount is still shown in the workbook. No missing street addresses are invented.
- Each order and delivery note links to the first or second bill. The dates and identifiers are synthetic. Delivery is on the issue date and the order precedes it by 4–16 days. One lot represents the complete recorded amount, including services.
- Only the 2025 balance sheet was in the original data. Prior balances scale each asset and liability by the historical sales ratio. Equity equals assets less liabilities. Both financial formats identify these estimates. December 2025 activity uses an invented test bank and TEST account. Payroll, rent, operating outlays and vendor payments follow annual run rates. Synthetic receipts reconcile opening cash to the original closing cash. These figures cannot reconstruct real payment history.
- `layouts.py` prepares the PDF pages. `books.py` writes Excel formulas and their cached results. `build.py` reopens and rasterizes every PDF, compares text with the expected content and reads every sheet through a separate Excel parser. `audit.py` independently reloads outputs, checks the workbooks, recalculates totals, reads invoice references on the PDFs and reconciles internal pairs. No desktop Excel installation is required.
