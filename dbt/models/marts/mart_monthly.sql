-- Monthly volume and missed-deadline rate by month opened.

select
    opened_month,
    is_in_scope_priority,
    count(*)                     as incidents,
    cast(sum(missed_deadline) as integer) as missed,
    avg(missed_deadline)         as missed_rate,
    median(hours_to_resolve)     as median_hours_to_resolve
from {{ ref('fct_incidents') }}
group by all
