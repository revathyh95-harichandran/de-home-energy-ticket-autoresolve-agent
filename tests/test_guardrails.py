"""Each deterministic guardrail is tested on its own."""

from resolver.guardrails import apply_guardrails

ALLOW = ["installation_date", "battery_zero", "bill_higher", "feed_in_missing", "product_question"]
SOURCES = '{"get_installation_status": {"status": "installation_scheduled", "scheduled_date": "2026-12-14"}}'


def decision(action="AUTO_RESOLVE", reply="Your installation is on 2026-12-14 (HC-05).", confidence=0.95, team=None):
    """Build a model-style decision for the tests."""
    return {"action": action, "team": team, "reply_draft": reply, "confidence": confidence}


def test_good_auto_reply_passes():
    """A grounded, confident reply on an allowlisted intent stays AUTO_RESOLVE."""
    out = apply_guardrails("installation_date", decision(), [], [], SOURCES + " HC-05", 0.8, ALLOW)
    assert out["action"] == "AUTO_RESOLVE" and out["guardrail_notes"] == []


def test_1_safety_never_gets_an_auto_reply():
    """Guardrail 1: a safety hit escalates and drops the reply, even if the model wanted to answer."""
    out = apply_guardrails("installation_date", decision(), ["smoke"], [], SOURCES, 0.8, ALLOW)
    assert out["action"] == "ESCALATE" and out["reply"] == ""


def test_2_allowlist_and_threshold():
    """Guardrail 2: no auto-reply for intents off the allowlist or below the confidence threshold."""
    off_list = apply_guardrails("meter_reading", decision(), [], [], SOURCES + " HC-05", 0.8, ALLOW)
    unsure = apply_guardrails("installation_date", decision(confidence=0.5), [], [], SOURCES + " HC-05", 0.8, ALLOW)
    assert off_list["action"] == "ROUTE" and off_list["team"] == "metering_grid"
    assert unsure["action"] == "ROUTE" and unsure["team"] == "installation_scheduling"


def test_3_ungrounded_number_is_downgraded():
    """Guardrail 3: a date that is not in the lookup results turns the auto-reply into a routed draft."""
    out = apply_guardrails("installation_date", decision(reply="Your installation is on 2026-12-20 (HC-05)."),
                           [], [], SOURCES + " HC-05", 0.8, ALLOW)
    assert out["action"] == "ROUTE"
    assert out["grounding_errors"] == ["2026-12-20"]
    assert "Your installation" in out["reply"]  # the draft stays as help for the colleague


def test_4_escalation_words():
    """Guardrail 4: cancellation, legal threats and anger go to a person."""
    out = apply_guardrails("bill_higher", decision(), [], ["lawyer"], SOURCES, 0.8, ALLOW)
    assert out["action"] == "ESCALATE"


def test_route_gets_a_valid_team():
    """A routed ticket with a missing or invented team gets the default team of its intent."""
    out = apply_guardrails("bill_higher", decision(action="ROUTE", team="sales"), [], [], SOURCES, 0.8, ALLOW)
    assert out["team"] == "billing"
