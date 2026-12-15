-- Missed-deadline rate for each value of each driver, in one long table.
-- Power BI: filter on `dimension`, plot `segment` against `missed_rate`.

{% set dims = {
    'Priority': 'priority',
    'Category': 'category',
    'Team': 'assignment_group',
    'Handovers': 'handover_band',
    'Reopened': "case when was_reopened then 'Reopened' else 'Not reopened' end",
    'Waited on user': "case when ever_awaiting_user then 'Waited on user' else 'Never waited on user' end",
    'Over a day in New': "case when waited_over_day_in_new then 'Over a day in New' else 'Under a day in New' end",
} %}

{% for label, expr in dims.items() %}
select
    '{{ label }}'                       as dimension,
    {{ expr }}                          as segment,
    is_in_scope_priority,
    count(*)                            as incidents,
    cast(sum(missed_deadline) as integer) as missed,
    avg(missed_deadline)                as missed_rate
from {{ ref('fct_incidents') }}
group by all
{% if not loop.last %}union all{% endif %}
{% endfor %}
