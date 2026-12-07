-- Institutional Finance MIS: SQLite schema (UTF-8, dates stored as ISO-8601 TEXT).
-- Monetary amounts are non-negative integer paise unless a signed journal amount is explicitly allowed.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS departments (
  department_id INTEGER PRIMARY KEY,
  department_code TEXT NOT NULL UNIQUE,
  department_name TEXT NOT NULL,
  active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0,1))
);
CREATE TABLE IF NOT EXISTS locations (
  location_id INTEGER PRIMARY KEY,
  location_code TEXT NOT NULL UNIQUE,
  location_name TEXT NOT NULL,
  city TEXT,
  state TEXT,
  active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0,1))
);
CREATE TABLE IF NOT EXISTS employees (
  employee_id INTEGER PRIMARY KEY,
  employee_code TEXT NOT NULL UNIQUE,
  full_name TEXT NOT NULL,
  department_id INTEGER NOT NULL REFERENCES departments(department_id),
  location_id INTEGER REFERENCES locations(location_id),
  manager_id INTEGER REFERENCES employees(employee_id),
  email TEXT UNIQUE,
  hire_date TEXT NOT NULL CHECK (date(hire_date) IS NOT NULL),
  employment_status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (employment_status IN ('ACTIVE','ON_LEAVE','INACTIVE'))
);
CREATE TABLE IF NOT EXISTS suppliers (
  supplier_id INTEGER PRIMARY KEY,
  supplier_code TEXT NOT NULL UNIQUE,
  legal_name TEXT NOT NULL,
  tax_id TEXT UNIQUE,
  email TEXT,
  phone TEXT,
  location_id INTEGER REFERENCES locations(location_id),
  active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0,1))
);
CREATE TABLE IF NOT EXISTS accounts (
  account_id INTEGER PRIMARY KEY,
  account_code TEXT NOT NULL UNIQUE,
  account_name TEXT NOT NULL,
  account_type TEXT NOT NULL CHECK (account_type IN ('ASSET','LIABILITY','EQUITY','REVENUE','EXPENSE')),
  parent_account_id INTEGER REFERENCES accounts(account_id),
  active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0,1)),
  CHECK (parent_account_id IS NULL OR parent_account_id <> account_id)
);
CREATE TABLE IF NOT EXISTS journals (
  journal_id INTEGER PRIMARY KEY,
  journal_number TEXT NOT NULL UNIQUE,
  journal_date TEXT NOT NULL CHECK (date(journal_date) IS NOT NULL),
  description TEXT NOT NULL,
  source_type TEXT NOT NULL DEFAULT 'MANUAL',
  source_id INTEGER,
  status TEXT NOT NULL DEFAULT 'POSTED' CHECK (status IN ('DRAFT','POSTED','REVERSED')),
  created_by INTEGER REFERENCES employees(employee_id),
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS journal_lines (
  journal_line_id INTEGER PRIMARY KEY,
  journal_id INTEGER NOT NULL REFERENCES journals(journal_id) ON DELETE CASCADE,
  line_number INTEGER NOT NULL CHECK (line_number > 0),
  account_id INTEGER NOT NULL REFERENCES accounts(account_id),
  department_id INTEGER REFERENCES departments(department_id),
  location_id INTEGER REFERENCES locations(location_id),
  description TEXT,
  debit_paise INTEGER NOT NULL DEFAULT 0 CHECK (debit_paise >= 0),
  credit_paise INTEGER NOT NULL DEFAULT 0 CHECK (credit_paise >= 0),
  CHECK ((debit_paise > 0 AND credit_paise = 0) OR (credit_paise > 0 AND debit_paise = 0)),
  UNIQUE (journal_id, line_number)
);
CREATE TABLE IF NOT EXISTS budgets (
  budget_id INTEGER PRIMARY KEY,
  budget_code TEXT NOT NULL UNIQUE,
  fiscal_year TEXT NOT NULL,
  department_id INTEGER NOT NULL REFERENCES departments(department_id),
  account_id INTEGER NOT NULL REFERENCES accounts(account_id),
  location_id INTEGER REFERENCES locations(location_id),
  original_amount_paise INTEGER NOT NULL CHECK (original_amount_paise >= 0),
  created_date TEXT NOT NULL CHECK (date(created_date) IS NOT NULL),
  status TEXT NOT NULL DEFAULT 'APPROVED' CHECK (status IN ('DRAFT','APPROVED','CLOSED')),
  UNIQUE (fiscal_year, department_id, account_id, location_id)
);
CREATE TABLE IF NOT EXISTS budget_revisions (
  revision_id INTEGER PRIMARY KEY,
  budget_id INTEGER NOT NULL REFERENCES budgets(budget_id) ON DELETE CASCADE,
  revision_number INTEGER NOT NULL CHECK (revision_number > 0),
  effective_date TEXT NOT NULL CHECK (date(effective_date) IS NOT NULL),
  revised_amount_paise INTEGER NOT NULL CHECK (revised_amount_paise >= 0),
  reason TEXT NOT NULL,
  approved_by INTEGER REFERENCES employees(employee_id),
  UNIQUE (budget_id, revision_number)
);
CREATE TABLE IF NOT EXISTS invoices (
  invoice_id INTEGER PRIMARY KEY,
  invoice_number TEXT NOT NULL,
  supplier_id INTEGER NOT NULL REFERENCES suppliers(supplier_id),
  department_id INTEGER NOT NULL REFERENCES departments(department_id),
  location_id INTEGER REFERENCES locations(location_id),
  invoice_date TEXT NOT NULL CHECK (date(invoice_date) IS NOT NULL),
  due_date TEXT CHECK (due_date IS NULL OR date(due_date) IS NOT NULL),
  amount_paise INTEGER NOT NULL CHECK (amount_paise >= 0),
  tax_paise INTEGER NOT NULL DEFAULT 0 CHECK (tax_paise >= 0),
  status TEXT NOT NULL DEFAULT 'RECEIVED' CHECK (status IN ('RECEIVED','APPROVED','PART_PAID','PAID','DISPUTED','VOID')),
  description TEXT,
  UNIQUE (supplier_id, invoice_number),
  CHECK (due_date IS NULL OR due_date >= invoice_date)
);
CREATE TABLE IF NOT EXISTS payment_vouchers (
  payment_voucher_id INTEGER PRIMARY KEY,
  voucher_number TEXT NOT NULL UNIQUE,
  voucher_date TEXT NOT NULL CHECK (date(voucher_date) IS NOT NULL),
  supplier_id INTEGER REFERENCES suppliers(supplier_id),
  invoice_id INTEGER REFERENCES invoices(invoice_id),
  department_id INTEGER NOT NULL REFERENCES departments(department_id),
  amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
  payment_method TEXT NOT NULL CHECK (payment_method IN ('BANK_TRANSFER','CHEQUE','CASH','CARD','OTHER')),
  reference_number TEXT,
  status TEXT NOT NULL DEFAULT 'PAID' CHECK (status IN ('DRAFT','APPROVED','PAID','VOID')),
  approved_by INTEGER REFERENCES employees(employee_id),
  CHECK (invoice_id IS NULL OR supplier_id IS NOT NULL)
);
CREATE TABLE IF NOT EXISTS receipt_vouchers (
  receipt_voucher_id INTEGER PRIMARY KEY,
  voucher_number TEXT NOT NULL UNIQUE,
  voucher_date TEXT NOT NULL CHECK (date(voucher_date) IS NOT NULL),
  payer_name TEXT NOT NULL,
  department_id INTEGER REFERENCES departments(department_id),
  account_id INTEGER REFERENCES accounts(account_id),
  amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
  receipt_method TEXT NOT NULL CHECK (receipt_method IN ('BANK_TRANSFER','CHEQUE','CASH','CARD','OTHER')),
  reference_number TEXT,
  status TEXT NOT NULL DEFAULT 'RECEIVED' CHECK (status IN ('DRAFT','RECEIVED','VOID'))
);
CREATE TABLE IF NOT EXISTS bank_transactions (
  bank_transaction_id INTEGER PRIMARY KEY,
  account_id INTEGER NOT NULL REFERENCES accounts(account_id),
  transaction_date TEXT NOT NULL CHECK (date(transaction_date) IS NOT NULL),
  value_date TEXT CHECK (value_date IS NULL OR date(value_date) IS NOT NULL),
  bank_reference TEXT,
  description TEXT NOT NULL,
  direction TEXT NOT NULL CHECK (direction IN ('CREDIT','DEBIT')),
  amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
  matched_payment_voucher_id INTEGER REFERENCES payment_vouchers(payment_voucher_id),
  matched_receipt_voucher_id INTEGER REFERENCES receipt_vouchers(receipt_voucher_id),
  reconciliation_status TEXT NOT NULL DEFAULT 'UNMATCHED' CHECK (reconciliation_status IN ('UNMATCHED','MATCHED','REVIEW')),
  CHECK (matched_payment_voucher_id IS NULL OR matched_receipt_voucher_id IS NULL),
  UNIQUE (account_id, bank_reference)
);
CREATE TABLE IF NOT EXISTS advances (
  advance_id INTEGER PRIMARY KEY,
  advance_number TEXT NOT NULL UNIQUE,
  employee_id INTEGER NOT NULL REFERENCES employees(employee_id),
  department_id INTEGER NOT NULL REFERENCES departments(department_id),
  issue_date TEXT NOT NULL CHECK (date(issue_date) IS NOT NULL),
  due_date TEXT CHECK (due_date IS NULL OR date(due_date) IS NOT NULL),
  amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
  purpose TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN','PART_SETTLED','SETTLED','CANCELLED'))
);
CREATE TABLE IF NOT EXISTS settlements (
  settlement_id INTEGER PRIMARY KEY,
  advance_id INTEGER NOT NULL REFERENCES advances(advance_id),
  settlement_date TEXT NOT NULL CHECK (date(settlement_date) IS NOT NULL),
  amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
  description TEXT NOT NULL,
  evidence_reference TEXT
);
CREATE TABLE IF NOT EXISTS reimbursements (
  reimbursement_id INTEGER PRIMARY KEY,
  claim_number TEXT NOT NULL UNIQUE,
  employee_id INTEGER NOT NULL REFERENCES employees(employee_id),
  department_id INTEGER NOT NULL REFERENCES departments(department_id),
  claim_date TEXT NOT NULL CHECK (date(claim_date) IS NOT NULL),
  expense_date TEXT NOT NULL CHECK (date(expense_date) IS NOT NULL),
  amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
  category TEXT NOT NULL,
  description TEXT,
  status TEXT NOT NULL DEFAULT 'SUBMITTED' CHECK (status IN ('SUBMITTED','APPROVED','REJECTED','PAID')),
  approved_by INTEGER REFERENCES employees(employee_id),
  payment_voucher_id INTEGER REFERENCES payment_vouchers(payment_voucher_id)
);
CREATE TABLE IF NOT EXISTS petty_cash (
  petty_cash_id INTEGER PRIMARY KEY,
  transaction_number TEXT NOT NULL UNIQUE,
  transaction_date TEXT NOT NULL CHECK (date(transaction_date) IS NOT NULL),
  department_id INTEGER NOT NULL REFERENCES departments(department_id),
  custodian_employee_id INTEGER NOT NULL REFERENCES employees(employee_id),
  transaction_type TEXT NOT NULL CHECK (transaction_type IN ('REPLENISHMENT','EXPENSE')),
  amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
  category TEXT NOT NULL,
  description TEXT,
  receipt_reference TEXT
);
CREATE TABLE IF NOT EXISTS audit_observations (
  observation_id INTEGER PRIMARY KEY,
  observation_number TEXT NOT NULL UNIQUE,
  audit_date TEXT NOT NULL CHECK (date(audit_date) IS NOT NULL),
  department_id INTEGER REFERENCES departments(department_id),
  finding TEXT NOT NULL,
  risk_level TEXT NOT NULL CHECK (risk_level IN ('LOW','MEDIUM','HIGH','CRITICAL')),
  status TEXT NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN','IN_PROGRESS','CLOSED','ACCEPTED')),
  owner_employee_id INTEGER REFERENCES employees(employee_id),
  target_date TEXT CHECK (target_date IS NULL OR date(target_date) IS NOT NULL),
  closed_date TEXT CHECK (closed_date IS NULL OR date(closed_date) IS NOT NULL),
  CHECK (closed_date IS NULL OR status IN ('CLOSED','ACCEPTED'))
);

CREATE INDEX IF NOT EXISTS idx_employees_department ON employees(department_id);
CREATE INDEX IF NOT EXISTS idx_invoices_status_due ON invoices(status, due_date);
CREATE INDEX IF NOT EXISTS idx_invoices_supplier_date ON invoices(supplier_id, invoice_date);
CREATE INDEX IF NOT EXISTS idx_journals_date_status ON journals(journal_date, status);
CREATE INDEX IF NOT EXISTS idx_journal_lines_account ON journal_lines(account_id, department_id);
CREATE INDEX IF NOT EXISTS idx_budgets_year_dept ON budgets(fiscal_year, department_id);
CREATE INDEX IF NOT EXISTS idx_bank_transactions_date_recon ON bank_transactions(transaction_date, reconciliation_status);
CREATE INDEX IF NOT EXISTS idx_advances_employee_status ON advances(employee_id, status);
CREATE INDEX IF NOT EXISTS idx_settlements_advance_date ON settlements(advance_id, settlement_date);
CREATE INDEX IF NOT EXISTS idx_reimbursements_status_date ON reimbursements(status, claim_date);
CREATE INDEX IF NOT EXISTS idx_petty_cash_date_dept ON petty_cash(transaction_date, department_id);
CREATE INDEX IF NOT EXISTS idx_audit_observations_status_target ON audit_observations(status, target_date);

CREATE TABLE IF NOT EXISTS budget_revision_requests (request_code TEXT PRIMARY KEY, budget_id INTEGER NOT NULL REFERENCES budgets(budget_id), request_date TEXT NOT NULL, revision_type TEXT NOT NULL, amount_paise INTEGER NOT NULL CHECK(amount_paise>=0), approval_status TEXT NOT NULL, reason TEXT NOT NULL);
