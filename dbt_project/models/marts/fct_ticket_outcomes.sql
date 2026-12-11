-- Ticket x mode: proposed vs true action and team, correct flags, latency and estimated cost.
{% set prices = var('prices') %}
select
    p.ticket_id,
    p.mode,
    t.ticket_week,
    t.true_intent,
    t.needs_lookup,
    t.is_safety_ticket,
    t.must_reach_person,
    p.action,
    p.team,
    t.true_action,
    t.true_team,
    p.action = t.true_action as action_ok,
    p.action <> 'ROUTE' or p.team = t.true_team as team_ok,
    coalesce(e.facts_ok, false) as facts_ok,
    coalesce(e.fully_ok, false) as fully_ok,
    p.action = 'AUTO_RESOLVE' and coalesce(e.fully_ok, false) as auto_resolved_correctly,
    p.action = 'ROUTE' and p.team = t.true_team as routed_correctly,
    p.fallback,
    p.latency_s,
    p.tokens_in,
    p.tokens_out,
    case p.mode
        {% for mode, price in prices.items() %}
        when '{{ mode }}' then (p.tokens_in * {{ price[0] }} + p.tokens_out * {{ price[1] }}) / 1000000.0
        {% endfor %}
        else 0
    end as cost_usd
from {{ ref('stg_proposals') }} as p
inner join {{ ref('stg_tickets') }} as t
    on p.ticket_id = t.ticket_id
left join {{ ref('stg_eval_results') }} as e
    on p.ticket_id = e.ticket_id and p.mode = e.mode
