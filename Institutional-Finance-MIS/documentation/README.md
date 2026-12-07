# Educational Finance Records MIS documentation

This folder contains editable Word documentation for the fictional research-institution finance MIS sample. The documents cover the project, accounting procedures, beginner use and interview preparation. All sample records are fictional; no statutory, tax, government-accounting or compliance conclusion is made.

## Regenerate

From the repository root, with the existing `python-docx` dependency installed:

```sh
python3 documentation/generate_docs.py
```

The generator writes four `.docx` files in this folder and 20 individually designed editable `.docx` forms in `templates/`. It uses only the Python standard library and `python-docx`; it does not modify application, database, dashboard, workbook, dataset or QA code. The user manual embeds actual dashboard images from `screenshots/` when present. If `screenshots/workbook_demo_home.png` is absent, the manual explicitly labels it unavailable rather than fabricating a screenshot. Re-run the generator after adding that screenshot to include it.

## Generated documentation

- `project_report.docx` — scope, double-entry conventions, budget/accounting distinctions, data architecture, dashboard/database controls, QA and limitations.
- `sop.docx` — 18 distinct accounting procedures and monthly MIS/audit-closure notes.
- `user_manual.docx` — beginner workflow with actual available screenshots.
- `interview_prep.docx` — three ATS-oriented bullets, 30-second and 2-minute narratives, 35 accounting Q&As and core terms.

All 20 Word forms are purpose-specific, editable training samples. Follow actual institutional policy and authorized evidence requirements for any real work; these artifacts are not official records or approved procedures.
