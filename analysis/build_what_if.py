"""Build the what-if workbook (reports/what_if_fixes.xlsx) with LIVE Excel formulas,
plus the same numbers in reports/what_if.json and a chart.

Missed deadlines avoided over the period the full log covers, for each fix =
    tickets in the full log with the problem
    (24,240 in-scope tickets; 98% were opened March-May 2016, so this is about 3 months, not a year)
  x share of those tickets the fix actually reaches   (an ASSUMPTION, editable in yellow cells)
  x drop in miss probability when the problem is gone (from the adjusted model, with a 95% range)

Low end  = low reach  x low end of the model range.
High end = high reach x high end of the model range.
The three fixes overlap (a ticket can have more than one problem), so do not add them up.
"""
import json
from datetime import datetime
from pathlib import Path

import matplotlib
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
fx = pd.read_csv(ROOT / "reports" / "tables" / "fix_inputs.csv")
res = json.loads((ROOT / "reports" / "results.json").read_text())

# Assumption: a realistic fix reaches between a quarter and a half of the affected tickets.
# The same range is used for all three fixes, so the ranking comes from the data, not from this guess.
REACH_LOW, REACH_HIGH = 0.25, 0.50

YELLOW = PatternFill("solid", fgColor="FFF2CC")
BOLD = Font(bold=True)

wb = Workbook()
ws = wb.active
ws.title = "What-if"
ws["A1"] = "What-if: missed deadlines avoided by each fix, over the full log (about 3 months of tickets, March-May 2016)"
ws["A1"].font = Font(bold=True, size=14)
ws["A2"] = ("Yellow cells are assumptions you can change. Everything else is a formula. "
            "Fixes overlap, so do not add the rows together.")
top = [
    (4, "Tickets in scope in the full log (Moderate + Low; about 3 months)", res["full_data_in_scope_incidents"], "#,##0"),
    (5, "Sample tickets in scope", res["incidents_in_scope"], "#,##0"),
    (6, "Scale factor (sample to full log)", "=C4/C5", "0.00"),
    (7, "Missed-deadline rate in sample (in scope)", res["missed_rate_in_scope"], "0.0%"),
    (8, "Missed deadlines in the full log now (estimated)", "=ROUND(C4*C7,0)", "#,##0"),
]
for row, label, value, fmt in top:
    ws.cell(row, 2, label)
    ws.cell(row, 3, value).number_format = fmt

headers = ["Rank", "Fix", "Affected tickets in sample", "Affected tickets in full log",
           "Reach: low (assumption)", "Reach: high (assumption)",
           "Drop in miss chance: low", "Drop in miss chance: central", "Drop in miss chance: high",
           "Avoided: low", "Avoided: central", "Avoided: high",
           "Central as % of current misses"]
HR = 10
for c, h in enumerate(headers, start=1):
    cell = ws.cell(row=HR, column=c, value=h)
    cell.font = BOLD
    cell.alignment = Alignment(wrap_text=True, vertical="top")

python_rows = []
for i, r in enumerate(fx.itertuples(), start=HR + 1):
    ws.cell(i, 2, r.name)
    ws.cell(i, 3, r.affected_in_sample)
    ws.cell(i, 4, f"=ROUND(C{i}*$C$6,0)")
    for col, val in [(5, REACH_LOW), (6, REACH_HIGH)]:
        ws.cell(i, col, val).fill = YELLOW
    ws.cell(i, 7, r.reduction_low)
    ws.cell(i, 8, r.reduction_mid)
    ws.cell(i, 9, r.reduction_high)
    ws.cell(i, 10, f"=ROUND(D{i}*E{i}*G{i},0)")
    ws.cell(i, 11, f"=ROUND(D{i}*AVERAGE(E{i}:F{i})*H{i},0)")
    ws.cell(i, 12, f"=ROUND(D{i}*F{i}*I{i},0)")
    ws.cell(i, 13, f"=K{i}/$C$8")
    for col in (5, 6, 7, 8, 9, 13):
        ws.cell(i, col).number_format = "0.0%"
    # identical arithmetic in Python, for the docs and the chart
    in_full_log = round(r.affected_in_sample * res["full_data_in_scope_incidents"] / res["incidents_in_scope"])
    python_rows.append({
        "fix": r.fix, "name": r.name, "affected_full_log": in_full_log,
        "avoided_low": round(in_full_log * REACH_LOW * r.reduction_low),
        "avoided_central": round(in_full_log * (REACH_LOW + REACH_HIGH) / 2 * r.reduction_mid),
        "avoided_high": round(in_full_log * REACH_HIGH * r.reduction_high),
    })
last = HR + len(fx)
for i in range(HR + 1, last + 1):
    ws.cell(i, 1, f"=RANK(K{i},$K${HR + 1}:$K${last})")

notes = [
    "How to read it",
    "Affected tickets: in-scope tickets that had the problem (1+ handovers / ever in 'Awaiting User Info' / over 24h in 'New').",
    "Drop in miss chance: from the adjusted model (logistic regression controlling for priority, team, category, "
    "the other problems and the knowledge flag). Average change in predicted miss probability for affected tickets "
    "if the problem were removed. Low/high = 95% bootstrap range.",
    f"Reach: share of affected tickets a realistic fix would actually change. Assumed {REACH_LOW:.0%}-{REACH_HIGH:.0%} for all three fixes.",
    "These are associations in historical data, not proven causes. Treat the result as a sizing range, then test with a pilot.",
]
for k, t in enumerate(notes, start=last + 3):
    ws.cell(k, 2, t).font = BOLD if k == last + 3 else Font()
ws.column_dimensions["A"].width = 8
ws.column_dimensions["B"].width = 58
for col in "CDEFGHIJKLM":
    ws.column_dimensions[col].width = 14
ws.row_dimensions[HR].height = 48
wb.properties.creator = "service-desk-analytics"
wb.properties.created = wb.properties.modified = datetime(2026, 1, 1)  # fixed, so reruns give the same file
wb.save(ROOT / "reports" / "what_if_fixes.xlsx")

out = pd.DataFrame(python_rows).sort_values("avoided_central", ascending=False)
out.insert(0, "rank", range(1, len(out) + 1))
missed_full_log = round(res["full_data_in_scope_incidents"] * res["missed_rate_in_scope"])
out["central_share_of_current_misses"] = (out["avoided_central"] / missed_full_log).round(3)
summary = {"reach_low": REACH_LOW, "reach_high": REACH_HIGH, "missed_full_log_now": missed_full_log,
           "fixes": out.to_dict("records")}
(ROOT / "reports" / "what_if.json").write_text(json.dumps(summary, indent=2))
print(out.to_string(index=False), f"\nmissed in full log now: {missed_full_log}")

# chart: range per fix
fig, ax = plt.subplots(figsize=(9, 3.4))
o = out.iloc[::-1]
for y, r in enumerate(o.itertuples()):
    ax.plot([r.avoided_low, r.avoided_high], [y, y], color="#257de0", lw=8, solid_capstyle="round")
    ax.plot(r.avoided_central, y, "o", color="white", markersize=7, markeredgecolor="#191919")
    ax.text(r.avoided_high + 25, y, f"{r.avoided_low:,}-{r.avoided_high:,}  (central {r.avoided_central:,})",
            va="center", fontsize=10, color="#191919")
ax.set_yticks(range(len(o)), [f"{r.rank}. {r.name}" for r in o.itertuples()])
ax.set_xlim(0, out["avoided_high"].max() * 1.7)
ax.spines[["top", "right"]].set_visible(False)
ax.set_title("Each fix could avoid a few hundred missed deadlines in about 3 months", loc="left", fontweight="bold")
ax.set_xlabel(f"Missed deadlines avoided over the ~3-month log, out of about {missed_full_log:,} (fixes overlap: do not add)",
              color="#666666")
fig.tight_layout()
fig.savefig(ROOT / "docs" / "images" / "fix_ranges.png", dpi=150)
