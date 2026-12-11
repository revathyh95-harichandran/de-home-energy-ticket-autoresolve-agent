-- One row per ticket with its true outcome (labels are only used here, for measuring).
select
    t.ticket_id,
    t.created_at,
    date_trunc('week', t.created_at)::date as ticket_week,
    t.channel,
    t.split,
    l.intent as true_intent,
    l.true_action,
    l.true_team,
    l.needs_lookup,
    l.must_reach_person,
    l.intent = 'safety' as is_safety_ticket
from {{ source('energy', 'tickets') }} as t
inner join {{ source('energy', 'labels') }} as l
    on t.ticket_id = l.ticket_id
