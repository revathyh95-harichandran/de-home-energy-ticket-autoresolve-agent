# resolver
In plain words: the ticket pipeline (mask -> safety rule -> understand -> lookups -> decide -> guardrails -> save).
In: one ticket (subject, body, customer id, time) and read-only access to the account data.
Out: one proposal (action, team, reply draft, 3-line summary, facts used) with status PENDING.
`graph.py` wires the steps; `rules.py` is the no-model mode and the fallback; `tools.py` holds the lookups.
