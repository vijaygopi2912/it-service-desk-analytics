-- Where waiting time builds up: hours before resolution, by state and outcome.

select
    e.incident_state,
    case when i.met_deadline then 'Met' else 'Missed' end    as deadline_outcome,
    i.is_in_scope_priority,
    count(distinct e.incident_id)                             as incidents_with_state,
    sum(e.hours_before_resolution)                            as total_hours,
    sum(e.hours_before_resolution) / count(distinct e.incident_id) as avg_hours_per_incident_with_state
from {{ ref('fct_incident_events') }} e
join {{ ref('fct_incidents') }} i using (incident_id)
where e.incident_state not in ('Resolved', 'Closed')
group by all
