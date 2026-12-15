-- The final event of every incident must be 'Closed', otherwise the outcome may not be final.
select incident_id, incident_state
from {{ ref('stg_incident_events') }}
where is_final_event and incident_state <> 'Closed'
