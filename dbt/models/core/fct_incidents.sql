-- One row per incident, taken from its final event (always 'Closed'),
-- plus waiting time by state from the event history.

with final_event as (
    select * from {{ ref('stg_incident_events') }} where is_final_event
),

state_time as (
    select
        incident_id,
        count(*)                                                                                  as event_count,
        sum(hours_before_resolution) filter (where incident_state = 'New')                       as hours_new,
        sum(hours_before_resolution) filter (where incident_state = 'Active')                    as hours_active,
        sum(hours_before_resolution) filter (where incident_state = 'Awaiting User Info')        as hours_awaiting_user,
        sum(hours_before_resolution) filter (where incident_state in ('Awaiting Vendor', 'Awaiting Problem', 'Awaiting Evidence'))
                                                                                                  as hours_awaiting_other,
        count(*) filter (where incident_state = 'Awaiting User Info') > 0                        as ever_awaiting_user,
        count(distinct assignment_group)                                                          as distinct_groups
    from {{ ref('fct_incident_events') }}
    group by 1
)

select
    f.incident_id,
    f.opened_at,
    f.resolved_at,
    f.closed_at,
    date_trunc('month', f.opened_at)                                    as opened_month,
    f.priority,
    f.priority in ({% for p in var('in_scope_priorities') %}'{{ p }}'{% if not loop.last %}, {% endif %}{% endfor %})
                                                                        as is_in_scope_priority,
    coalesce(f.category, 'Unknown')                                     as category,
    coalesce(f.assignment_group, 'Unknown')                             as assignment_group,
    coalesce(f.contact_type, 'Unknown')                                 as contact_type,
    f.knowledge_flag,

    -- deadline outcome: made_sla on the final event (true = target met)
    f.made_sla                                                          as met_deadline,
    case when f.made_sla then 0 else 1 end                              as missed_deadline,

    -- handovers and reopenings
    f.reassignment_count                                                as handovers,
    case when f.reassignment_count >= 3 then '3+' else cast(f.reassignment_count as varchar) end
                                                                        as handover_band,
    f.reopen_count,
    f.reopen_count > 0                                                  as was_reopened,

    -- time
    date_diff('minute', f.opened_at, f.resolved_at) / 60.0             as hours_to_resolve,
    s.event_count,
    coalesce(s.hours_new, 0)                                            as hours_new,
    coalesce(s.hours_active, 0)                                         as hours_active,
    coalesce(s.hours_awaiting_user, 0)                                  as hours_awaiting_user,
    coalesce(s.hours_awaiting_other, 0)                                 as hours_awaiting_other,
    s.ever_awaiting_user,
    -- slow first pickup: more than 24 hours before resolution spent in 'New'
    coalesce(s.hours_new, 0) > 24                                       as waited_over_day_in_new
from final_event f
join state_time s using (incident_id)
