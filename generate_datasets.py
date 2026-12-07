#!/usr/bin/env python3
"""Generate deterministic synthetic CSVs for Institutional-Finance-MIS.

All money fields are INR rupees in CSV; database importers should convert to paise.
This is an educational fictional simulation, not an institutional accounting system.
"""
from __future__ import annotations
import csv, json, random
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'datasets'
RNG = random.Random(20250401)
FY_START = date(2025, 4, 1)
FY_END = date(2026, 3, 31)
DEPTS = ['Astrophysics','Astronomy & Astrophysics','Instrumentation','Optical Astronomy','Theoretical Physics','Observational Facilities','Computing & Data','Administration']
LOCATIONS = ['Bengaluru','Kodaikanal','Gauribidanur','Hanle','Hoskote']
CATEGORIES = ['Salaries and allowances','Scientific equipment','Laboratory consumables','Research expenditure','Computer equipment','Office administration','Electricity and utilities','Travel expenditure','Maintenance expenditure','Training and development','Library expenditure','Capital expenditure','Research grants','Employee advances','Supplier liabilities','Cash and bank accounts']
# Type and normal balance sign (debit positive in reports for assets/expenses).
ACCOUNTS = [
 ('1000','Main Bank','Asset','Debit'),('1010','Operating Bank','Asset','Debit'),('1020','Petty Cash','Asset','Debit'),('1100','Accounts Receivable','Asset','Debit'),('1200','Employee Advances','Asset','Debit'),('1500','Scientific Equipment','Asset','Debit'),('1510','Computer Equipment','Asset','Debit'),('2000','Accounts Payable','Liability','Credit'),('2100','Accrued Expenses','Liability','Credit'),('3000','Opening/Accumulated Fund','Equity','Credit'),('4000','Research Grants','Income','Credit'),('4010','Other Receipts','Income','Credit'),('5000','Salaries and Allowances','Expense','Debit'),('5010','Scientific Equipment Expense','Expense','Debit'),('5020','Laboratory Consumables','Expense','Debit'),('5030','Research Expenditure','Expense','Debit'),('5040','Computer Equipment Expense','Expense','Debit'),('5050','Office Administration','Expense','Debit'),('5060','Electricity and Utilities','Expense','Debit'),('5070','Travel Expenditure','Expense','Debit'),('5080','Maintenance Expenditure','Expense','Debit'),('5090','Training and Development','Expense','Debit'),('5100','Library Expenditure','Expense','Debit'),('5110','Capital Expenditure','Expense','Debit')]
# Pad to 60 unique accounts; categories distributed over real accounts.
while len(ACCOUNTS) < 60:
    i = len(ACCOUNTS) - 25
    category = CATEGORIES[i % len(CATEGORIES)]
    ACCOUNTS.append((f'{6000+i:04d}', f'{category} - subledger {i+1:02d}', 'Expense' if i % 4 else 'Asset', 'Debit'))

def write_csv(name, rows):
    rows = list(rows)
    path=OUT/name
    if not rows:
        path.write_text('',encoding='utf-8'); return
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

def dt(d): return d.isoformat()
def randdate(): return FY_START + timedelta(days=RNG.randrange((FY_END-FY_START).days+1))
def money(low=2500,high=180000): return round(RNG.uniform(low,high),2)
def base():
    OUT.mkdir(parents=True,exist_ok=True)
    depts=[{'department_id':f'D{i+1:02d}','department_name':n,'active':'Yes'} for i,n in enumerate(DEPTS)]
    locs=[{'location_id':f'L{i+1:02d}','location_name':n,'active':'Yes'} for i,n in enumerate(LOCATIONS)]
    emps=[]
    for i in range(150):
        emps.append({'employee_id':f'E{i+1:04d}','employee_name':f'{RNG.choice(["Aarav","Anaya","Dev","Ishita","Kabir","Meera","Nikhil","Riya","Samar","Tara"])} {RNG.choice(["Rao","Iyer","Shah","Das","Nair","Kapoor","Menon","Joshi"])} {i+1:03d}','department_id':f'D{(i%8)+1:02d}','location_id':f'L{(i%5)+1:02d}','email':f'employee{i+1:04d}@example.invalid','designation':RNG.choice(['Accounts Assistant','Research Officer','Technical Officer','Project Associate','Administrative Officer']),'active':'Yes'})
    sups=[]
    for i in range(75):
        sups.append({'supplier_id':f'S{i+1:04d}','supplier_name':f'{RNG.choice(["Orion","Stellar","Aster","Nova","Celestial","Apex","Meridian","Zenith","Cosmos","Vertex"])} {RNG.choice(["Scientific","Systems","Instruments","Services","Supplies","Technologies"])} {i+1:03d}','email':f'supplier{i+1:04d}@example.invalid','city':RNG.choice(LOCATIONS),'active':'Yes'})
    accounts=[{'account_code':a,'account_name':b,'account_type':c,'normal_balance':d,'category':b} for a,b,c,d in ACCOUNTS]
    write_csv('departments.csv',depts); write_csv('locations.csv',locs); write_csv('employees.csv',emps); write_csv('suppliers.csv',sups); write_csv('chart_of_accounts.csv',accounts)
    return depts,locs,emps,sups,accounts

def generate():
    depts,locs,emps,sups,accounts=base()
    # Budget dimensions are 8 departments x 5 locations x 6 representative categories = 240.
    cats=['Salaries and allowances','Scientific equipment','Laboratory consumables','Research expenditure','Office administration','Travel expenditure']
    budget=[]
    for d in depts:
      for l in locs:
       for j,c in enumerate(cats):
        budget.append({'budget_id':f'B{len(budget)+1:04d}','financial_year':'2025-2026','department_id':d['department_id'],'location_id':l['location_id'],'category':c,'approved_budget_inr':round([12000000,3200000,1450000,2300000,850000,1150000][j]*(1+0.04*((int(d['department_id'][1:])+int(l['location_id'][1:]))%4)),2)})
    write_csv('budget_allocation.csv',budget)
    # Invoice stream; recognized expense/asset at invoice posting, payments later.
    invoices=[]
    for i in range(1200):
        invdate=randdate(); due=invdate+timedelta(days=30); amount=money(3000,425000)
        invoices.append({'invoice_id':f'INV{i+1:05d}','supplier_id':f'S{RNG.randrange(1,76):04d}','department_id':f'D{RNG.randrange(1,9):02d}','location_id':f'L{RNG.randrange(1,6):02d}','invoice_number':f'VEND-{2025 if invdate.month>=4 else 2026}-{i+1:05d}','invoice_date':dt(invdate),'due_date':dt(due),'approval_date':dt(invdate+timedelta(days=RNG.randrange(1,8))),'accounting_date':dt(invdate+timedelta(days=RNG.randrange(1,9))),'category':RNG.choice(cats),'amount_inr':amount,'verified':'Yes' if i%37 else 'Pending','status':'Approved' if i%17 else 'On hold'})
    write_csv('supplier_invoices.csv',invoices)
    # 1000 payment vouchers, 500 receipts, linkage to invoices and research income.
    pays=[]; used=set()
    selected=RNG.sample(range(1200),1000)
    for i,ix in enumerate(selected):
        inv=invoices[ix]; pdate=min(FY_END,date.fromisoformat(inv['due_date'])+timedelta(days=RNG.randrange(0,50)))
        # stay inside accounting window; partial on one fifth, otherwise full.
        paid=round(inv['amount_inr']*(0.5 if i%5==0 else 1),2)
        pays.append({'payment_voucher_id':f'PV{i+1:05d}','invoice_id':inv['invoice_id'],'supplier_id':inv['supplier_id'],'department_id':inv['department_id'],'location_id':inv['location_id'],'payment_date':dt(pdate),'amount_inr':paid,'payment_method':'Bank','bank_account':RNG.choice(['Main Bank','Operating Bank']),'status':'Posted' if i%29 else 'Pending','reference':f'PAY-{i+1:05d}'})
    write_csv('payment_vouchers.csv',pays)
    receipts=[]
    for i in range(500):
        rdate=randdate(); receipts.append({'receipt_voucher_id':f'RV{i+1:05d}','department_id':f'D{RNG.randrange(1,9):02d}','location_id':f'L{RNG.randrange(1,6):02d}','receipt_date':dt(rdate),'payer':f'Research Grant Agency {i+1:03d}','category':RNG.choice(['Research grant','Other receipts']),'amount_inr':money(10000,1200000),'receipt_method':'Bank','status':'Posted','reference':f'REC-{i+1:05d}'})
    write_csv('receipt_vouchers.csv',receipts)
    # Budget revisions and related records.
    revisions=[]
    for i in range(60):
      b=budget[i*4]; date1=randdate(); revisions.append({'revision_id':f'BR{i+1:04d}','budget_id':b['budget_id'],'revision_date':dt(date1),'revision_type':'Increase' if i%2==0 else 'Decrease','amount_inr':round(RNG.uniform(10000,250000),2),'approval_status':'Approved' if i%6 else 'Pending','reason':'Illustrative mid-year allocation adjustment'})
    write_csv('budget_revisions.csv',revisions)
    adv=[]
    for i in range(300):
      issued=randdate(); emp=emps[RNG.randrange(150)]; adv.append({'advance_id':f'ADV{i+1:05d}','employee_id':emp['employee_id'],'department_id':emp['department_id'],'issue_date':dt(issued),'due_date':dt(issued+timedelta(days=45)),'amount_inr':money(3000,90000),'purpose':RNG.choice(['Field visit','Research travel','Workshop','Procurement contingency']),'status':'Settled' if i%3==0 else 'Open'})
    write_csv('employee_advances.csv',adv)
    settlements=[]
    for i,a in enumerate(adv):
      if a['status']=='Settled':
        sd=min(FY_END,date.fromisoformat(a['issue_date'])+timedelta(days=RNG.randrange(10,50))); settlements.append({'settlement_id':f'AS{i+1:05d}','advance_id':a['advance_id'],'settlement_date':dt(sd),'settled_amount_inr':a['amount_inr'],'refund_inr':0.0,'status':'Approved'})
    write_csv('advance_settlements.csv',settlements)
    claims=[]
    for i in range(250):
      incurred=randdate(); submitted=min(FY_END,incurred+timedelta(days=RNG.randrange(1,18))); emp=emps[RNG.randrange(150)]; claims.append({'claim_id':f'REIM{i+1:05d}','employee_id':emp['employee_id'],'department_id':emp['department_id'],'location_id':emp['location_id'],'expense_date':dt(incurred),'submission_date':dt(submitted),'approval_date':dt(min(FY_END,submitted+timedelta(days=RNG.randrange(1,10)))) if i%8 else '', 'amount_inr':money(700,65000),'purpose':RNG.choice(['Travel','Field expenses','Training','Research supplies']),'status':'Paid' if i%3==0 else ('Pending' if i%3==1 else 'Approved')})
    write_csv('reimbursements.csv',claims)
    petty=[]
    for i in range(200):
      day=randdate(); petty.append({'petty_cash_id':f'PC{i+1:05d}','transaction_date':dt(day),'department_id':f'D{RNG.randrange(1,9):02d}','location_id':f'L{RNG.randrange(1,6):02d}','description':RNG.choice(['Postage','Local conveyance','Stationery','Minor repair','Refreshments for meeting']),'amount_inr':money(100,5000),'direction':'Payment','voucher_reference':f'PCV-{i+1:05d}'})
    write_csv('petty_cash.csv',petty)
    # Journals: every entry has exactly two equal lines; draw on underlying document classes and accruals.
    journals=[]; lines=[]
    expcodes=[a[0] for a in ACCOUNTS if a[2]=='Expense']
    category_account={'Salaries and allowances':'5000','Scientific equipment':'5010','Laboratory consumables':'5020','Research expenditure':'5030','Office administration':'5050','Travel expenditure':'5070'}
    for i in range(5000):
      jdate=randdate(); amount=money(1500,240000)
      if i<1200:
        ref=invoices[i]; jtype='Supplier invoice'; desc=f"Invoice accrual {ref['invoice_id']}"; debit=category_account[ref['category']]; credit='2000'; dpt=ref['department_id']; loc=ref['location_id']; jdate=date.fromisoformat(ref['accounting_date']); amount=ref['amount_inr']
      elif i<2200:
        ref=pays[i-1200]; jtype='Supplier payment'; desc=f"Supplier payment {ref['payment_voucher_id']}"; debit='2000'; credit=RNG.choice(['1000','1010']); dpt=ref['department_id']; loc=ref['location_id']; jdate=date.fromisoformat(ref['payment_date']); amount=ref['amount_inr']
      elif i<2700:
        ref=receipts[i-2200]; jtype='Grant receipt'; desc=f"Receipt {ref['receipt_voucher_id']}"; debit=RNG.choice(['1000','1010']); credit='4000'; dpt=ref['department_id']; loc=ref['location_id']; jdate=date.fromisoformat(ref['receipt_date']); amount=ref['amount_inr']
      else:
        jtype=RNG.choice(['Payroll','Utility accrual','Travel expense','Advance issued','Advance settlement','Reimbursement']); desc=f'Illustrative {jtype.lower()}'; dpt=f'D{RNG.randrange(1,9):02d}'; loc=f'L{RNG.randrange(1,6):02d}'
        debit,credit={'Payroll':('5000','2000'),'Utility accrual':('5060','2000'),'Travel expense':('5070','1000'),'Advance issued':('1200','1000'),'Advance settlement':('5070','1200'),'Reimbursement':('5070','1000')}[jtype]
      jid=f'JE{i+1:05d}'; journals.append({'journal_id':jid,'journal_date':dt(jdate),'description':desc,'source_type':jtype,'source_id':ref['invoice_id'] if i<1200 else (ref['payment_voucher_id'] if i<2200 else (ref['receipt_voucher_id'] if i<2700 else jid)),'department_id':dpt,'location_id':loc,'status':'Posted'})
      paise=int(round(amount*100)); lines.extend([{'journal_line_id':f'{jid}-01','journal_id':jid,'line_number':1,'account_code':debit,'debit_paise':paise,'credit_paise':0,'department_id':dpt,'location_id':loc,'description':desc},{'journal_line_id':f'{jid}-02','journal_id':jid,'line_number':2,'account_code':credit,'debit_paise':0,'credit_paise':paise,'department_id':dpt,'location_id':loc,'description':desc}])
    write_csv('journal_register.csv',journals); write_csv('journal_lines.csv',lines)
    # Bank statement line count exactly 2,500; 2,000 voucher-related plus independent fees/transfers.
    bank=[]
    for i in range(2500):
      if i<1000:
        v=pays[i]; day=v['payment_date']; amount=v['amount_inr']; typ='Debit'; ref=v['reference']; desc=f"Supplier payment {v['payment_voucher_id']}"
      elif i<1500:
        v=receipts[i-1000]; day=v['receipt_date']; amount=v['amount_inr']; typ='Credit'; ref=v['reference']; desc=f"Grant receipt {v['receipt_voucher_id']}"
      else:
        day=dt(randdate()); amount=money(250,12000); typ='Debit' if i%3 else 'Credit'; ref=f'EXT-{i+1:05d}'; desc=RNG.choice(['Bank service charge','Interest credit','Electronic transfer','Standing instruction'])
      linked=(i>=1000 and i<1500) or (i<1000 and v['status']=='Posted')
      bank.append({'bank_transaction_id':f'BT{i+1:05d}','statement_date':day,'bank_account':v.get('bank_account',RNG.choice(['Main Bank','Operating Bank'])) if i<1500 else RNG.choice(['Main Bank','Operating Bank']),'description':desc,'reference':ref,'transaction_type':typ,'amount_inr':amount,'matched':'Yes' if linked else 'No','matched_voucher_id':(v.get('payment_voucher_id') or v.get('receipt_voucher_id')) if linked else ''})
    write_csv('bank_statement.csv',bank)
    audits=[]
    for i in range(150):
      op=randdate(); status=RNG.choice(['Open','In progress','Resolved']); audits.append({'observation_id':f'AUD{i+1:04d}','observation_date':dt(op),'department_id':f'D{RNG.randrange(1,9):02d}','location_id':f'L{RNG.randrange(1,6):02d}','area':RNG.choice(['Invoice verification','Budget control','Bank reconciliation','Advance settlement','Voucher documentation','Data quality']),'severity':RNG.choice(['Low','Medium','High']),'description':f'Illustrative control observation {i+1:03d}; review supporting documentation and evidence.','owner_employee_id':f'E{RNG.randrange(1,151):04d}','target_date':dt(op+timedelta(days=30)),'status':status,'closure_date':dt(op+timedelta(days=RNG.randrange(5,40))) if status=='Resolved' else ''})
    write_csv('audit_observations.csv',audits)
    # Summarized dashboard data is derived from detailed tables, not hardcoded KPIs.
    budget_rows=budget
    budget_total=sum(float(b['approved_budget_inr']) for b in budget_rows)
    actual_by_dept=defaultdict(float); monthly=defaultdict(float); actual_total=0.0
    for row in invoices:
      if row['verified']=='Yes':
        amt=float(row['amount_inr']); d=row['department_id']; m=row['accounting_date'][:7]; actual_by_dept[d]+=amt; monthly[m]+=amt; actual_total+=amt
    # include actual exp rows for non-invoice journals only once, excluding invoices to avoid double count
    dashboard={'fiscal_year':'2025-2026','departments':depts,'locations':locs,'accounts':accounts,'budgets':budget,'invoices':invoices,'payments':pays,'receipts':receipts,'bank_transactions':bank,'advances':adv,'reimbursements':claims,'audits':audits,'journal_headers':journals,'journal_lines':lines,'summary':{'approved_budget_inr':budget_total,'actual_invoice_base_inr':actual_total,'monthly_invoice_expense_inr':dict(monthly),'department_invoice_expense_inr':dict(actual_by_dept)},'currency':'INR','disclaimer':'Fictional educational simulation; no official institutional or statutory rules are represented.'}
    (OUT/'finance_data.json').write_text(json.dumps(dashboard,indent=2,ensure_ascii=False),encoding='utf-8')
    # Flat event stream for the dashboard. These are source-register events, so
    # invoice accruals and later cash settlements are intentionally separate rows.
    supplier_by_id={x['supplier_id']:x['supplier_name'] for x in sups}
    dashboard_rows=[]
    for x in invoices:
        paid=sum(float(y['amount_inr']) for y in pays if y['invoice_id']==x['invoice_id'] and y['status']=='Posted')
        dashboard_rows.append({'date':x['invoice_date'],'id':x['invoice_id'],'department':next(d['department_name'] for d in depts if d['department_id']==x['department_id']),'location':next(l['location_name'] for l in locs if l['location_id']==x['location_id']),'category':x['category'],'supplier':supplier_by_id[x['supplier_id']],'transactionType':'Supplier invoice','paymentStatus':'Paid' if paid>=float(x['amount_inr']) else ('Partial' if paid else x['status']),'amount':float(x['amount_inr']),'currency':'INR','description':'Supplier invoice amount; accrual event, not a payment.'})
    for x in pays:
        dashboard_rows.append({'date':x['payment_date'],'id':x['payment_voucher_id'],'department':next(d['department_name'] for d in depts if d['department_id']==x['department_id']),'location':next(l['location_name'] for l in locs if l['location_id']==x['location_id']),'category':'Supplier payment','supplier':supplier_by_id[x['supplier_id']],'transactionType':'Payment voucher','paymentStatus':x['status'],'amount':float(x['amount_inr']),'currency':'INR','description':'Cash settlement event; do not add to invoice accrual when reporting expense.'})
    for x in receipts:
        dashboard_rows.append({'date':x['receipt_date'],'id':x['receipt_voucher_id'],'department':next(d['department_name'] for d in depts if d['department_id']==x['department_id']),'location':next(l['location_name'] for l in locs if l['location_id']==x['location_id']),'category':x['category'],'supplier':x['payer'],'transactionType':'Receipt voucher','paymentStatus':x['status'],'amount':float(x['amount_inr']),'currency':'INR','description':'Receipt event.'})
    for x in bank:
        dashboard_rows.append({'date':x['statement_date'],'id':x['bank_transaction_id'],'department':'Unallocated','location':'Bank','category':'Bank statement','supplier':'','transactionType':'Bank '+x['transaction_type'].lower(),'paymentStatus':'Matched' if x['matched']=='Yes' else 'Unmatched','amount':float(x['amount_inr']),'currency':'INR','description':x['description']})
    for x in adv:
        dashboard_rows.append({'date':x['issue_date'],'id':x['advance_id'],'department':next(d['department_name'] for d in depts if d['department_id']==x['department_id']),'location':'','category':'Employee advance','supplier':x['employee_id'],'transactionType':'Advance','paymentStatus':x['status'],'amount':float(x['amount_inr']),'currency':'INR','description':x['purpose']})
    for x in claims:
        dashboard_rows.append({'date':x['submission_date'],'id':x['claim_id'],'department':next(d['department_name'] for d in depts if d['department_id']==x['department_id']),'location':next(l['location_name'] for l in locs if l['location_id']==x['location_id']),'category':'Reimbursement','supplier':x['employee_id'],'transactionType':'Reimbursement claim','paymentStatus':x['status'],'amount':float(x['amount_inr']),'currency':'INR','description':x['purpose']})
    for x in petty:
        dashboard_rows.append({'date':x['transaction_date'],'id':x['petty_cash_id'],'department':next(d['department_name'] for d in depts if d['department_id']==x['department_id']),'location':next(l['location_name'] for l in locs if l['location_id']==x['location_id']),'category':'Petty cash','supplier':'','transactionType':'Petty cash payment','paymentStatus':'Posted','amount':float(x['amount_inr']),'currency':'INR','description':x['description']})
    dashboard_payload={'generated_at':'2026-12-07','transactions':dashboard_rows,'notice':'Register events include invoice accruals, payment vouchers, and bank statement entries as separate event types. Totals across mixed event types are not consolidated financial statements.'}
    dashboard_dir=ROOT/'dashboard'; dashboard_dir.mkdir(exist_ok=True)
    compact=json.dumps(dashboard_payload,ensure_ascii=False,separators=(',',':'))
    (dashboard_dir/'finance_data.json').write_text(json.dumps(dashboard_payload,indent=2,ensure_ascii=False),encoding='utf-8')
    # Place a safe JSON script element in the HTML so it works even on file://.
    html_path=dashboard_dir/'index.html'
    if html_path.exists():
        html=html_path.read_text(encoding='utf-8')
        marker='<script id="embedded-data" type="application/json">'
        safe=compact.replace('&','\\u0026').replace('<','\\u003c').replace('>','\\u003e')
        if marker not in html:
            html=html.replace('<script>\n(()=>',marker+safe+'</script>\n<script>\n(()=>',1)
        html=html.replace("async function load(){try{const r=await fetch('./finance_data.json',{cache:'no-store'});if(!r.ok)throw Error('HTTP '+r.status);const d=await r.json(),rows=sourceRows(d);", "async function load(){try{let d;const embedded=$('#embedded-data');if(embedded)d=JSON.parse(embedded.textContent);else{const r=await fetch('./finance_data.json',{cache:'no-store'});if(!r.ok)throw Error('HTTP '+r.status);d=await r.json()}const rows=sourceRows(d);")
        html_path.write_text(html,encoding='utf-8')
    counts={'departments':len(depts),'locations':len(locs),'employees':len(emps),'suppliers':len(sups),'accounts':len(accounts),'budgets':len(budget),'journal_headers':len(journals),'journal_lines':len(lines),'supplier_invoices':len(invoices),'payment_vouchers':len(pays),'receipt_vouchers':len(receipts),'bank_transactions':len(bank),'employee_advances':len(adv),'advance_settlements':len(settlements),'reimbursements':len(claims),'petty_cash':len(petty),'audit_observations':len(audits)}
    (OUT/'dataset_manifest.json').write_text(json.dumps({'seed':20250401,'financial_year':'2025-2026','counts':counts,'money_csv':'INR rupees to 2 decimals; journal lines stored as integer paise','fictional_email_domain':'example.invalid'},indent=2),encoding='utf-8')
    return counts
if __name__=='__main__':
    print(json.dumps(generate(),indent=2))
