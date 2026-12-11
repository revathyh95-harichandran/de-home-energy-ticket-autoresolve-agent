"""Deterministic guardrails that run after every decision, whoever made it (model or rules)."""

from resolver.facts import ungrounded_values
from resolver.rules import DEFAULT_TEAM

VALID_TEAMS = {"installation_scheduling", "field_service", "billing", "metering_grid", "contract_changes"}


def downgrade(intent: str, team: str | None, note: str, notes: list[str]) -> tuple[str, str]:
    """Turn an auto-reply into a routed ticket; the draft stays as help for the person."""
    notes.append(note)
    return "ROUTE", team if team in VALID_TEAMS else DEFAULT_TEAM.get(intent, "contract_changes")


def apply_guardrails(intent: str, decision: dict, safety: list[str], escalation: list[str],
                     sources: str, threshold: float, allowlist: list[str]) -> dict:
    """Return the final action, team and reply after the four guardrails, with a note for each change.

    1. safety tickets never get an auto-reply
    2. auto-resolve only for allowlisted intents with confidence >= threshold
    3. every number and date in the reply must appear in the looked-up facts (grounding)
    4. cancellation, legal threats and anger go to a person
    """
    action, team = decision.get("action", "ROUTE"), decision.get("team")
    reply = decision.get("reply_draft") or ""
    notes: list[str] = []
    grounding_errors = ungrounded_values(reply, sources) if reply else []
    if safety:
        notes.append(f"safety rule: {', '.join(safety)}")
        return final("ESCALATE", None, "", notes, grounding_errors)
    if escalation:
        notes.append(f"escalation words: {', '.join(escalation)}")
        return final("ESCALATE", None, "", notes, grounding_errors)
    if action == "ESCALATE":
        return final("ESCALATE", None, "", notes, grounding_errors)
    if action == "AUTO_RESOLVE":
        if intent not in allowlist:
            action, team = downgrade(intent, team, f"intent {intent} is not on the auto-resolve allowlist", notes)
        elif decision.get("confidence", 0) < threshold:
            action, team = downgrade(intent, team, "confidence below threshold", notes)
        elif grounding_errors:
            action, team = downgrade(intent, team, f"not grounded: {', '.join(grounding_errors)}", notes)
        elif not reply.strip():
            action, team = downgrade(intent, team, "empty reply", notes)
    if action == "ROUTE" and team not in VALID_TEAMS:
        team = DEFAULT_TEAM.get(intent, "contract_changes")
    if action not in ("AUTO_RESOLVE", "ROUTE"):
        action, team = downgrade(intent, team, f"unknown action {action}", notes)
    return final(action, team if action == "ROUTE" else None, reply, notes, grounding_errors)


def final(action: str, team: str | None, reply: str, notes: list[str], grounding_errors: list[str]) -> dict:
    """Pack the guardrail result."""
    return {"action": action, "team": team, "reply": reply, "guardrail_notes": notes,
            "grounding_errors": grounding_errors}
