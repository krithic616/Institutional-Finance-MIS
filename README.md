# Institutional Finance MIS — fictional portfolio project

**A reproducible educational simulation for accounts, budgeting, financial records and reporting.** This is a portfolio project using fictional information; it is not an official Indian Institute of Astrophysics system, financial record, or approved institutional procedure. All names and contact details are synthetic and use the reserved `example.invalid` domain. INR values, approval thresholds, tax examples, and accounting policies are configurable illustrations only. Nothing here asserts compliance with GFR, GST, TDS, or other statutory or government accounting requirements.

## Project snapshot

The repository includes a deterministic FY 2025–2026 synthetic dataset, paired demo and blank Excel workbooks, SQLite reporting database, offline HTML dashboard, editable Word documents, 20 purpose-specific financial forms, and QA outputs. The V2 rebuild script refreshes the database and dashboard from the retained source CSVs; it preserves the delivered workbooks, documents and diagrams. The detailed records are designed for practice and demonstrate a simplified double-entry model. Monetary values in CSV workbooks use INR to two decimals; SQLite journal amounts use integer paise.

| Dataset | Expected rows |
| --- | ---: |
| Departments / locations | 8 / 5 |
| Employees / suppliers | 150 / 75 |
| Chart of accounts | 60 |
| Budget allocations | 240 |
| Journal headers / lines | 5,000 / 10,000 |
| Supplier invoices / payment vouchers / receipt vouchers | 1,200 / 1,000 / 500 |
| Bank statement items | 2,500 |
| Advances / settlements / reimbursements / petty-cash entries | 300 / 100 / 250 / 200 |
| Audit observations | 150 |

The exact generated row totals are also saved to `datasets/dataset_manifest.json`.

## Quick start

Python 3.10+ is recommended. Install free dependencies with `python -m pip install -r requirements.txt`. Then run:

```bash
python generate_project.py
python testing/run_qa.py
```

Open `dashboard/index.html` directly in a modern browser; it is intended to work offline. Open `workbooks/institutional_finance_demo.xlsx` to review the populated sample and `workbooks/institutional_finance_blank_template.xlsx` to begin an empty practice file. LibreOffice is an optional free spreadsheet recalculation/rendering tool. The SQLite database can be opened with the `sqlite3` CLI or any SQLite viewer.

## Accounting model and conventions

Each posted journal header has two or more linked journal lines; every entry in this simulation balances by construction. Journal line monetary values are integer paise in SQL. Expenses and assets normally carry debit balances; liabilities, income, and accumulated fund normally carry credit balances. The reporting queries display signed debit/credit measures explicitly. An invoice is accrued once as expense/asset and payable; paying it settles the payable, and is not a second expense. Budget commitment, accounting expenditure, and cash payment are separate concepts. Approvals/status fields in generated source registers are illustrative and not legal or institutional determinations.

Budget actuals should be interpreted from posted eligible expense entries; committed expenditure is a separate outstanding commitment measure. Cash and bank balances depend on included opening balances and transactions; do not treat a filtered subset as a full institution-wide balance. Dashboard metric definitions document relevant filter scope.

## Architecture and structure

```text
Institutional-Finance-MIS/
├── generate_project.py             # one-command orchestration
├── generate_datasets.py            # deterministic CSV/JSON generator
├── datasets/                       # generated synthetic source data
├── database/                       # SQLite schema, seed/import utility, ERD
├── sql/                            # distinct executable reporting examples
├── workbooks/                      # demo and blank Excel workbooks
├── dashboard/                      # offline browser dashboard and bundled data
├── documentation/                  # report, procedures, manual, interview guide
├── templates/                      # 20 individually structured editable forms
├── screenshots/                    # authentic browser screenshots when captured
└── testing/                        # automated QA code, reports, machine results
```

See each component's README for implementation notes and known limitations. Relative links are used throughout this repository.

## Main files and screenshots

Download the [demo workbook](workbooks/institutional_finance_demo.xlsx), [clean blank workbook](workbooks/institutional_finance_blank_template.xlsx), [SQLite database](database/institutional_finance.db), [standalone schema](database/schema.sql), [40 reporting queries](sql/reports.sql), and [offline dashboard](dashboard/index.html). The editable [project report](documentation/project_report.docx), [18-procedure SOP](documentation/sop.docx), [user manual](documentation/user_manual.docx), [interview guide](documentation/interview_prep.docx), and [20 Word templates](templates/) are included. The [Mermaid ERD](database/erd.mmd) and [rendered PNG](database/erd.png) are provided. Download the repository as a ZIP from GitHub if a complete bundle is needed.

The screenshots below were captured from the local browser dashboard and the workbook's actual `Read Me` sheet rendered by LibreOffice; they are not stock images or mockups.

![Dashboard desktop screenshot](screenshots/dashboard_desktop.png)

![Dashboard mobile screenshot](screenshots/dashboard_mobile.png)

![Workbook demo Read Me sheet](screenshots/workbook_demo_home.png)

## Selected SQL examples

The scripts in `sql/reports.sql` are intended to be executable independently against the supplied SQLite schema. Examples include posted journal balance validation, monthly and department expense summaries, budget utilization and overspend alerts, payable aging and partial payments, voucher duplicates, cash/bank reconciliation exceptions, advance aging, reimbursement queues, audit aging, and consolidated monthly MIS. See `sql/README.md` for run instructions and the complete query index.

## Quality assurance

`testing/run_qa.py` writes observed outcomes into `testing/qa_report.md`, `testing/qa_report.pdf`, `testing/qa_results.json`, and `testing/qa_summary.txt`. The V2 recorded run includes database, journal, SQL, budget revision, workbook package and browser HTML-content checks. Native workbook recalculation and direct file navigation were not verified in this run. Remaining unverified items are listed in the report; these results are not an external audit or compliance certification.

## Limitations

This is a simplified training model, not production financial software. Generated transaction streams are synthetic; cross-register linkages and reconciliations are educational examples and may not encode every real-world posting or approval rule. Excel formulas are bounded to 10,000 rows; the 34 sheet labels are workbook-specific rather than identical to every originally requested worksheet name. Several workbook reporting tabs are input/report templates rather than fully automated outputs. The V2 dashboard presents 17 explicitly scoped KPI cards and 10 charts. Commitments are unavailable because no commitment register exists; cash/bank values are net journal movements, not opening-inclusive balances. Source registers are not fully reconciled. The budget balance excludes unknown commitments and is not certified available spending authority. No tax, payroll, procurement, grant, statutory, or government-policy advice is provided.

## Educational disclaimer

This fictional portfolio sample is for learning and demonstration only. It is not sponsored by, endorsed by, or operated by the Indian Institute of Astrophysics. It contains no real employee, vendor, bank, grant, or institutional financial data. Verify all real-world accounting, procurement, tax, audit, and approval requirements with authoritative sources and qualified personnel.
