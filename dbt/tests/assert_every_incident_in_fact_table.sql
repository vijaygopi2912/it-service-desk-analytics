-- No incident is lost or duplicated between staging and the incident table.
select
    (select count(distinct incident_id) from {{ ref('stg_incident_events') }}) as staged,
    (select count(*) from {{ ref('fct_incidents') }})                          as modelled
where staged <> modelled
