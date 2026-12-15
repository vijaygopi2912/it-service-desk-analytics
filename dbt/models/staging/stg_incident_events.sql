-- One row per event (an update to an incident), with clean names and types.
-- '?' means unknown in the source, so it becomes NULL here.

with source as (
    select * from {{ source('servicenow', 'incident_events') }}
),

typed as (
    select
        number                                                  as incident_id,
        cast(sys_mod_count as integer)                          as update_number,
        strptime(sys_updated_at, '%d/%m/%Y %H:%M')              as event_at,
        -- '-100' appears on 5 rows of 2 incidents: not a real state
        case when incident_state = '-100' then 'Unknown' else incident_state end as incident_state,
        cast(active as boolean)                                 as is_active,
        cast(made_sla as boolean)                               as made_sla,
        cast(reassignment_count as integer)                     as reassignment_count,
        cast(reopen_count as integer)                           as reopen_count,
        strptime(opened_at, '%d/%m/%Y %H:%M')                   as opened_at,
        strptime(nullif(resolved_at, '?'), '%d/%m/%Y %H:%M')    as resolved_at,
        strptime(closed_at, '%d/%m/%Y %H:%M')                   as closed_at,
        priority,
        impact,
        urgency,
        nullif(category, '?')                                   as category,
        nullif(subcategory, '?')                                as subcategory,
        nullif(u_symptom, '?')                                  as symptom,
        nullif(assignment_group, '?')                           as assignment_group,
        nullif(assigned_to, '?')                                as assigned_to,
        nullif(contact_type, '?')                               as contact_type,
        nullif(location, '?')                                   as location,
        cast(knowledge as boolean)                              as knowledge_flag,
        nullif(closed_code, '?')                                as closed_code
    from source
)

select
    *,
    -- time order inside an incident; update_number breaks ties
    row_number() over (partition by incident_id order by event_at, update_number) as event_seq,
    -- the final state is the event with the highest update_number
    row_number() over (partition by incident_id order by update_number desc, event_at desc) = 1 as is_final_event
from typed
