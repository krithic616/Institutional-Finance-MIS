#!/usr/bin/env python3
"""Load the full deterministic generated dataset into the relational SQLite schema.
Run `python generate_datasets.py` first, then `python database/import_datasets.py`.
All financial amounts in the CSV source are INR rupees and are converted to integer paise.
"""
from __future__ import annotations
import csv, sqlite3, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DS=ROOT/'datasets'
DB=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'database'/'institutional_finance.db'
SCHEMA=ROOT/'database'/'schema.sql'
def rows(name):
    with (DS/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def code_id(v): return int(''.join(c for c in str(v) if c.isdigit()) or '0')
def paise(v): return int(round(float(v or 0)*100))
def method(v):
    return {'Bank':'BANK_TRANSFER','Cash':'CASH','Cheque':'CHEQUE'}.get(v,'OTHER')
def main():
    DB.parent.mkdir(parents=True,exist_ok=True)
    if not DS.exists():raise SystemExit('Run generate_datasets.py first.')
    db=sqlite3.connect(DB); db.execute('PRAGMA foreign_keys=ON'); db.executescript(SCHEMA.read_text())
    # Rebuild cleanly so reruns are deterministic.
    for t in ['budget_revision_requests','bank_transactions','reimbursements','journal_lines','journals','settlements','petty_cash','audit_observations','payment_vouchers','receipt_vouchers','invoices','budget_revisions','budgets','advances','employees','suppliers','accounts','departments','locations']:
        db.execute(f'DELETE FROM {t}')
    departments=rows('departments.csv'); locations=rows('locations.csv'); employees=rows('employees.csv'); suppliers=rows('suppliers.csv'); accounts=rows('chart_of_accounts.csv')
    dept={r['department_id']:code_id(r['department_id']) for r in departments}; loc={r['location_id']:code_id(r['location_id']) for r in locations}; emp={r['employee_id']:code_id(r['employee_id']) for r in employees}; sup={r['supplier_id']:code_id(r['supplier_id']) for r in suppliers}; acct={r['account_code']:i+1 for i,r in enumerate(accounts)}
    db.executemany('INSERT INTO departments VALUES (?,?,?,1)',[(dept[r['department_id']],r['department_id'],r['department_name']) for r in departments])
    db.executemany('INSERT INTO locations VALUES (?,?,?, ?, ?,1)',[(loc[r['location_id']],r['location_id'],r['location_name'],r['location_name'],'India') for r in locations])
    db.executemany('INSERT INTO employees (employee_id,employee_code,full_name,department_id,location_id,email,hire_date,employment_status) VALUES (?,?,?,?,?,?,?,?)',[(emp[r['employee_id']],r['employee_id'],r['employee_name'],dept[r['department_id']],loc[r['location_id']],r['email'],'2020-04-01','ACTIVE') for r in employees])
    db.executemany('INSERT INTO suppliers (supplier_id,supplier_code,legal_name,email,location_id,active) VALUES (?,?,?,?,?,1)',[(sup[r['supplier_id']],r['supplier_id'],r['supplier_name'],r['email'],loc.get('L01')) for r in suppliers])
    type_map={'Asset':'ASSET','Liability':'LIABILITY','Equity':'EQUITY','Income':'REVENUE','Expense':'EXPENSE'}
    db.executemany('INSERT INTO accounts (account_id,account_code,account_name,account_type) VALUES (?,?,?,?)',[(i+1,r['account_code'],r['account_name'],type_map[r['account_type']]) for i,r in enumerate(accounts)])
    budgets=rows('budget_allocation.csv'); budget_id={r['budget_id']:i+1 for i,r in enumerate(budgets)}
    byname={r['account_name'].lower():r['account_code'] for r in accounts}
    category_account={'Salaries and allowances':'5000','Scientific equipment':'5010','Laboratory consumables':'5020','Research expenditure':'5030','Office administration':'5050','Travel expenditure':'5070'}
    db.executemany('INSERT INTO budgets VALUES (?,?,?,?,?,?,?,?,?)',[(budget_id[r['budget_id']],r['budget_id'],r['financial_year'],dept[r['department_id']],acct[category_account[r['category']]],loc[r['location_id']],paise(r['approved_budget_inr']),'2025-04-01','APPROVED') for r in budgets])
    for i,r in enumerate(rows('budget_revisions.csv'),1):
        db.execute('INSERT INTO budget_revision_requests VALUES (?,?,?,?,?,?,?)',(r['revision_id'],budget_id[r['budget_id']],r['revision_date'],r['revision_type'],paise(r['amount_inr']),r['approval_status'],r['reason']))
        b=budgets[budget_id[r['budget_id']]-1]; old=paise(b['approved_budget_inr']); rev=paise(r['amount_inr']); new=max(0,old+(rev if r['revision_type']=='Increase' else -rev))
        if r['approval_status']=='Approved':db.execute('INSERT INTO budget_revisions VALUES (?,?,?,?,?,?,?)',(i,budget_id[r['budget_id']],1,r['revision_date'],new,r['reason'],emp['E0001']))
    invoices=rows('supplier_invoices.csv'); inv={r['invoice_id']:i+1 for i,r in enumerate(invoices)}
    db.executemany('INSERT INTO invoices (invoice_id,invoice_number,supplier_id,department_id,location_id,invoice_date,due_date,amount_paise,tax_paise,status,description) VALUES (?,?,?,?,?,?,?,?,?,?,?)',[(inv[r['invoice_id']],r['invoice_number'],sup[r['supplier_id']],dept[r['department_id']],loc[r['location_id']],r['invoice_date'],r['due_date'],paise(r['amount_inr']),0,'APPROVED' if r['verified']=='Yes' else 'RECEIVED',r['category']) for r in invoices])
    payments=rows('payment_vouchers.csv'); pay={r['payment_voucher_id']:i+1 for i,r in enumerate(payments)}
    db.executemany('INSERT INTO payment_vouchers VALUES (?,?,?,?,?,?,?,?,?,?,?)',[(pay[r['payment_voucher_id']],r['reference'],r['payment_date'],sup[r['supplier_id']],inv[r['invoice_id']],dept[r['department_id']],paise(r['amount_inr']),method(r['payment_method']),r['reference'], 'PAID' if r['status']=='Posted' else 'APPROVED',emp['E0001']) for r in payments])
    receipts=rows('receipt_vouchers.csv'); receipt={r['receipt_voucher_id']:i+1 for i,r in enumerate(receipts)}
    db.executemany('INSERT INTO receipt_vouchers VALUES (?,?,?,?,?,?,?,?,?,?)',[(receipt[r['receipt_voucher_id']],r['reference'],r['receipt_date'],r['payer'],dept[r['department_id']],acct['4000'],paise(r['amount_inr']),method(r['receipt_method']),r['reference'],'RECEIVED') for r in receipts])
    # Journal references remain source trace strings in source_register CSVs; SQL source_id holds null by design.
    journals=rows('journal_register.csv'); jid={r['journal_id']:i+1 for i,r in enumerate(journals)}
    db.executemany('INSERT INTO journals (journal_id,journal_number,journal_date,description,source_type,source_id,status,created_by) VALUES (?,?,?,?,?,NULL,?,?)',[(jid[r['journal_id']],r['journal_id'],r['journal_date'],r['description'],r['source_type'],'POSTED',emp['E0001']) for r in journals])
    lines=rows('journal_lines.csv');
    db.executemany('INSERT INTO journal_lines (journal_id,line_number,account_id,department_id,location_id,description,debit_paise,credit_paise) VALUES (?,?,?,?,?,?,?,?)',[(jid[r['journal_id']],int(r['line_number']),acct[r['account_code']],dept[r['department_id']],loc[r['location_id']],r['description'],int(r['debit_paise']),int(r['credit_paise'])) for r in lines])
    advances=rows('employee_advances.csv'); adv={r['advance_id']:i+1 for i,r in enumerate(advances)}
    db.executemany('INSERT INTO advances VALUES (?,?,?,?,?,?,?,?,?)',[(adv[r['advance_id']],r['advance_id'],emp[r['employee_id']],dept[r['department_id']],r['issue_date'],r['due_date'],paise(r['amount_inr']),r['purpose'],'SETTLED' if r['status']=='Settled' else 'OPEN') for r in advances])
    settlements=rows('advance_settlements.csv')
    db.executemany('INSERT INTO settlements (settlement_id,advance_id,settlement_date,amount_paise,description,evidence_reference) VALUES (?,?,?,?,?,?)',[(i+1,adv[r['advance_id']],r['settlement_date'],paise(r['settled_amount_inr']), 'Approved illustrative advance settlement',r['settlement_id']) for i,r in enumerate(settlements)])
    reimbursement=rows('reimbursements.csv'); reim={r['claim_id']:i+1 for i,r in enumerate(reimbursement)}
    status_map={'Paid':'PAID','Approved':'APPROVED','Pending':'SUBMITTED'}
    db.executemany('INSERT INTO reimbursements VALUES (?,?,?,?,?,?,?,?,?,?,NULL,NULL)',[(reim[r['claim_id']],r['claim_id'],emp[r['employee_id']],dept[r['department_id']],r['submission_date'],r['expense_date'],paise(r['amount_inr']),r['purpose'],r['purpose'],status_map[r['status']]) for r in reimbursement])
    petty=rows('petty_cash.csv')
    employee_for_dept={}
    for e in employees: employee_for_dept.setdefault(e['department_id'],emp[e['employee_id']])
    db.executemany('INSERT INTO petty_cash VALUES (?,?,?,?,?,?,?,?,?,?)',[(i+1,r['petty_cash_id'],r['transaction_date'],dept[r['department_id']],employee_for_dept[r['department_id']],'EXPENSE',paise(r['amount_inr']),r['description'],r['description'],r['voucher_reference']) for i,r in enumerate(petty)])
    banks=rows('bank_statement.csv');
    db.executemany('INSERT INTO bank_transactions (bank_transaction_id,account_id,transaction_date,value_date,bank_reference,description,direction,amount_paise,matched_payment_voucher_id,matched_receipt_voucher_id,reconciliation_status) VALUES (?,?,?,?,?,?,?,?,?,?,?)',[(i+1,acct['1000'] if r['bank_account']=='Main Bank' else acct['1010'],r['statement_date'],r['statement_date'],r['reference'] or r['bank_transaction_id'],r['description'],r['transaction_type'].upper(),paise(r['amount_inr']),pay.get(r['matched_voucher_id']) if r['matched_voucher_id'] in pay else None,receipt.get(r['matched_voucher_id']) if r['matched_voucher_id'] in receipt else None,'MATCHED' if r['matched']=='Yes' else 'UNMATCHED') for i,r in enumerate(banks)])
    audits=rows('audit_observations.csv'); astatus={'Open':'OPEN','In progress':'IN_PROGRESS','Resolved':'CLOSED'}; severity={'Low':'LOW','Medium':'MEDIUM','High':'HIGH'}
    db.executemany('INSERT INTO audit_observations VALUES (?,?,?,?,?,?,?,?,?,?)',[(i+1,r['observation_id'],r['observation_date'],dept[r['department_id']],r['description'],severity[r['severity']],astatus[r['status']],emp[r['owner_employee_id']],r['target_date'],r['closure_date'] or None) for i,r in enumerate(audits)])
    db.commit()
    fk=db.execute('PRAGMA foreign_key_check').fetchall()
    bad=db.execute("SELECT COUNT(*) FROM (SELECT journal_id FROM journal_lines GROUP BY journal_id HAVING SUM(debit_paise)<>SUM(credit_paise))").fetchone()[0]
    counts={t:db.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in ['departments','locations','employees','suppliers','accounts','budgets','journals','journal_lines','invoices','payment_vouchers','receipt_vouchers','bank_transactions','advances','settlements','reimbursements','petty_cash','audit_observations']}
    if fk or bad:raise RuntimeError(f'Integrity failures: foreign keys={fk[:5]}, unbalanced={bad}')
    print(f'Database ready: {DB}\nrows={counts}\nforeign_key_violations={len(fk)}; unbalanced_journals={bad}')
    db.close()
if __name__=='__main__':main()
