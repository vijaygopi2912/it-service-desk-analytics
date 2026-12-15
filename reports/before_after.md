**Before: event log (one row per update)**

| incident_id   |   sys_mod_count | incident_state     | sys_updated_at   | made_sla   |   reassignment_count | assignment_group   |
|:--------------|----------------:|:-------------------|:-----------------|:-----------|---------------------:|:-------------------|
| INC0001364    |               0 | Awaiting User Info | 02/03/2016 14:47 | True       |                    0 | Group 31           |
| INC0001364    |               1 | Awaiting User Info | 02/03/2016 14:47 | True       |                    0 | Group 31           |
| INC0001364    |               3 | Active             | 02/03/2016 14:54 | True       |                    0 | Group 31           |
| INC0001364    |               4 | Active             | 03/03/2016 17:02 | True       |                    1 | Group 22           |
| INC0001364    |               6 | Awaiting User Info | 07/03/2016 14:41 | True       |                    1 | Group 22           |
| INC0001364    |               7 | Resolved           | 07/03/2016 14:44 | True       |                    1 | Group 22           |
| INC0001364    |               8 | Closed             | 24/03/2016 18:40 | False      |                    1 | Group 22           |

**After: `fct_incidents` (one row per ticket)**

| incident_id   | priority     |   handovers | ever_awaiting_user   | met_deadline   |   hours_to_resolve |   hours_new |   hours_active |   hours_awaiting_user |
|:--------------|:-------------|------------:|:---------------------|:---------------|-------------------:|------------:|---------------:|----------------------:|
| INC0001364    | 3 - Moderate |           1 | True                 | False          |              120.2 |           0 |          119.8 |                   0.2 |
