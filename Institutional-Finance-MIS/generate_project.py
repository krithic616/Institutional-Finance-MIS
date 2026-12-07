#!/usr/bin/env python3
"""Refresh V2 derived database, dashboard and QA from bundled CSV snapshots.
The delivered XLSX, DOCX and ERD files are preserved; this is not a full from-scratch generator.
"""
import subprocess,sys
from pathlib import Path
R=Path(__file__).resolve().parent
for script in ['database/import_datasets.py','dashboard/build_dashboard.py','testing/run_qa.py']:
    subprocess.run([sys.executable,str(R/script)],cwd=R,check=True)
