-- One row per ticket per mode: what the pipeline proposed and what it cost.
select
    ticket_id,
    mode,
    intent as proposed_intent,
    action,
    team,
    confidence,
    fallback,
    model_calls,
    tokens_in,
    tokens_out,
    latency_s,
    status
from {{ source('proposals', 'proposals') }}
