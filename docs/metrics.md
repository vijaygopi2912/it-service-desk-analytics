# Metric definitions

Each metric is defined once, here, and built once, in dbt (`dbt/models/core/fct_incidents.sql`).
Python and Power BI reuse those columns; they never redefine them.

| Metric | Plain-language meaning | Built from |
|---|---|---|
| **Ticket** | One incident (one `number`, e.g. INC0000045). The raw file has many rows per ticket; we keep one. | final event per incident |
| **Final event** | The ticket's last update: the row with the highest `sys_mod_count`. Always the `Closed` event. | `stg_incident_events.is_final_event` |
| **Met deadline** | The ticket met its service target. `made_sla = true` on the final event. | `fct_incidents.met_deadline` |
| **Missed deadline** | The opposite: 1 if missed, 0 if met. | `fct_incidents.missed_deadline` |
| **Missed-deadline rate** | Missed tickets divided by all tickets in the group. | average of `missed_deadline` |
| **In scope** | Moderate and Low priority tickets (97.6% of the sample). Critical/High are shown but not modelled (see `data-decisions.md`). | `fct_incidents.is_in_scope_priority` |
| **Handovers** | Times the ticket was passed to another team or person (`reassignment_count` on the final event). Banded 0 / 1 / 2 / 3+. | `handovers`, `handover_band` |
| **Reopened** | The ticket was reopened at least once after being resolved. | `was_reopened` |
| **Waited on user** | The ticket was in `Awaiting User Info` at least once. | `ever_awaiting_user` |
| **Over a day in New** | The ticket spent more than 24 hours in state `New` before being resolved (slow first pickup). | `waited_over_day_in_new` |
| **Hours to resolve** | Hours from `opened_at` to `resolved_at`. Empty when `resolved_at` is unknown (6% of tickets). | `hours_to_resolve` |
| **Hours in a state** | Time from one event to the next, counted for the state of the first event, and only up to the moment the ticket was resolved. | `fct_incident_events.hours_before_resolution` |

Why stop the clock at "resolved"? Tickets sit in `Resolved` for about 5 days and then close
automatically. That time is not work and not waiting, so it would distort the picture.
