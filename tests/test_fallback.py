"""When the model fails, the same graph falls back to rules and marks the ticket."""

from resolver.graph import TicketGraph
from resolver.llm import LLMError
from resolver.tickets import load_tickets


class BrokenModel:
    """A model that always answers with something that is not valid JSON."""

    def chat_json(self, messages):
        raise LLMError("invalid JSON: Expecting value")


class WrongShapeModel:
    """A model that returns JSON, but not in the required shape."""

    def chat_json(self, messages):
        return {"intent": "something_else", "language": "fr"}, {"latency_s": 0.1, "tokens_in": 5,
                                                                 "tokens_out": 5, "cached": True}


def test_invalid_json_falls_back_to_rules():
    """An unusable answer gives the same result as rules mode, with fallback=True."""
    ticket = next(t for t in load_tickets("test") if "Brandgeruch" not in t["body"])
    rules_state = TicketGraph("rules", None, 0.7, save=False).run(ticket)
    broken_state = TicketGraph("agent", BrokenModel(), 0.7, save=False).run(ticket)
    assert broken_state["fallback"] is True
    assert broken_state["final"]["action"] == rules_state["final"]["action"]
    assert broken_state["final"]["team"] == rules_state["final"]["team"]


def test_wrong_shape_falls_back_to_rules():
    """JSON with an unknown intent fails validation and also falls back."""
    ticket = load_tickets("test")[1]
    state = TicketGraph("agent", WrongShapeModel(), 0.7, save=False).run(ticket)
    assert state["fallback"] is True
    assert "understand" in state["fallback_reason"]
