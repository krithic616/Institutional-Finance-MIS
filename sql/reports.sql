-- Institutional Finance MIS reports. Each labeled block is one standalone SQLite SELECT.
-- Amounts are integer paise; divide by 100 only in a presentation layer for rupees.

-- R01: Active employee headcount by department
SELECT d.department_code, d.department_name, COUNT(e.employee_id) AS active_employee_count
FROM departments d LEFT JOIN employees e ON e.department_id=d.department_id AND e.employment_status='ACTIVE'
GROUP BY d.department_id ORDER BY d.department_name;

-- R02: Supplier directory and open invoice count
SELECT s.supplier_code, s.legal_name, s.active, COUNT(CASE WHEN i.status IN ('RECEIVED','APPROVED','PART_PAID','DISPUTED') THEN i.invoice_id END) AS open_invoice_count
FROM suppliers s LEFT JOIN invoices i ON i.supplier_id=s.supplier_id
GROUP BY s.supplier_id ORDER BY s.legal_name;

-- R03: Account hierarchy and account classification
SELECT a.account_code, a.account_name, a.account_type, p.account_code AS parent_account_code, a.active
FROM accounts a LEFT JOIN accounts p ON p.account_id=a.parent_account_id ORDER BY a.account_code;

-- R04: Posted journal balance check (only unbalanced posted journals appear)
SELECT j.journal_number,j.journal_date,SUM(l.debit_paise) AS debits_paise,SUM(l.credit_paise) AS credits_paise,SUM(l.debit_paise)-SUM(l.credit_paise) AS imbalance_paise
FROM journals j JOIN journal_lines l USING(journal_id) WHERE j.status='POSTED'
GROUP BY j.journal_id HAVING SUM(l.debit_paise)<>SUM(l.credit_paise) ORDER BY j.journal_date;

-- R05: Journal activity totals by calendar month
SELECT strftime('%Y-%m',j.journal_date) AS journal_month,COUNT(DISTINCT j.journal_id) AS journal_count,SUM(l.debit_paise) AS debit_total_paise,SUM(l.credit_paise) AS credit_total_paise
FROM journals j LEFT JOIN journal_lines l USING(journal_id) GROUP BY strftime('%Y-%m',j.journal_date) ORDER BY journal_month;

-- R06: Account-level posted ledger activity
SELECT a.account_code,a.account_name,a.account_type,COALESCE(SUM(l.debit_paise),0) AS debits_paise,COALESCE(SUM(l.credit_paise),0) AS credits_paise
FROM accounts a LEFT JOIN journal_lines l ON l.account_id=a.account_id LEFT JOIN journals j ON j.journal_id=l.journal_id AND j.status='POSTED'
WHERE l.journal_line_id IS NULL OR j.journal_id IS NOT NULL GROUP BY a.account_id ORDER BY a.account_code;

-- R07: Budget current approved amount after latest effective revision
WITH latest AS (SELECT budget_id,revised_amount_paise,ROW_NUMBER() OVER(PARTITION BY budget_id ORDER BY effective_date DESC,revision_number DESC) AS rn FROM budget_revisions)
SELECT b.budget_code,b.fiscal_year,d.department_name,a.account_code,COALESCE(l.revised_amount_paise,b.original_amount_paise) AS current_budget_paise
FROM budgets b JOIN departments d USING(department_id) JOIN accounts a USING(account_id) LEFT JOIN latest l ON l.budget_id=b.budget_id AND l.rn=1 ORDER BY b.fiscal_year,d.department_name;

-- R08: Budget revision history, newest first
SELECT b.budget_code,r.revision_number,r.effective_date,r.revised_amount_paise,r.reason,e.full_name AS approved_by
FROM budget_revisions r JOIN budgets b USING(budget_id) LEFT JOIN employees e ON e.employee_id=r.approved_by ORDER BY b.budget_code,r.revision_number DESC;

-- R09: Budget utilization from posted expense journal debits against latest budget
SELECT *,budget_paise-posted_spend_paise AS remaining_paise FROM (SELECT b.fiscal_year,d.department_name,a.account_name,b.location_id,
COALESCE((SELECT revised_amount_paise FROM budget_revisions r WHERE r.budget_id=b.budget_id ORDER BY effective_date DESC,revision_number DESC LIMIT 1),b.original_amount_paise) AS budget_paise,
COALESCE((SELECT SUM(l.debit_paise-l.credit_paise) FROM journal_lines l JOIN journals j USING(journal_id) WHERE j.status='POSTED' AND l.department_id=b.department_id AND l.account_id=b.account_id AND l.location_id=b.location_id AND j.journal_date>=substr(b.fiscal_year,1,4)||'-04-01' AND j.journal_date<=substr(b.fiscal_year,-4)||'-03-31'),0) AS posted_spend_paise
FROM budgets b JOIN departments d USING(department_id) JOIN accounts a USING(account_id) ) ORDER BY fiscal_year,department_name;

-- R10: Invoice aging buckets as of 2026-12-07 (fixed reporting date for reproducibility)
SELECT CASE WHEN due_date IS NULL THEN 'NO_DUE_DATE' WHEN due_date>='2026-12-07' THEN 'NOT_OVERDUE' WHEN julianday('2026-12-07')-julianday(due_date)<=30 THEN '1-30_DAYS' WHEN julianday('2026-12-07')-julianday(due_date)<=60 THEN '31-60_DAYS' ELSE '61+_DAYS' END AS aging_bucket,COUNT(*) AS invoice_count,SUM(amount_paise+tax_paise) AS gross_invoice_paise
FROM invoices WHERE status IN ('RECEIVED','APPROVED','PART_PAID','DISPUTED') GROUP BY aging_bucket ORDER BY aging_bucket;

-- R11: Outstanding invoice register with supplier and days overdue
SELECT i.invoice_number,s.legal_name,d.department_name,i.invoice_date,i.due_date,i.amount_paise+i.tax_paise AS gross_paise,i.status,MAX(0,CAST(julianday('2026-12-07')-julianday(i.due_date) AS INTEGER)) AS days_overdue
FROM invoices i JOIN suppliers s USING(supplier_id) JOIN departments d USING(department_id) WHERE i.status IN ('RECEIVED','APPROVED','PART_PAID','DISPUTED') ORDER BY i.due_date;

-- R12: Invoice gross exposure by supplier
SELECT s.supplier_code,s.legal_name,COUNT(i.invoice_id) AS invoice_count,SUM(CASE WHEN i.status NOT IN ('PAID','VOID') THEN i.amount_paise+i.tax_paise ELSE 0 END) AS outstanding_gross_paise
FROM suppliers s LEFT JOIN invoices i USING(supplier_id) GROUP BY s.supplier_id ORDER BY outstanding_gross_paise DESC,s.legal_name;

-- R13: Invoice counts and gross value by workflow status
SELECT status,COUNT(*) AS invoice_count,SUM(amount_paise+tax_paise) AS gross_amount_paise FROM invoices GROUP BY status ORDER BY status;

-- R14: Payment voucher totals by payment method and status
SELECT payment_method,status,COUNT(*) AS voucher_count,SUM(amount_paise) AS amount_paise FROM payment_vouchers GROUP BY payment_method,status ORDER BY payment_method,status;

-- R15: Approved/paid invoice amounts compared with linked payment vouchers
SELECT i.invoice_number,s.legal_name,i.amount_paise+i.tax_paise AS invoice_gross_paise,COALESCE(SUM(CASE WHEN pv.status='PAID' THEN pv.amount_paise ELSE 0 END),0) AS paid_voucher_paise,(i.amount_paise+i.tax_paise)-COALESCE(SUM(CASE WHEN pv.status='PAID' THEN pv.amount_paise ELSE 0 END),0) AS unpaid_residual_paise
FROM invoices i JOIN suppliers s USING(supplier_id) LEFT JOIN payment_vouchers pv USING(invoice_id) GROUP BY i.invoice_id ORDER BY s.legal_name,i.invoice_number;

-- R16: Receipt voucher totals by collection method
SELECT receipt_method,COUNT(*) AS receipt_count,SUM(amount_paise) AS receipts_paise FROM receipt_vouchers WHERE status='RECEIVED' GROUP BY receipt_method ORDER BY receipts_paise DESC;

-- R17: Bank transactions not reconciled as matched
SELECT bt.bank_transaction_id,bt.transaction_date,bt.bank_reference,bt.description,bt.direction,bt.amount_paise,bt.reconciliation_status,a.account_code FROM bank_transactions bt JOIN accounts a USING(account_id) WHERE bt.reconciliation_status<>'MATCHED' ORDER BY bt.transaction_date,bt.bank_transaction_id;

-- R18: Bank reconciliation summary by account and status
SELECT a.account_code,a.account_name,bt.reconciliation_status,COUNT(bt.bank_transaction_id) AS transaction_count,SUM(bt.amount_paise) AS transaction_paise FROM accounts a LEFT JOIN bank_transactions bt USING(account_id) GROUP BY a.account_id,bt.reconciliation_status ORDER BY a.account_code,bt.reconciliation_status;

-- R19: Potential bank-to-voucher amount mismatches (matched references only)
SELECT bt.bank_transaction_id,bt.bank_reference,bt.direction,bt.amount_paise AS bank_amount_paise,pv.voucher_number AS payment_voucher,rv.voucher_number AS receipt_voucher,COALESCE(pv.amount_paise,rv.amount_paise) AS voucher_amount_paise
FROM bank_transactions bt LEFT JOIN payment_vouchers pv ON pv.payment_voucher_id=bt.matched_payment_voucher_id LEFT JOIN receipt_vouchers rv ON rv.receipt_voucher_id=bt.matched_receipt_voucher_id WHERE bt.reconciliation_status='MATCHED' AND COALESCE(pv.amount_paise,rv.amount_paise) IS NOT NULL AND bt.amount_paise<>COALESCE(pv.amount_paise,rv.amount_paise) ORDER BY bt.transaction_date;

-- R20: Advance balances after recorded settlements
SELECT av.advance_number,e.full_name,d.department_name,av.issue_date,av.due_date,av.amount_paise,COALESCE(SUM(st.amount_paise),0) AS settled_paise,av.amount_paise-COALESCE(SUM(st.amount_paise),0) AS balance_paise,av.status FROM advances av JOIN employees e USING(employee_id) JOIN departments d USING(department_id) LEFT JOIN settlements st USING(advance_id) GROUP BY av.advance_id ORDER BY av.due_date;

-- R21: Advances with settlement totals exceeding issued amount (control exception)
SELECT av.advance_number,av.amount_paise,SUM(st.amount_paise) AS settled_paise,SUM(st.amount_paise)-av.amount_paise AS excess_paise FROM advances av JOIN settlements st USING(advance_id) GROUP BY av.advance_id HAVING SUM(st.amount_paise)>av.amount_paise ORDER BY excess_paise DESC;

-- R22: Overdue unsettled advances at fixed reporting date
SELECT av.advance_number,e.full_name,av.due_date,av.amount_paise-COALESCE(SUM(st.amount_paise),0) AS outstanding_paise FROM advances av JOIN employees e USING(employee_id) LEFT JOIN settlements st USING(advance_id) WHERE av.status IN ('OPEN','PART_SETTLED') AND av.due_date<'2026-12-07' GROUP BY av.advance_id HAVING outstanding_paise>0 ORDER BY av.due_date;

-- R23: Reimbursement claims by employee, workflow status
SELECT e.employee_code,e.full_name,r.status,COUNT(*) AS claim_count,SUM(r.amount_paise) AS claimed_paise FROM reimbursements r JOIN employees e USING(employee_id) GROUP BY e.employee_id,r.status ORDER BY e.full_name,r.status;

-- R24: Submitted reimbursement claims awaiting a decision
SELECT r.claim_number,e.full_name,d.department_name,r.claim_date,r.expense_date,r.category,r.amount_paise FROM reimbursements r JOIN employees e USING(employee_id) JOIN departments d USING(department_id) WHERE r.status='SUBMITTED' ORDER BY r.claim_date;

-- R25: Claims marked paid without a paid payment voucher reference
SELECT r.claim_number,r.amount_paise,r.status,pv.voucher_number,pv.status AS voucher_status FROM reimbursements r LEFT JOIN payment_vouchers pv ON pv.payment_voucher_id=r.payment_voucher_id WHERE r.status='PAID' AND (pv.payment_voucher_id IS NULL OR pv.status<>'PAID') ORDER BY r.claim_number;

-- R26: Petty cash expense and replenishment by department and transaction type
SELECT d.department_code,d.department_name,pc.transaction_type,COUNT(*) AS transaction_count,SUM(pc.amount_paise) AS amount_paise FROM petty_cash pc JOIN departments d USING(department_id) GROUP BY d.department_id,pc.transaction_type ORDER BY d.department_name,pc.transaction_type;

-- R27: Petty cash monthly net outflow by department (expense less replenishment)
SELECT d.department_name,strftime('%Y-%m',pc.transaction_date) AS month,SUM(CASE WHEN pc.transaction_type='EXPENSE' THEN pc.amount_paise ELSE -pc.amount_paise END) AS net_outflow_paise FROM petty_cash pc JOIN departments d USING(department_id) GROUP BY d.department_id,strftime('%Y-%m',pc.transaction_date) ORDER BY month,d.department_name;

-- R28: Petty cash expenses missing a receipt reference
SELECT transaction_number,transaction_date,department_id,category,amount_paise FROM petty_cash WHERE transaction_type='EXPENSE' AND (receipt_reference IS NULL OR trim(receipt_reference)='') ORDER BY transaction_date;

-- R29: Audit observations by risk and status
SELECT risk_level,status,COUNT(*) AS observation_count FROM audit_observations GROUP BY risk_level,status ORDER BY CASE risk_level WHEN 'CRITICAL' THEN 1 WHEN 'HIGH' THEN 2 WHEN 'MEDIUM' THEN 3 ELSE 4 END,status;

-- R30: Open audit findings past target date (as of fixed reporting date)
SELECT observation_number,finding,risk_level,target_date,CAST(julianday('2026-12-07')-julianday(target_date) AS INTEGER) AS days_past_target FROM audit_observations WHERE status IN ('OPEN','IN_PROGRESS') AND target_date<'2026-12-07' ORDER BY days_past_target DESC;

-- R31: Audit closure duration in days for observations with closure dates
SELECT observation_number,risk_level,audit_date,closed_date,CAST(julianday(closed_date)-julianday(audit_date) AS INTEGER) AS days_to_close FROM audit_observations WHERE closed_date IS NOT NULL ORDER BY days_to_close DESC;

-- R32: Employee reporting chain links (self-join)
SELECT e.employee_code,e.full_name,m.employee_code AS manager_code,m.full_name AS manager_name,d.department_name FROM employees e LEFT JOIN employees m ON m.employee_id=e.manager_id JOIN departments d USING(department_id) ORDER BY d.department_name,e.full_name;

-- R33: Supplier invoices grouped by invoice month and status
SELECT strftime('%Y-%m',invoice_date) AS invoice_month,status,COUNT(*) AS invoice_count,SUM(amount_paise+tax_paise) AS gross_paise FROM invoices GROUP BY strftime('%Y-%m',invoice_date),status ORDER BY invoice_month,status;

-- R34: Departments' posted journal debit/credit totals
SELECT d.department_code,d.department_name,SUM(l.debit_paise) AS debit_paise,SUM(l.credit_paise) AS credit_paise FROM departments d LEFT JOIN journal_lines l ON l.department_id=d.department_id LEFT JOIN journals j ON j.journal_id=l.journal_id AND j.status='POSTED' WHERE l.journal_line_id IS NULL OR j.journal_id IS NOT NULL GROUP BY d.department_id ORDER BY d.department_name;

-- R35: Journal lines without a department attribution
SELECT j.journal_number,j.journal_date,l.line_number,a.account_code,l.description,l.debit_paise,l.credit_paise FROM journal_lines l JOIN journals j USING(journal_id) JOIN accounts a USING(account_id) WHERE l.department_id IS NULL ORDER BY j.journal_date,j.journal_number,l.line_number;

-- R36: Active suppliers with no invoice activity
SELECT s.supplier_code,s.legal_name FROM suppliers s LEFT JOIN invoices i USING(supplier_id) WHERE s.active=1 GROUP BY s.supplier_id HAVING COUNT(i.invoice_id)=0 ORDER BY s.legal_name;

-- R37: Invoice date and due date data quality exceptions
SELECT invoice_number,invoice_date,due_date,status FROM invoices WHERE due_date IS NOT NULL AND (date(due_date) IS NULL OR date(invoice_date) IS NULL OR due_date<invoice_date) ORDER BY invoice_number;

-- R38: Journal line count and balance per journal (all statuses)
SELECT j.journal_number,j.status,COUNT(l.journal_line_id) AS line_count,COALESCE(SUM(l.debit_paise),0) AS debit_paise,COALESCE(SUM(l.credit_paise),0) AS credit_paise FROM journals j LEFT JOIN journal_lines l USING(journal_id) GROUP BY j.journal_id ORDER BY j.journal_date,j.journal_number;

-- R39: Invoice payment voucher linkage count and cumulative paid amount
SELECT i.invoice_number,s.legal_name,COUNT(pv.payment_voucher_id) AS linked_voucher_count,COALESCE(SUM(CASE WHEN pv.status='PAID' THEN pv.amount_paise ELSE 0 END),0) AS paid_voucher_paise FROM invoices i JOIN suppliers s USING(supplier_id) LEFT JOIN payment_vouchers pv USING(invoice_id) GROUP BY i.invoice_id ORDER BY i.invoice_number;

-- R40: Monthly receipt and payment voucher cash-flow totals by month
WITH flow AS (SELECT strftime('%Y-%m',voucher_date) AS month,amount_paise AS incoming_paise,0 AS outgoing_paise FROM receipt_vouchers WHERE status='RECEIVED' UNION ALL SELECT strftime('%Y-%m',voucher_date),0,amount_paise FROM payment_vouchers WHERE status='PAID')
SELECT month,SUM(incoming_paise) AS receipts_paise,SUM(outgoing_paise) AS payments_paise,SUM(incoming_paise)-SUM(outgoing_paise) AS net_voucher_flow_paise FROM flow GROUP BY month ORDER BY month;
