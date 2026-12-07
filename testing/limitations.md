# Remaining limitations

- Source data has 20 journal lines (10 journal headers) outside FY end, and some pending payment vouchers are posted in journals. Journal source streams and employee advances, petty cash, and reimbursements are not fully linked. The dashboard labels the scopes and does not claim cross-register reconciliation.
- Full commitment tracking and opening-inclusive balances cannot be derived from the supplied records.
- The V1 Excel workbooks were preserved without formula edits; several report sheets are templates, not complete automated reports. Native Microsoft Excel recalculation and full blank-workbook workflow remain unverified.
- Word documentation and templates are preserved from V1; the manual includes earlier screenshots and has not been independently visually reviewed.
- V2 refresh script is portable but does not recreate all Office artifacts from scratch. The retained legacy component generators may not reproduce V2 precisely.
- Browser HTML-content tests are not a substitute for direct local file navigation (blocked by environment policy).
- No accounting or statutory compliance certification.
