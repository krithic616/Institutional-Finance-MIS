# Institutional Finance MIS reporting queries

`reports.sql` contains 40 standalone, labeled SQLite `SELECT` queries. It is designed for `database/schema.sql` and can be executed unchanged when tables are empty or populated. The queries return empty result sets where applicable on a fresh empty database; aggregate reports still return rows only where their driving dimension table has rows.

## Run

From the repository root:

```sh
sqlite3 finance.db < database/schema.sql
python3 database/seed.py finance.db  # optional deterministic synthetic sample
sqlite3 -header -column finance.db < sql/reports.sql
```

To use Python's built-in SQLite instead of the SQLite CLI, execute the schema and seed with `database/seed.py`; report statements are separated by semicolons and can be run with `sqlite3.Connection.execute` individually. The report file is read-only SQL.

## Conventions

All monetary columns and report amounts are **integer paise**; divide by 100 in a presentation layer to show rupees. Dates are ISO `YYYY-MM-DD` text. Aging and overdue-observation reports use the fixed date `2026-12-07` for reproducible results; change that literal when intentionally running a different as-of report. Budget utilization considers posted journal debits to accounts classified `EXPENSE`; its fiscal-year match assumes the final four characters of `fiscal_year` are the calendar year (for example `FY2026`). Voucher cash flow summarizes vouchers recorded as paid/received, not bank-cleared cash.

R04, R19, R21, R25, R28, R30, R35, R36, and R37 are exception-oriented reports; zero rows means no records meet the specific query predicate in the current dataset, not proof of legal, policy, accounting, or regulatory compliance. R04 checks balance only for posted journals having at least one line; no database trigger enforces journal balancing at write time. Other outputs are management summaries and should be interpreted with local accounting policies and validated source records.
