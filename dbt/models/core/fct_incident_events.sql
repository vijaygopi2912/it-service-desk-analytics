-- Event history: how long each incident sat in each state.
-- Each event starts a spell in its state; the spell ends at the next event.
-- Only time before the ticket was resolved counts as working/waiting time,
-- because 'Resolved' tickets auto-close about 5 days later.

with events as (
    select
        *,
        lead(event_at) over (partition by incident_id order by event_seq) as next_event_at,
        coalesce(resolved_at, closed_at) as work_end_at
    from {{ ref('stg_incident_events') }}
)

select
    incident_id,
    event_seq,
    update_number,
    incident_state,
    event_at,
    next_event_at,
    made_sla,
    assignment_group,
    priority,
    is_final_event,
    -- full length of the spell (0 for the last event)
    coalesce(date_diff('minute', event_at, next_event_at), 0) / 60.0 as hours_in_state,
    -- part of the spell before the ticket was resolved
    greatest(
        date_diff('minute', event_at, least(coalesce(next_event_at, event_at), work_end_at)),
        0
    ) / 60.0 as hours_before_resolution
from events
