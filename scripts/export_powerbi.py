"""Export the dbt marts to CSV for Power BI Desktop (powerbi/data/)."""
import json
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "powerbi" / "data"
OUT.mkdir(parents=True, exist_ok=True)

con = duckdb.connect(str(ROOT / "service_desk.duckdb"), read_only=True)
tables = {
    "incidents": """select incident_id, opened_at, resolved_at, closed_at, opened_month, priority,
                           is_in_scope_priority, category, assignment_group, contact_type,
                           met_deadline, missed_deadline, handovers, handover_band, reopen_count, was_reopened,
                           ever_awaiting_user, waited_over_day_in_new, round(hours_to_resolve, 2) as hours_to_resolve,
                           round(hours_new, 2) as hours_new, round(hours_active, 2) as hours_active,
                           round(hours_awaiting_user, 2) as hours_awaiting_user,
                           round(hours_awaiting_other, 2) as hours_awaiting_other
                    from fct_incidents order by incident_id""",
    "missed_by_segment": "select * from mart_missed_by_segment order by dimension, segment, is_in_scope_priority",
    "state_time": "select * from mart_state_time order by incident_state, deadline_outcome, is_in_scope_priority",
    "monthly": "select * from mart_monthly order by opened_month, is_in_scope_priority",
}
for name, sql in tables.items():
    df = con.sql(sql).df()
    df.to_csv(OUT / f"{name}.csv", index=False, float_format="%.4f")
    print(f"{name}.csv: {len(df):,} rows")

fixes = pd.DataFrame(json.loads((ROOT / "reports" / "what_if.json").read_text())["fixes"])
fixes.to_csv(OUT / "fixes.csv", index=False)
print(f"fixes.csv: {len(fixes)} rows")
