#!/usr/bin/env python3
"""Generate demo and clean-template institutional finance MIS workbooks.

CSV files are optional and are read only from ../datasets/<sheet_name_snake_case>.csv.
"""
from __future__ import annotations

import argparse
import csv
import re
from datetime import date
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent
CAPACITY = 10000

# Workbook contract: sheet names, columns, and selection-list fields.
SCHEMAS: dict[str, list[str]] = {
    "Read Me": ["Topic", "Guidance"],
    "Lists": ["List Type", "Value", "Description"],
    "Chart of Accounts": ["Account Code", "Account Name", "Account Type", "Normal Balance", "Active", "Description"],
    "Cost Centers": ["Cost Center", "Name", "Department", "Manager", "Active"],
    "Projects": ["Project ID", "Project Name", "Cost Center", "Start Date", "End Date", "Status", "Budget"],
    "Vendors": ["Vendor ID", "Vendor Name", "Tax ID", "Payment Terms", "Bank Reference", "Active"],
    "Customers": ["Customer ID", "Customer Name", "Contact", "Payment Terms", "Active"],
    "Employees": ["Employee ID", "Employee Name", "Department", "Cost Center", "Manager", "Active"],
    "Bank Accounts": ["Bank Account ID", "Bank Name", "Account Name", "Currency", "Opening Balance", "Active"],
    "Budgets": ["Fiscal Year", "Period", "Cost Center", "Account Code", "Budget Amount", "Owner", "Status"],
    "Journal Entries": ["Journal ID", "Date", "Period", "Description", "Source", "Status", "Prepared By", "Approved By"],
    "Journal Lines": ["Journal ID", "Line No", "Account Code", "Cost Center", "Project ID", "Debit", "Credit", "Memo", "Validation"],
    "Account Ledger": ["Account Code", "Account Name", "Opening Balance", "Period Debits", "Period Credits", "Closing Balance"],
    "Trial Balance": ["Account Code", "Account Name", "Debit Balance", "Credit Balance"],
    "Cash Transactions": ["Transaction ID", "Date", "Bank Account ID", "Description", "Reference", "Direction", "Amount", "Journal ID", "Reconciled"],
    "Bank Reconciliation": ["Bank Account ID", "Statement Date", "Statement Balance", "Book Balance", "Unreconciled Items", "Difference", "Status"],
    "Cash Forecast": ["Period", "Opening Cash", "Receipts", "Payments", "Net Change", "Closing Cash", "Assumption"],
    "Invoices Payable": ["Invoice ID", "Vendor ID", "Invoice Date", "Due Date", "Period", "Description", "Amount", "Paid Amount", "Outstanding", "Age Days", "Status"],
    "AP Ageing": ["Vendor ID", "Vendor Name", "Current", "1-30 Days", "31-60 Days", "61-90 Days", "Over 90 Days", "Total Outstanding"],
    "Invoices Receivable": ["Invoice ID", "Customer ID", "Invoice Date", "Due Date", "Period", "Description", "Amount", "Received Amount", "Outstanding", "Age Days", "Status"],
    "AR Ageing": ["Customer ID", "Customer Name", "Current", "1-30 Days", "31-60 Days", "61-90 Days", "Over 90 Days", "Total Outstanding"],
    "Purchase Orders": ["PO ID", "Vendor ID", "Date", "Cost Center", "Project ID", "Description", "Committed Amount", "Invoiced Amount", "Open Commitment", "Status"],
    "Advances": ["Advance ID", "Employee ID", "Issue Date", "Due Date", "Purpose", "Amount", "Liquidated Amount", "Outstanding", "Age Days", "Status"],
    "Reimbursements": ["Claim ID", "Employee ID", "Submission Date", "Period", "Description", "Amount", "Approved Amount", "Paid Amount", "Outstanding", "Status"],
    "Payroll Summary": ["Period", "Employee ID", "Department", "Gross Pay", "Deductions", "Net Pay", "Employer Cost"],
    "Fixed Assets": ["Asset ID", "Asset Name", "Acquisition Date", "Cost", "Useful Life (Years)", "Accumulated Depreciation", "Net Book Value", "Cost Center"],
    "Depreciation": ["Period", "Asset ID", "Opening NBV", "Depreciation Expense", "Closing NBV", "Journal ID"],
    "Revenue": ["Period", "Customer ID", "Project ID", "Revenue Type", "Amount", "Journal ID"],
    "Expenses": ["Period", "Account Code", "Cost Center", "Project ID", "Expense Type", "Amount", "Journal ID"],
    "Budget Actuals": ["Fiscal Year", "Period", "Cost Center", "Account Code", "Budget", "Actual", "Committed", "Available", "Utilization %"],
    "Month MIS": ["Period", "Revenue", "Operating Expenses", "Operating Surplus", "Cash Receipts", "Cash Payments", "Net Cash Flow", "AP Outstanding", "AR Outstanding"],
    "Tax Summary": ["Period", "Tax Type", "Taxable Base", "Rate", "Tax Amount", "Paid Amount", "Outstanding"],
    "KPI Dashboard": ["Metric", "Period", "Value", "Unit", "Notes"],
    "Audit Log": ["Event Date", "User", "Record Type", "Record ID", "Action", "Notes"],
}
assert len(SCHEMAS) == 34

LIST_VALUES = {
    "Account Type": ["Asset", "Liability", "Equity", "Revenue", "Expense"],
    "Normal Balance": ["Debit", "Credit"], "Active": ["Yes", "No"],
    "Status": ["Draft", "Pending", "Approved", "Posted", "Paid", "Part-paid", "Open", "Closed", "Cancelled", "Overdue", "Active", "Inactive"],
    "Direction": ["Receipt", "Payment"], "Reconciled": ["Yes", "No"],
    "Source": ["Manual", "AP", "AR", "Payroll", "Cash", "Adjustment"],
}
DROPDOWNS = {
    ("Chart of Accounts", "Account Type"): "Account Type", ("Chart of Accounts", "Normal Balance"): "Normal Balance",
    ("Chart of Accounts", "Active"): "Active", ("Cost Centers", "Active"): "Active",
    ("Projects", "Status"): "Status", ("Vendors", "Active"): "Active", ("Customers", "Active"): "Active",
    ("Employees", "Active"): "Active", ("Bank Accounts", "Active"): "Active",
    ("Budgets", "Status"): "Status", ("Journal Entries", "Source"): "Source", ("Journal Entries", "Status"): "Status",
    ("Journal Lines", "Account Code"): "Chart of Accounts", ("Cash Transactions", "Direction"): "Direction",
    ("Cash Transactions", "Reconciled"): "Reconciled", ("Invoices Payable", "Status"): "Status",
    ("Invoices Receivable", "Status"): "Status", ("Purchase Orders", "Status"): "Status",
    ("Advances", "Status"): "Status", ("Reimbursements", "Status"): "Status",
}

NAVY = "17365D"
BLUE = "1F4E78"
PALE = "D9EAF7"
GREEN = "E2F0D9"
RED = "FCE4D6"
WHITE = "FFFFFF"
THIN_BLUE = Side(style="thin", color="D9E2F3")


def snake(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def col_index(headers: list[str], name: str) -> int:
    return headers.index(name) + 1


def formula_for(sheet: str, headers: list[str], row: int) -> dict[str, str]:
    """Return supported row formulas. Formula outputs intentionally blank on empty records."""
    f: dict[str, str] = {}
    if sheet == "Journal Lines":
        f["Validation"] = (f'=IF(A{row}="","",IF(AND(F{row}>=0,G{row}>=0,OR(F{row}>0,G{row}>0),NOT(AND(F{row}>0,G{row}>0))),"OK","CHECK DEBIT/CREDIT"))')
    elif sheet == "Account Ledger":
        f["Account Name"] = f'=IF(A{row}="","",IFERROR(VLOOKUP(A{row},\'Chart of Accounts\'!$A$2:$F${CAPACITY+1},2,FALSE),""))'
        f["Period Debits"] = f'=IF(A{row}="","",SUMIF(\'Journal Lines\'!$C$2:$C${CAPACITY+1},A{row},\'Journal Lines\'!$F$2:$F${CAPACITY+1}))'
        f["Period Credits"] = f'=IF(A{row}="","",SUMIF(\'Journal Lines\'!$C$2:$C${CAPACITY+1},A{row},\'Journal Lines\'!$G$2:$G${CAPACITY+1}))'
        f["Closing Balance"] = f'=IF(A{row}="","",C{row}+D{row}-E{row})'
    elif sheet == "Trial Balance":
        f["Account Name"] = f'=IF(A{row}="","",IFERROR(VLOOKUP(A{row},\'Chart of Accounts\'!$A$2:$F${CAPACITY+1},2,FALSE),""))'
        f["Debit Balance"] = f'=IF(A{row}="","",MAX(0,IFERROR(VLOOKUP(A{row},\'Account Ledger\'!$A$2:$F${CAPACITY+1},6,FALSE),0)))'
        f["Credit Balance"] = f'=IF(A{row}="","",MAX(0,-IFERROR(VLOOKUP(A{row},\'Account Ledger\'!$A$2:$F${CAPACITY+1},6,FALSE),0)))'
    elif sheet == "Bank Reconciliation":
        f["Book Balance"] = f'=IF(A{row}="","",IFERROR(VLOOKUP(A{row},\'Bank Accounts\'!$A$2:$F${CAPACITY+1},5,FALSE),0)+SUMIFS(\'Cash Transactions\'!$G$2:$G${CAPACITY+1},\'Cash Transactions\'!$C$2:$C${CAPACITY+1},A{row},\'Cash Transactions\'!$F$2:$F${CAPACITY+1},"Receipt")-SUMIFS(\'Cash Transactions\'!$G$2:$G${CAPACITY+1},\'Cash Transactions\'!$C$2:$C${CAPACITY+1},A{row},\'Cash Transactions\'!$F$2:$F${CAPACITY+1},"Payment"))'
        f["Unreconciled Items"] = f'=IF(A{row}="","",COUNTIFS(\'Cash Transactions\'!$C$2:$C${CAPACITY+1},A{row},\'Cash Transactions\'!$I$2:$I${CAPACITY+1},"No"))'
        f["Difference"] = f'=IF(A{row}="","",C{row}-D{row})'
        f["Status"] = f'=IF(A{row}="","",IF(F{row}=0,"Reconciled","Review"))'
    elif sheet in ("Invoices Payable", "Invoices Receivable"):
        f["Outstanding"] = f'=IF(A{row}="","",MAX(0,G{row}-H{row}))'
        f["Age Days"] = f'=IF(A{row}="","",IF(I{row}<=0,0,MAX(0,TODAY()-D{row})))'
    elif sheet == "Advances":
        f["Outstanding"] = f'=IF(A{row}="","",MAX(0,F{row}-G{row}))'
        f["Age Days"] = f'=IF(A{row}="","",IF(H{row}<=0,0,MAX(0,TODAY()-D{row})))'
    elif sheet == "Reimbursements":
        f["Outstanding"] = f'=IF(A{row}="","",MAX(0,IF(G{row}="",F{row},G{row})-H{row}))'
    elif sheet == "Purchase Orders":
        f["Open Commitment"] = f'=IF(A{row}="","",MAX(0,G{row}-H{row}))'
    elif sheet == "Budget Actuals":
        f["Budget"] = f'=IF(OR(B{row}="",C{row}="",D{row}=""),"",SUMIFS(Budgets!$E$2:$E${CAPACITY+1},Budgets!$A$2:$A${CAPACITY+1},A{row},Budgets!$B$2:$B${CAPACITY+1},B{row},Budgets!$C$2:$C${CAPACITY+1},C{row},Budgets!$D$2:$D${CAPACITY+1},D{row}))'
        f["Actual"] = f'=IF(OR(B{row}="",C{row}="",D{row}=""),"",SUMIFS(Expenses!$F$2:$F${CAPACITY+1},Expenses!$A$2:$A${CAPACITY+1},B{row},Expenses!$B$2:$B${CAPACITY+1},D{row},Expenses!$C$2:$C${CAPACITY+1},C{row}))'
        f["Committed"] = f'=IF(OR(B{row}="",C{row}="",D{row}=""),"",SUMIFS(\'Purchase Orders\'!$I$2:$I${CAPACITY+1},\'Purchase Orders\'!$D$2:$D${CAPACITY+1},C{row},\'Purchase Orders\'!$E$2:$E${CAPACITY+1},"*"))'
        f["Available"] = f'=IF(B{row}="","",F{row}-G{row}-H{row})'
        f["Utilization %"] = f'=IF(OR(B{row}="",F{row}=0),"",(G{row}+H{row})/F{row})'
    elif sheet == "Month MIS":
        f["Revenue"] = f'=IF(A{row}="","",SUMIF(Revenue!$A$2:$A${CAPACITY+1},A{row},Revenue!$E$2:$E${CAPACITY+1}))'
        f["Operating Expenses"] = f'=IF(A{row}="","",SUMIF(Expenses!$A$2:$A${CAPACITY+1},A{row},Expenses!$F$2:$F${CAPACITY+1}))'
        f["Operating Surplus"] = f'=IF(A{row}="","",B{row}-C{row})'
        f["Cash Receipts"] = f'=IF(A{row}="","",SUMIFS(\'Cash Transactions\'!$G$2:$G${CAPACITY+1},\'Cash Transactions\'!$B$2:$B${CAPACITY+1},">="&DATEVALUE(A{row}&"-01"),\'Cash Transactions\'!$B$2:$B${CAPACITY+1},"<"&EDATE(DATEVALUE(A{row}&"-01"),1),\'Cash Transactions\'!$F$2:$F${CAPACITY+1},"Receipt"))'
        f["Cash Payments"] = f'=IF(A{row}="","",SUMIFS(\'Cash Transactions\'!$G$2:$G${CAPACITY+1},\'Cash Transactions\'!$B$2:$B${CAPACITY+1},">="&DATEVALUE(A{row}&"-01"),\'Cash Transactions\'!$B$2:$B${CAPACITY+1},"<"&EDATE(DATEVALUE(A{row}&"-01"),1),\'Cash Transactions\'!$F$2:$F${CAPACITY+1},"Payment"))'
        f["Net Cash Flow"] = f'=IF(A{row}="","",E{row}-F{row})'
        f["AP Outstanding"] = f'=IF(A{row}="","",SUM(\'Invoices Payable\'!$I$2:$I${CAPACITY+1}))'
        f["AR Outstanding"] = f'=IF(A{row}="","",SUM(\'Invoices Receivable\'!$I$2:$I${CAPACITY+1}))'
    return f


def load_csv(sheet: str, headers: list[str], datasets: Path) -> list[dict[str, str]]:
    source_files = {
        "Chart of Accounts": ("chart_of_accounts",),
        "Cost Centers": ("cost_centers", "departments"),
        "Employees": ("employees",),
        "Vendors": ("vendors", "suppliers"),
        "Invoices Payable": ("invoices_payable", "supplier_invoices"),
        "Journal Entries": ("journal_entries", "journal_register"),
        "Journal Lines": ("journal_lines",),
        "Advances": ("advances", "employee_advances"),
        "Reimbursements": ("reimbursements",),
        "Cash Transactions": ("cash_transactions", "petty_cash", "bank_statement"),
        "Budgets": ("budgets", "budget_allocation"),
        "Audit Log": ("audit_log", "audit_observations"),
    }
    path = next((datasets / f"{filename}.csv" for filename in source_files.get(sheet, (snake(sheet),))
                 if (datasets / f"{filename}.csv").is_file()), datasets / f"{snake(sheet)}.csv")
    if not path.is_file():
        return []
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None:
            return []
        aliases = {
            "financial_year": "Fiscal Year", "period": "Period", "department_id": "Cost Center",
            "location_id": "Project ID", "line_number": "Line No", "line_no": "Line No",
            "debit_paise": "Debit", "credit_paise": "Credit", "debit_inr": "Debit", "credit_inr": "Credit",
            "approved_budget_inr": "Budget Amount",
            "journal_date": "Date", "journal_id": "Journal ID", "journal_line_id": "Line No",
            "source_type": "Source", "description": "Description", "account_code": "Account Code",
            "account_name": "Account Name", "account_type": "Account Type", "normal_balance": "Normal Balance",
            "category": "Description", "active": "Active", "employee_id": "Employee ID",
            "employee_name": "Employee Name", "supplier_id": "Vendor ID", "supplier_name": "Vendor Name",
            "invoice_id": "Invoice ID", "invoice_date": "Invoice Date", "due_date": "Due Date",
            "amount_inr": "Amount", "amount": "Amount", "issue_date": "Issue Date", "purpose": "Purpose",
            "claim_id": "Claim ID", "submission_date": "Submission Date", "status": "Status",
            "transaction_date": "Date", "statement_date": "Date", "bank_account": "Bank Account ID",
            "transaction_type": "Direction", "direction": "Direction", "matched": "Reconciled",
        }
        mapping = {}
        for key in reader.fieldnames:
            normalized = aliases.get(key.lower(), key)
            if normalized in headers:
                mapping[key] = normalized
        numeric = {"Line No", "Budget", "Budget Amount", "Amount", "Paid Amount", "Received Amount", "Debit", "Credit", "Opening Balance", "Closing Balance", "Period Debits", "Period Credits", "Actual", "Committed", "Available", "Opening Cash", "Receipts", "Payments", "Net Change", "Statement Balance", "Book Balance", "Difference", "Approved Amount", "Liquidated Amount", "Taxable Base", "Rate", "Tax Amount"}
        date_fields = {"Date", "Invoice Date", "Due Date", "Issue Date", "Submission Date", "Statement Date"}
        result = []
        for row in reader:
            record = {}
            for key, value in row.items():
                if key not in mapping or value in (None, ""):
                    continue
                target = mapping[key]
                if key.lower() in {"debit_paise", "credit_paise"}:
                    value = float(value) / 100
                elif target in numeric:
                    try:
                        value = int(value) if target == "Line No" else float(value)
                    except ValueError:
                        pass
                elif target in date_fields and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
                    try:
                        value = date.fromisoformat(value)
                    except ValueError:
                        pass
                record[target] = value
            result.append(record)
        return result


def synthetic_data() -> dict[str, list[dict[str, Any]]]:
    """Small, explicitly fictitious linked example used only for demo output."""
    return {
        "Chart of Accounts": [
            {"Account Code": "1000", "Account Name": "Operating Cash", "Account Type": "Asset", "Normal Balance": "Debit", "Active": "Yes"},
            {"Account Code": "4000", "Account Name": "Program Revenue", "Account Type": "Revenue", "Normal Balance": "Credit", "Active": "Yes"},
            {"Account Code": "6000", "Account Name": "Program Expense", "Account Type": "Expense", "Normal Balance": "Debit", "Active": "Yes"},
        ],
        "Cost Centers": [{"Cost Center": "CC-001", "Name": "General Operations", "Department": "Administration", "Active": "Yes"}],
        "Vendors": [{"Vendor ID": "V-001", "Vendor Name": "Example Supply Co.", "Payment Terms": "Net 30", "Active": "Yes"}],
        "Customers": [{"Customer ID": "C-001", "Customer Name": "Example Foundation", "Payment Terms": "Net 30", "Active": "Yes"}],
        "Bank Accounts": [{"Bank Account ID": "BANK-001", "Bank Name": "Demo Bank", "Account Name": "Operating", "Currency": "USD", "Opening Balance": 10000, "Active": "Yes"}],
        "Journal Lines": [
            {"Journal ID": "JE-2026-001", "Line No": 1, "Account Code": "1000", "Cost Center": "CC-001", "Debit": 1200, "Credit": 0, "Memo": "Fictitious monthly grant receipt"},
            {"Journal ID": "JE-2026-001", "Line No": 2, "Account Code": "4000", "Cost Center": "CC-001", "Debit": 0, "Credit": 1200, "Memo": "Fictitious monthly grant receipt"},
            {"Journal ID": "JE-2026-002", "Line No": 1, "Account Code": "6000", "Cost Center": "CC-001", "Debit": 250, "Credit": 0, "Memo": "Fictitious office supplies"},
            {"Journal ID": "JE-2026-002", "Line No": 2, "Account Code": "1000", "Cost Center": "CC-001", "Debit": 0, "Credit": 250, "Memo": "Fictitious office supplies"},
        ],
        "Account Ledger": [{"Account Code": code, "Opening Balance": 0} for code in ("1000", "4000", "6000")],
        "Trial Balance": [{"Account Code": code} for code in ("1000", "4000", "6000")],
        "Cash Transactions": [{"Transaction ID": "CASH-001", "Date": date(2026, 1, 15), "Bank Account ID": "BANK-001", "Description": "Demo grant receipt", "Direction": "Receipt", "Amount": 1200, "Reconciled": "No"}],
        "Invoices Payable": [{"Invoice ID": "AP-001", "Vendor ID": "V-001", "Invoice Date": date(2026, 1, 10), "Due Date": date(2026, 2, 9), "Period": "2026-01", "Description": "Demo supplies", "Amount": 250, "Paid Amount": 0, "Status": "Open"}],
        "Invoices Receivable": [{"Invoice ID": "AR-001", "Customer ID": "C-001", "Invoice Date": date(2026, 1, 5), "Due Date": date(2026, 2, 4), "Period": "2026-01", "Description": "Demo grant installment", "Amount": 1200, "Received Amount": 0, "Status": "Open"}],
        "Advances": [{"Advance ID": "ADV-001", "Employee ID": "E-001", "Issue Date": date(2026, 1, 5), "Due Date": date(2026, 1, 31), "Purpose": "Demo travel advance", "Amount": 300, "Liquidated Amount": 100, "Status": "Open"}],
        "Reimbursements": [{"Claim ID": "CLM-001", "Employee ID": "E-001", "Submission Date": date(2026, 1, 20), "Period": "2026-01", "Description": "Demo local transit", "Amount": 45, "Approved Amount": 45, "Paid Amount": 0, "Status": "Approved"}],
        "Revenue": [{"Period": "2026-01", "Customer ID": "C-001", "Revenue Type": "Grant", "Amount": 1200}],
        "Expenses": [{"Period": "2026-01", "Account Code": "6000", "Cost Center": "CC-001", "Expense Type": "Supplies", "Amount": 250}],
        "Month MIS": [{"Period": "2026-01"}],
    }


def build(path: Path, *, demo: bool, datasets: Path) -> None:
    wb = Workbook()
    wb.remove(wb.active)
    wb.calculation.fullCalcOnLoad = True
    wb.calculation.forceFullCalc = True
    wb.calculation.calcMode = "auto"
    sample = synthetic_data() if demo else {}
    csv_rows: dict[str, list[dict[str, Any]]] = {}
    if demo:
        for name, headers in SCHEMAS.items():
            csv_rows[name] = load_csv(name, headers, datasets)

    for name, headers in SCHEMAS.items():
        ws = wb.create_sheet(name)
        ws.sheet_view.showGridLines = False
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = f"A1:{ws.cell(1, len(headers)).column_letter}{CAPACITY+1}"
        for ci, header in enumerate(headers, 1):
            cell = ws.cell(1, ci, header)
            cell.fill = PatternFill("solid", fgColor=NAVY)
            cell.font = Font(name="Aptos", bold=True, color=WHITE, size=10)
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            cell.border = Border(bottom=Side(style="medium", color="5B9BD5"))
            ws.column_dimensions[cell.column_letter].width = min(max(len(header) + 3, 15), 28)
        ws.row_dimensions[1].height = 32
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.fitToWidth = 1
        ws.sheet_properties.tabColor = BLUE

        # Dropdowns point to named values on Lists when a list contract exists;
        # account codes use a directly bounded chart-of-accounts range.
        for (target_sheet, header), kind in DROPDOWNS.items():
            if target_sheet != name:
                continue
            col = col_index(headers, header)
            if kind == "Chart of Accounts":
                formula = f"='Chart of Accounts'!$A$2:$A${CAPACITY+1}"
            else:
                # Inline list works without a hidden auxiliary sheet; preserve short Excel list values.
                formula = '"' + ",".join(LIST_VALUES[kind]) + '"'
            dv = DataValidation(type="list", formula1=formula, allow_blank=True)
            dv.errorTitle = "Choose a listed value"
            dv.error = "Select a value from the dropdown list."
            dv.promptTitle = header
            dv.prompt = "Choose a permitted value or leave blank."
            ws.add_data_validation(dv)
            dv.add(f"{ws.cell(2, col).column_letter}2:{ws.cell(CAPACITY+1, col).column_letter}{CAPACITY+1}")

        format_through = 250  # Preformat a practical entry area; filters/formulas extend through full capacity.
        if demo:
            # User-provided CSV rows override the synthetic sample for that sheet.
            import_rows = (csv_rows.get(name) or sample.get(name, []))[:CAPACITY]
            format_through = max(format_through, len(import_rows))
            for ri, record in enumerate(import_rows, 2):
                for header, value in record.items():
                    if header in headers:
                        ws.cell(ri, col_index(headers, header), value)
        # Formulas are written across the full declared capacity, but formatting only
        # touches populated data and the first 250 editable blank rows for speed.
        for ri in range(2, CAPACITY + 2):
            for header, formula in formula_for(name, headers, ri).items():
                ci = col_index(headers, header)
                ws.cell(ri, ci, formula)
        for ri in range(2, format_through + 2):
            for ci, header in enumerate(headers, 1):
                cell = ws.cell(ri, ci)
                cell.font = Font(name="Aptos", size=10, color="404040")
                cell.alignment = Alignment(vertical="center")
                if header in {"Date", "Invoice Date", "Due Date", "Issue Date", "Start Date", "End Date", "Submission Date", "Acquisition Date", "Statement Date", "Event Date"}:
                    cell.number_format = "yyyy-mm-dd"
                elif header in {"Amount", "Debit", "Credit", "Budget", "Actual", "Committed", "Available", "Opening Balance", "Closing Balance", "Period Debits", "Period Credits", "Outstanding", "Paid Amount", "Approved Amount", "Received Amount", "Net Pay", "Gross Pay", "Employer Cost", "Cost", "Accumulated Depreciation", "Net Book Value", "Revenue", "Operating Expenses", "Operating Surplus", "Cash Receipts", "Cash Payments", "Net Cash Flow", "AP Outstanding", "AR Outstanding", "Budget Amount", "Statement Balance", "Book Balance", "Difference", "Committed Amount", "Invoiced Amount", "Open Commitment", "Liquidated Amount", "Tax Amount"}:
                    cell.number_format = '#,##0.00;[Red](#,##0.00);-'
                if header in {"Utilization %", "Rate"}:
                    cell.number_format = "0.0%"
                cell.border = Border(bottom=THIN_BLUE)
        # Formula/entry exceptions use color cues; negative balances and failed validations are highlighted.
        for h in ("Validation", "Status"):
            if h in headers:
                col = ws.cell(2, col_index(headers, h)).column_letter
                ws.conditional_formatting.add(f"{col}2:{col}{CAPACITY+1}",
                    CellIsRule(operator="equal", formula=['"CHECK DEBIT/CREDIT"'], fill=PatternFill("solid", fgColor=RED)))
        if "Available" in headers:
            col = ws.cell(2, col_index(headers, "Available")).column_letter
            ws.conditional_formatting.add(f"{col}2:{col}{CAPACITY+1}", CellIsRule(operator="lessThan", formula=["0"], fill=PatternFill("solid", fgColor=RED)))
        if name == "Read Me":
            guidance = [
                ("Purpose", "Institutional Finance MIS workbook: fictional demo or clean blank template."),
                ("Workbook version", "Generated by workbooks/generate_workbooks.py; formulas use bounded 10,000-row input ranges."),
                ("CSV source contract", "Optional datasets/<sheet_name_snake_case>.csv files. First row must contain exact worksheet column headers; unknown columns are rejected."),
                ("Blank template", "Contains headers, validation, formatting and blank-safe formulas only. No transaction, master, or demo values."),
                ("Formula capacity", f"Rows 2 through {CAPACITY+1}; add records within these ranges for formulas and rollups to include them."),
                ("Formula caveat", "Illustrative, not accounting-system controls: ledger totals include all journal lines regardless of posted status/period; journal line validation checks each line's debit/credit shape, not whole-journal balance."),
                ("Additional caveats", "Budget actual/commit, cash, invoice, advance, reimbursement and monthly MIS calculations are simplified examples; see README for definitions and known limitations."),
                ("Compatibility", "No VBA, macros, external workbook links, or dynamic-array functions. Excel/LibreOffice recalculation may be needed to display formula results."),
                ("Security", "Do not enter real bank details, tax identifiers, payroll or personal data in demo workbooks."),
            ]
            for ri, pair in enumerate(guidance, 2):
                ws.cell(ri, 1, pair[0]); ws.cell(ri, 2, pair[1])
                ws.cell(ri, 1).font = Font(bold=True, color=BLUE)
                ws.cell(ri, 2).alignment = Alignment(wrap_text=True, vertical="top")
            ws.column_dimensions["A"].width = 25
            ws.column_dimensions["B"].width = 110
            for ri in range(2, 2 + len(guidance)):
                ws.row_dimensions[ri].height = 34

    wb.save(path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=OUT, help="Output directory (default: this module's directory)")
    parser.add_argument("--datasets-dir", type=Path, default=ROOT / "datasets", help="Optional CSV source directory")
    parser.add_argument("--demo-name", default="institutional_finance_demo.xlsx")
    parser.add_argument("--blank-name", default="institutional_finance_blank_template.xlsx")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    build(args.output_dir / args.demo_name, demo=True, datasets=args.datasets_dir)
    build(args.output_dir / args.blank_name, demo=False, datasets=args.datasets_dir)
    print(f"Created {args.output_dir / args.demo_name}")
    print(f"Created {args.output_dir / args.blank_name}")


if __name__ == "__main__":
    main()
