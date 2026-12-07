# SQLite database

`schema.sql` defines the relational model, constraints, indexes and foreign keys. The full project build produces `institutional_finance.db` from the deterministic FY 2025–2026 CSV bundle with `import_datasets.py`; from the repository root run:

```bash
python3 generate_datasets.py
python3 database/import_datasets.py
```

The importer is rerunnable and loads the full requested row counts. It converts CSV INR rupees to integer paise, normalizes stable string IDs into integer primary keys, resolves foreign keys, runs `PRAGMA foreign_key_check`, and rejects unbalanced posted journals. The CSV records remain the readable source dataset. Use `sqlite3 database/institutional_finance.db` or another SQLite client to explore the database.

`seed.py` is a deliberately small, standalone schema smoke-test fixture for trying the schema without generating the complete dataset; it is not the database delivered by the full project build. For the complete fixture, use `import_datasets.py`.

Table/column names, precision, statuses, joins and dates are described in `schema.sql` and `sql/README.md`. Journal balance is validated through construction, QA and reporting queries rather than a SQLite write-time trigger. Source IDs and timestamps not represented by the simplified relational schema remain in the generated CSV files. All records are fictional educational examples, not an official institutional accounting database or compliance assertion.
