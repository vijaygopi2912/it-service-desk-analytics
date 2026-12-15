"""Run the whole project on the committed sample, in order.

    python run_all.py

Steps: dbt build (models + tests) -> analysis -> what-if workbook -> Power BI CSVs -> before/after example.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = sys.executable
steps = [
    (["dbt", "build", "--profiles-dir", "."], ROOT / "dbt"),
    ([PY, "analysis/analyse.py"], ROOT),
    ([PY, "analysis/build_what_if.py"], ROOT),
    ([PY, "scripts/export_powerbi.py"], ROOT),
    ([PY, "scripts/before_after.py"], ROOT),
]
for cmd, cwd in steps:
    print(f"\n=== {' '.join(cmd)} ===", flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)
print("\nDone. See reports/ and docs/images/.")
