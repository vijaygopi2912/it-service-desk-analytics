"""Before/after example for the docs: one incident's raw event rows next to its single clean row.
Writes reports/before_after.md."""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "service_desk.duckdb"), read_only=True)
# an incident with a handover, a wait on the user and a missed deadline, and not too many events
inc = con.sql("""select incident_id from fct_incidents
                 where handovers >= 1 and ever_awaiting_user and missed_deadline = 1 and event_count between 5 and 7
                 order by incident_id limit 1""").fetchall()[0][0]
raw = con.sql(f"""select incident_id, update_number as sys_mod_count, incident_state, strftime(event_at, '%d/%m/%Y %H:%M') as sys_updated_at,
                         made_sla, reassignment_count, assignment_group
                  from stg_incident_events where incident_id = '{inc}' order by event_seq""").df()
clean = con.sql(f"""select incident_id, priority, handovers, ever_awaiting_user, met_deadline,
                           round(hours_to_resolve, 1) as hours_to_resolve, round(hours_new, 1) as hours_new,
                           round(hours_active, 1) as hours_active, round(hours_awaiting_user, 1) as hours_awaiting_user
                    from fct_incidents where incident_id = '{inc}'""").df()
md = ["**Before: event log (one row per update)**", "", raw.to_markdown(index=False), "",
      "**After: `fct_incidents` (one row per ticket)**", "", clean.to_markdown(index=False), ""]
(ROOT / "reports" / "before_after.md").write_text("\n".join(md))
print("\n".join(md))
