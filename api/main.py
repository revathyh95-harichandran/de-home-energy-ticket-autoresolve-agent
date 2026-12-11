"""HTTP API: POST /tickets returns a proposal; GET /health says if the service is up.

Run: uvicorn api.main:app --reload
"""

from datetime import datetime

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from resolver.modes import make_graph

app = FastAPI(title="Home-energy ticket resolver")


class TicketIn(BaseModel):
    """A new ticket as the helpdesk would send it."""
    ticket_id: str = Field(pattern=r"^[A-Z0-9-]{3,20}$")
    customer_id: str = Field(pattern=r"^C\d{5}$")
    subject: str = Field(max_length=300)
    body: str = Field(max_length=5000)
    channel: str = "email"
    created_at: datetime = Field(default_factory=datetime.now)
    mode: str = Field(default="rules", pattern="^(rules|agent|agent_local)$")


@app.get("/health")
def health() -> dict:
    """Simple liveness check."""
    return {"status": "ok"}


@app.post("/tickets")
def create_proposal(ticket: TicketIn) -> dict:
    """Run the ticket through the pipeline and return the proposal (saved as PENDING)."""
    data = ticket.model_dump()
    mode = data.pop("mode")
    try:
        state = make_graph(mode).run(data)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    final = state["final"]
    return {"ticket_id": ticket.ticket_id, "mode": mode, "intent": state["understanding"]["intent"],
            "action": final["action"], "team": final["team"], "reply_draft": final["reply"],
            "case_summary": state["decision"].get("case_summary", ""),
            "facts_used": state["decision"].get("facts_used", []), "guardrail_notes": final["guardrail_notes"],
            "tools_called": [call["tool"] for call in state.get("tool_calls", [])],
            "fallback": bool(state.get("fallback")), "status": "PENDING", "latency_s": state["latency_s"]}
