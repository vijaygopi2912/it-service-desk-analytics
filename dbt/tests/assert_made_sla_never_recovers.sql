-- made_sla can go from true to false but never back (see docs/data-decisions.md).
-- If this ever fails, our reading of made_sla needs to be checked again.
select incident_id, event_seq
from (
    select incident_id, event_seq, made_sla,
           lag(made_sla) over (partition by incident_id order by update_number, event_at) as previous_made_sla
    from {{ ref('stg_incident_events') }}
)
where previous_made_sla = false and made_sla = true
