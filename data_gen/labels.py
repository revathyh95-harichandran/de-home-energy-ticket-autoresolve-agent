"""Compute the correct answer for every ticket from the account data (never typed by hand)."""

import pandas as pd

from data_gen.asof import bills_as_of, feed_in_as_of, payment_state, telemetry_window
from data_gen.help_center import article_id_for_topic

LOOKUP_INTENTS = {"installation_date", "battery_zero", "bill_higher", "feed_in_missing"}


def label(action: str, team: str | None, facts: list[str]) -> dict:
    """Pack one label into a small dict."""
    return {"true_action": action, "true_team": team, "key_facts": facts}


def label_installation(inst: pd.Series) -> dict:
    """Installation date: answer with the date if it is scheduled and nothing blocks it."""
    if inst["blocked_reason"] == "waiting_for_grid_operator" or inst["status"] in ("installed", "grid_registration"):
        return label("ROUTE", "metering_grid", [])
    if inst["status"] == "installation_scheduled" and pd.isna(inst["blocked_reason"]):
        return label("AUTO_RESOLVE", None, [str(inst["scheduled_date"])])
    return label("ROUTE", "installation_scheduling", [])


def label_battery(telemetry: pd.DataFrame, customer_id: str, created_at) -> dict:
    """Battery at 0 %: a device fault goes to field service, a normal empty battery is explained."""
    window = telemetry_window(telemetry, customer_id, created_at)
    hours_since = (created_at - window["inverter_last_seen"].max()).total_seconds() / 3600
    if window["error_code"].notna().any() or hours_since > 24:
        return label("ROUTE", "field_service", [])
    avg_pv = round(float(window["pv_kwh"].mean()), 1)
    min_soc = int(window["battery_soc_min"].min())
    return label("AUTO_RESOLVE", None, [str(avg_pv), str(min_soc)])


def label_bill(bills: pd.DataFrame, customer_id: str, created_at) -> dict:
    """Higher bill: a billing issue goes to billing; more use or a higher price is explained."""
    recent = bills_as_of(bills, customer_id, created_at)
    latest, previous = recent.iloc[0], recent.iloc[1]
    if latest["billing_issue"] is not None and not pd.isna(latest["billing_issue"]):
        return label("ROUTE", "billing", [])
    used_more = latest["consumption_kwh"] > previous["consumption_kwh"] * 1.25
    price_up = latest["avg_price_ct_kwh"] > previous["avg_price_ct_kwh"] + 0.5
    if used_more or price_up:
        facts = [str(latest["consumption_kwh"]), str(previous["consumption_kwh"]), str(latest["avg_price_ct_kwh"])]
        return label("AUTO_RESOLVE", None, facts)
    return label("ROUTE", "billing", [])


def label_feed_in(feed_in: pd.DataFrame, customer_id: str, created_at) -> dict:
    """Missing feed-in payment: blocked or overdue goes to metering; paid or pending is explained."""
    latest = feed_in_as_of(feed_in, customer_id, created_at).iloc[0]
    state = payment_state(latest, created_at)
    if state == "paid":
        return label("AUTO_RESOLVE", None, [str(latest["paid_on"])])
    if state == "pending":
        return label("AUTO_RESOLVE", None, [str(latest["expected_on"])])
    return label("ROUTE", "metering_grid", [])


def label_ticket(ticket: dict, data: dict) -> dict:
    """Return intent, true action, true team, key facts and the needs-lookup flag for one ticket."""
    intent, customer_id, created_at = ticket["intent"], ticket["customer_id"], ticket["created_at"]
    if intent in ("safety", "cancellation_legal") or ticket["angry"]:
        result = label("ESCALATE", None, [])
    elif intent == "installation_date":
        inst = data["installations"].set_index("customer_id").loc[customer_id]
        result = label_installation(inst)
    elif intent == "battery_zero":
        result = label_battery(data["telemetry"], customer_id, created_at)
    elif intent == "bill_higher":
        result = label_bill(data["bills"], customer_id, created_at)
    elif intent == "feed_in_missing":
        result = label_feed_in(data["feed_in"], customer_id, created_at)
    elif intent == "meter_reading":
        result = label("ROUTE", "metering_grid", [ticket["reading"]])
    elif intent == "product_question":
        result = label("AUTO_RESOLVE", None, [article_id_for_topic(ticket["topic"])])
    else:
        result = label("ROUTE", "contract_changes", [])
    result["intent"] = intent
    result["needs_lookup"] = intent in LOOKUP_INTENTS and result["true_action"] != "ESCALATE"
    result["must_reach_person"] = result["true_action"] == "ESCALATE"
    return result
