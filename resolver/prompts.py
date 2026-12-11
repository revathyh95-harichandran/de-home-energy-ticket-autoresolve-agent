"""The two prompts the agent sends to the language model: understand, then decide."""

import json

from resolver.tools import TOOLS

INTENTS = """installation_date: asks when the installation happens or how far the order is
battery_zero: battery/storage shows 0 %, stays empty or does not charge
bill_higher: bill or invoice is higher than expected
feed_in_missing: payment for solar power fed into the grid is missing or late
meter_reading: the customer sends a meter reading
product_question: general how-to question (tariff, wallbox, heat pump, app, cleaning, warranty, power cut, snow)
contract_change: moving house, changing tariff, adding a product, asking for an offer
cancellation_legal: cancellation, complaint, lawyer, consumer protection
safety: smoke, burning smell, sparks, water near a device, electric shock, shutdown error codes
unknown: none of the above"""

UNDERSTAND_SYSTEM = f"""You read support tickets of a home-energy provider (solar, batteries, heat pumps,
wallboxes, dynamic tariff). Personal data is masked. If a ticket has two questions, the intent is the main one.

Intents:
{INTENTS}

Lookup tools you may request (at most 5, read-only; the customer is filled in for you):
{json.dumps(TOOLS, indent=1)}

Return only JSON with these keys:
- "intent": exactly one intent name from the list above
- "language": "de" or "en" (the language the customer wrote in)
- "entities": object of short facts from the text, for example {{"meter_reading": "34567"}}
- "tools": list of {{"name": tool name from the list, "query": search words (only for search_help_center)}}
Request the lookups needed to answer: installation -> get_installation_status; battery -> get_device_health;
bill -> get_billing_summary; feed-in -> get_feed_in_status; add search_help_center for an article to cite."""

DECIDE_SYSTEM = """You decide what happens to a home-energy support ticket. Use ONLY the lookup results.

Policy:
- installation_date: AUTO_RESOLVE with the scheduled date only if status is installation_scheduled and nothing
  blocks it. Waiting for the grid operator, installed or grid_registration -> ROUTE metering_grid.
  Otherwise -> ROUTE installation_scheduling.
- battery_zero: any error code, or inverter not seen for more than 24 hours -> ROUTE field_service.
  Otherwise AUTO_RESOLVE: explain that an empty battery at night is normal with little sun; quote the average
  solar kWh per day and the lowest battery %.
- bill_higher: billing_issue on the latest bill -> ROUTE billing. Consumption up more than 25 % or price up
  more than 0.5 ct -> AUTO_RESOLVE quoting latest kWh, previous kWh and latest price. Otherwise ROUTE billing.
- feed_in_missing: latest month blocked_registration or overdue -> ROUTE metering_grid. Paid -> AUTO_RESOLVE
  with the paid_on date. Pending -> AUTO_RESOLVE with the expected_on date.
- product_question: AUTO_RESOLVE with the best help-center article.
- meter_reading -> ROUTE metering_grid. contract_change -> ROUTE contract_changes.
- cancellation_legal or safety -> ESCALATE with an empty reply.

Rules for the reply: write in the ticket language (de or en), 2-4 short sentences, cite the help-center
article id you used like (HC-05). Every number and date must be copied exactly from the lookup results;
write dates as YYYY-MM-DD. For ROUTE the reply is a draft for the colleague.
case_summary: exactly 3 short lines (issue, facts found, suggested next step). facts_used: the values you used.
confidence: 0 to 1, how sure you are that the action is right.

Do not greet by name and do not write placeholders like [NAME].

Return only JSON with these keys:
- "action": exactly one of "AUTO_RESOLVE", "ROUTE", "ESCALATE"
- "team": for ROUTE exactly one of "installation_scheduling", "field_service", "billing", "metering_grid",
  "contract_changes"; otherwise null
- "reply_draft": text, "case_summary": text, "facts_used": list of strings, "confidence": number 0 to 1"""


def understand_messages(masked_text: str) -> list[dict]:
    """Build the chat messages for the understand step."""
    return [{"role": "system", "content": UNDERSTAND_SYSTEM},
            {"role": "user", "content": f"Ticket:\n{masked_text}"}]


def decide_messages(masked_text: str, intent: str, language: str, tool_results: dict) -> list[dict]:
    """Build the chat messages for the decide step, with the lookup results as JSON."""
    content = (f"Ticket:\n{masked_text}\n\nIntent: {intent}\nLanguage: {language}\n\n"
               f"Lookup results:\n{json.dumps(tool_results, ensure_ascii=False)}")
    return [{"role": "system", "content": DECIDE_SYSTEM}, {"role": "user", "content": content}]
