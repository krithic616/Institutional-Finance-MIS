#!/usr/bin/env python3
"""Initialize and populate a small reproducible Institutional Finance MIS SQLite database.

Usage: python3 database/seed.py [database_path]
The default database is database/institutional_finance.db. Re-running is idempotent:
synthetic rows are inserted only when the database has no departments.
"""
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parent
DB_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "institutional_finance.db"
SCHEMA = ROOT / "schema.sql"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

with sqlite3.connect(DB_PATH) as con:
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA.read_text(encoding="utf-8"))
    if con.execute("SELECT COUNT(*) FROM departments").fetchone()[0] == 0:
        con.executescript("""
        INSERT INTO departments VALUES (1,'FIN','Finance',1),(2,'OPS','Operations',1),(3,'IT','Information Technology',1);
        INSERT INTO locations VALUES (1,'HQ','Head Office','Mumbai','Maharashtra',1),(2,'PUN','Pune Office','Pune','Maharashtra',1);
        INSERT INTO employees (employee_id,employee_code,full_name,department_id,location_id,manager_id,email,hire_date,employment_status) VALUES
          (1,'E001','Asha Rao',1,1,NULL,'asha.rao@example.test','2020-04-01','ACTIVE'),
          (2,'E002','Kabir Shah',2,2,1,'kabir.shah@example.test','2021-06-15','ACTIVE'),
          (3,'E003','Meera Iyer',3,1,1,'meera.iyer@example.test','2022-01-10','ACTIVE');
        INSERT INTO suppliers VALUES (1,'S001','Acme Office Supplies','TEST-GST-001','billing@acme.example.test','0000000001',1,1),
          (2,'S002','Northstar Systems','TEST-GST-002','ap@northstar.example.test','0000000002',2,1);
        INSERT INTO accounts VALUES (1,'1000','Operating Bank','ASSET',NULL,1),(2,'2000','Accounts Payable','LIABILITY',NULL,1),
          (3,'4000','Service Revenue','REVENUE',NULL,1),(4,'6100','Office Supplies Expense','EXPENSE',NULL,1),
          (5,'6200','Technology Expense','EXPENSE',NULL,1),(6,'1010','Petty Cash','ASSET',1,1);
        INSERT INTO budgets VALUES (1,'B-FIN-2026','FY2026',1,4,1,12000000,'2026-04-01','APPROVED'),
          (2,'B-OPS-2026','FY2026',2,4,2,8000000,'2026-04-01','APPROVED'),
          (3,'B-IT-2026','FY2026',3,5,1,25000000,'2026-04-01','APPROVED');
        INSERT INTO budget_revisions VALUES (1,3,1,'2026-08-01',27500000,'Approved infrastructure refresh',1);
        INSERT INTO invoices VALUES (1,'AC-104',1,2,2,'2026-10-03','2026-11-02',250000,45000,'APPROVED','Office stationery'),
          (2,'NS-88',2,3,1,'2026-11-15','2026-12-15',1200000,216000,'RECEIVED','Network equipment'),
          (3,'AC-119',1,1,1,'2026-09-10','2026-10-10',90000,16200,'PAID','Finance forms');
        INSERT INTO payment_vouchers VALUES (1,'PV-2026-001','2026-10-20',1,3,1,106200,'BANK_TRANSFER','UTR-10001','PAID',1);
        INSERT INTO receipt_vouchers VALUES (1,'RV-2026-001','2026-11-01','Training participant',1,3,500000,'BANK_TRANSFER','UTR-20001','RECEIVED');
        INSERT INTO bank_transactions VALUES (1,1,'2026-10-20','2026-10-20','UTR-10001','Supplier payment','DEBIT',106200,1,NULL,'MATCHED'),
          (2,1,'2026-11-01','2026-11-01','UTR-20001','Training fee received','CREDIT',500000,NULL,1,'MATCHED'),
          (3,1,'2026-11-28','2026-11-28','CHG-301','Monthly bank fee','DEBIT',2500,NULL,NULL,'UNMATCHED');
        INSERT INTO advances VALUES (1,'ADV-2026-01',2,2,'2026-10-05','2026-11-05',300000,'Regional travel','PART_SETTLED'),
          (2,'ADV-2026-02',3,3,'2026-11-20','2026-12-20',150000,'Conference travel','OPEN');
        INSERT INTO settlements VALUES (1,1,'2026-10-29',125000,'Hotel and rail receipts','EXP-TRAVEL-01');
        INSERT INTO reimbursements VALUES (1,'CLM-2026-001',2,2,'2026-11-05','2026-10-30',42000,'TRAVEL','Local transit','APPROVED',1,NULL),
          (2,'CLM-2026-002',3,3,'2026-11-25','2026-11-22',18500,'SUPPLIES','Adapter and cables','SUBMITTED',NULL,NULL);
        INSERT INTO petty_cash VALUES (1,'PC-2026-001','2026-11-03',2,2,'EXPENSE',3200,'POSTAGE','Courier charges','RCPT-701'),
          (2,'PC-2026-002','2026-11-10',1,1,'REPLENISHMENT',20000,'CASH_FLOAT','Float replenishment','BANK-REPL-02'),
          (3,'PC-2026-003','2026-11-14',1,1,'EXPENSE',1450,'REFRESHMENTS','Meeting refreshments','RCPT-812');
        INSERT INTO audit_observations VALUES (1,'AUD-2026-001','2026-10-12',2,'Two supporting receipts missing from sampled claims','MEDIUM','IN_PROGRESS',2,'2026-12-31',NULL),
          (2,'AUD-2026-002','2026-09-30',1,'Monthly bank reconciliation completed late','LOW','CLOSED',1,'2026-10-31','2026-10-22'),
          (3,'AUD-2026-003','2026-11-18',3,'Unapproved access review evidence not retained','HIGH','OPEN',3,'2026-12-20',NULL);
        INSERT INTO journals (journal_id,journal_number,journal_date,description,source_type,source_id,status,created_by) VALUES
          (1,'J-2026-001','2026-10-20','Supplier invoice payment','PAYMENT',1,'POSTED',1),
          (2,'J-2026-002','2026-11-01','Training fee receipt','RECEIPT',1,'POSTED',1),
          (3,'J-2026-003','2026-11-03','Courier petty cash expense','PETTY_CASH',1,'POSTED',2);
        INSERT INTO journal_lines (journal_id,line_number,account_id,department_id,location_id,description,debit_paise,credit_paise) VALUES
          (1,1,2,1,1,'Settle supplier payable',106200,0),(1,2,1,1,1,'Bank payment',0,106200),
          (2,1,1,1,1,'Training income received',500000,0),(2,2,3,1,1,'Training income',0,500000),
          (3,1,4,2,2,'Courier expense',3200,0),(3,2,6,2,2,'Petty cash used',0,3200);
        """)
    # Check the structural double-entry invariant for posted synthetic journals.
    bad = con.execute("SELECT j.journal_number FROM journals j JOIN journal_lines l USING(journal_id) WHERE j.status='POSTED' GROUP BY j.journal_id HAVING SUM(l.debit_paise) <> SUM(l.credit_paise)").fetchall()
    if bad:
        raise RuntimeError(f"Unbalanced posted journal(s): {bad}")
print(f"Database ready: {DB_PATH}")
