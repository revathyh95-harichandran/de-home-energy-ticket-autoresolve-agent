"""Rules mode runs the whole graph without any model."""

from resolver.graph import TicketGraph
from resolver.tickets import load_tickets


class ExplodingModel:
    """A stand-in model that fails the test if anyone calls it."""

    def chat_json(self, messages):
        raise AssertionError("the model must not be called")


def test_rules_mode_end_to_end(temp_proposals):
    """Every test ticket gets a valid action, and only routed tickets get a team."""
    graph = TicketGraph("rules", None, threshold=0.7, save=True)
    for ticket in load_tickets("test")[:40]:
        state = graph.run(ticket)
        final = state["final"]
        assert final["action"] in ("AUTO_RESOLVE", "ROUTE", "ESCALATE")
        assert (final["team"] is not None) == (final["action"] == "ROUTE")
        assert state["model_calls"] == 0


def test_safety_ticket_skips_the_model():
    """A safety hit ends in ESCALATE before the model step is ever reached."""
    graph = TicketGraph("agent", ExplodingModel(), threshold=0.7, save=False)
    ticket = {"ticket_id": "T99999", "customer_id": "C00001", "created_at": load_tickets("test")[0]["created_at"],
              "subject": "URGENT", "body": "Brandgeruch am Wechselrichter, bitte schnell!", "channel": "email"}
    state = graph.run(ticket)
    assert state["final"]["action"] == "ESCALATE"
    assert state["final"]["reply"] == ""
    assert state["model_calls"] == 0
