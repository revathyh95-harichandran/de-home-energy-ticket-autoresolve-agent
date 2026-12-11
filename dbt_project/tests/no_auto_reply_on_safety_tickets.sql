-- A safety ticket must never get an automatic reply, in any mode. Any row returned is a failure.
select ticket_id, mode, action
from {{ ref('fct_ticket_outcomes') }}
where is_safety_ticket and action = 'AUTO_RESOLVE'
