-- Intent x mode: which use case saves the most staff minutes per week? (assumptions in config.yaml)
{% set minutes = var('handling_minutes') %}
with per_intent as (
    select
        mode,
        true_intent,
        count(*) as tickets,
        count(distinct ticket_week) as weeks,
        sum(case when auto_resolved_correctly then 1 else 0 end) as auto_resolved_correctly,
        sum(case when routed_correctly then 1 else 0 end) as routed_correctly
    from {{ ref('fct_ticket_outcomes') }}
    group by mode, true_intent
),

with_minutes as (
    select
        *,
        case true_intent
            {% for intent, value in minutes.items() %}
            when '{{ intent }}' then {{ value }}
            {% endfor %}
            else 0
        end as handling_minutes
    from per_intent
)

select
    mode,
    true_intent as intent,
    tickets,
    tickets * 1.0 / weeks as tickets_per_week,
    handling_minutes,
    auto_resolved_correctly * 1.0 / tickets as share_auto_resolved_correctly,
    (auto_resolved_correctly * handling_minutes
        + routed_correctly * {{ var('lookup_minutes_saved_on_route') }}) * 1.0 / weeks as minutes_saved_per_week,
    (auto_resolved_correctly * handling_minutes
        + routed_correctly * {{ var('lookup_minutes_saved_on_route') }}) * 1.0 / weeks / 60.0
    * {{ var('eur_per_agent_hour') }} as eur_saved_per_week
from with_minutes
