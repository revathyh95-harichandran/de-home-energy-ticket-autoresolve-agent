"""Rules mode: keyword intent, a fixed lookup plan per intent and fixed decision rules.

It needs no model, so it is the baseline and the fallback when the model fails.
"""

import re

from resolver.replies import render
from resolver.safety import ESCALATION_TERMS, SAFETY_TERMS

KEYWORDS = {
    "installation_date": ["install", "installer", "montage", "montiert", "monteur", "termin", "bestellung",
                          "order", "solarprojekt", "solar project"],
    "battery_zero": ["battery", "batterie", "speicher", "akku", "storage", "0 %", "0%", "zero", "null prozent"],
    "bill_higher": ["bill", "invoice", "rechnung", "abrechnung", "charged", "abgebucht", "kosten", "costs"],
    "feed_in_missing": ["feed-in", "feed in", "einspeis", "export", "vergütung"],
    "meter_reading": ["meter reading", "zählerstand", "reading", "ablesung", "zähler", "meter"],
    "product_question": ["how does", "wie funktioniert", "wallbox", "wärmepumpe", "heat pump", "login", "log in",
                         "passwort", "password", "reinigen", "clean", "lebensdauer", "lifetime", "garantie",
                         "warranty", "stromausfall", "power cut", "schnee", "snow", "dynamic tariff",
                         "dynamische tarif", "normal?"],
    "contract_change": ["umzug", "moving", "ziehen", "wechseln", "switch", "tarifwechsel", "nachrüsten",
                        "add a battery", "angebot", "offer"],
    "cancellation_legal": ESCALATION_TERMS,
    "safety": SAFETY_TERMS + ["e330", "f401"],
}

# Search queries hold English and German words, so one query finds the article in either language.
LOOKUP_PLAN = {
    "installation_date": [("get_installation_status", ""),
                          ("search_help_center", "steps of your installation / Schritte Ihrer Installation")],
    "battery_zero": [("get_device_health", ""),
                     ("search_help_center", "battery empty in the morning / Speicher morgens leer")],
    "bill_higher": [("get_billing_summary", ""),
                    ("search_help_center", "how your bill is calculated / Rechnung berechnet")],
    "feed_in_missing": [("get_feed_in_status", ""),
                        ("search_help_center", "feed-in payment made / Einspeisevergütung gezahlt")],
    "product_question": [("search_help_center", "<ticket>")],
}

DEFAULT_TEAM = {"installation_date": "installation_scheduling", "battery_zero": "field_service",
                "bill_higher": "billing", "feed_in_missing": "metering_grid", "meter_reading": "metering_grid",
                "product_question": "contract_changes", "contract_change": "contract_changes",
                "unknown": "contract_changes"}


def keyword_hits(text: str, keywords: list[str]) -> list[int]:
    """Return the positions where any keyword starts a word in the text."""
    lowered = text.lower()
    return [m.start() for kw in keywords for m in re.finditer(rf"(?<!\w){re.escape(kw)}", lowered)]


def understand(text: str) -> dict:
    """Pick the intent with the most keyword hits (ties: the one mentioned first) and a confidence."""
    scores = []
    for intent, keywords in KEYWORDS.items():
        hits = keyword_hits(text, keywords)
        if hits:
            scores.append((len(hits), -min(hits), intent))
    if not scores:
        return {"intent": "unknown", "confidence": 0.3, "language": guess_language(text)}
    scores.sort(reverse=True)
    top = scores[0]
    tie = len(scores) > 1 and scores[1][0] == top[0]
    confidence = 0.5 if tie else (0.9 if top[0] >= 2 else 0.75)
    return {"intent": top[2], "confidence": confidence, "language": guess_language(text)}


def guess_language(text: str) -> str:
    """Guess German or English from a few very common words."""
    german = keyword_hits(text, [" ich ", " ist ", " und ", " mein", " der ", " die ", " nicht", "hallo", "bitte"])
    english = keyword_hits(text, [" i ", " is ", " and ", " my ", " the ", " not ", "hello", "please"])
    return "de" if len(german) >= len(english) else "en"


def plan_lookups(intent: str) -> list[tuple[str, str]]:
    """Return the fixed list of (tool, query) for an intent."""
    return LOOKUP_PLAN.get(intent, [])


def top_article(results: dict) -> dict:
    """Return the best help-center article from the lookups, or an empty dict."""
    articles = results.get("search_help_center", {}).get("articles", [])
    return articles[0] if articles else {}


def decide(intent: str, results: dict, language: str) -> dict:
    """Apply fixed business rules to the lookup results and return action, team and reply."""
    article = top_article(results)
    art = article.get("article_id", "")
    if intent in ("safety", "cancellation_legal"):
        return outcome("ESCALATE", None, "")
    if intent == "installation_date":
        inst = results.get("get_installation_status", {})
        if inst.get("status") == "installation_scheduled" and not inst.get("blocked_reason"):
            return outcome("AUTO_RESOLVE", None, render(intent, language, date=inst["scheduled_date"], article=art))
        grid = inst.get("blocked_reason") == "waiting_for_grid_operator" or \
            inst.get("status") in ("installed", "grid_registration")
        return outcome("ROUTE", "metering_grid" if grid else "installation_scheduling", "")
    if intent == "battery_zero":
        return decide_battery(results.get("get_device_health", {}), language, art)
    if intent == "bill_higher":
        return decide_bill(results.get("get_billing_summary", {}), language, art)
    if intent == "feed_in_missing":
        return decide_feed_in(results.get("get_feed_in_status", {}), language, art)
    if intent == "product_question" and article.get("score", 0) >= 0.1:
        return outcome("AUTO_RESOLVE", None, render(intent, language, title=article["title"],
                                                    body=article["body"], article=art))
    return outcome("ROUTE", DEFAULT_TEAM.get(intent, "contract_changes"), "")


def decide_battery(health: dict, language: str, article: str) -> dict:
    """A device fault or a silent inverter goes to field service; a normal empty battery is explained."""
    if not health.get("days_covered") or health.get("error_codes") or health.get("hours_since_inverter_seen", 99) > 24:
        return outcome("ROUTE", "field_service", "")
    reply = render("battery_zero", language, pv=health["avg_pv_kwh_per_day"], soc=health["lowest_battery_pct"],
                   article=article)
    return outcome("AUTO_RESOLVE", None, reply)


def decide_bill(summary: dict, language: str, article: str) -> dict:
    """A billing issue goes to billing; more use or a higher price is explained with the numbers."""
    bills = summary.get("bills", [])
    if len(bills) < 2 or bills[0].get("billing_issue"):
        return outcome("ROUTE", "billing", "")
    if summary["consumption_change_pct"] > 25 or summary["price_change_ct"] > 0.5:
        reply = render("bill_higher", language, kwh_new=bills[0]["consumption_kwh"],
                       kwh_old=bills[1]["consumption_kwh"], price=bills[0]["avg_price_ct_kwh"], article=article)
        return outcome("AUTO_RESOLVE", None, reply)
    return outcome("ROUTE", "billing", "")


def decide_feed_in(status: dict, language: str, article: str) -> dict:
    """Paid or not-yet-due payments are explained; blocked or overdue ones go to metering."""
    months = status.get("months", [])
    if not months:
        return outcome("ROUTE", "metering_grid", "")
    latest = months[0]
    if latest["state_at_ticket_time"] == "paid":
        reply = render("feed_in_paid", language, month=latest["month"], date=latest["paid_on"], article=article)
        return outcome("AUTO_RESOLVE", None, reply)
    if latest["state_at_ticket_time"] == "pending":
        reply = render("feed_in_pending", language, month=latest["month"], date=latest["expected_on"], article=article)
        return outcome("AUTO_RESOLVE", None, reply)
    return outcome("ROUTE", "metering_grid", "")


def outcome(action: str, team: str | None, reply: str) -> dict:
    """Pack a decision into the same shape the model returns."""
    return {"action": action, "team": team, "reply_draft": reply}
