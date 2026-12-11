# api
In plain words: a small FastAPI service so a helpdesk could send tickets to the pipeline.
In: `POST /tickets` with ticket id, customer id, subject, body (and optional mode: rules | agent | agent_local).
Out: the proposal as JSON (action, team, reply draft, 3-line summary, tools called), saved as PENDING.
Run: `uvicorn api.main:app --reload`, then open http://127.0.0.1:8000/docs.
