"""Read-only lookup tools over the account data, plus the single write path: save_proposal.

The model only chooses WHICH tool to call. The code fills in the customer and the ticket time,
so the model never handles a real customer id.
"""

import json
from datetime import date, datetime

from pydantic import BaseModel, Field

from resolver.db import proposals_connection, read_only_connection
from resolver.help_search import search_articles
from resolver.masking import customer_ref

CUSTOMER_ID = r"^C\d{5}$"


class AccountArgs(BaseModel):
    customer_ref: str = Field(pattern=r"^CREF-[0-9a-f]{10}$")
    customer_id: str = Field(pattern=CUSTOMER_ID)


class CustomerArgs(BaseModel):
    customer_id: str = Field(pattern=CUSTOMER_ID)


class DeviceArgs(BaseModel):
    customer_id: str = Field(pattern=CUSTOMER_ID)
    as_of: datetime
    days: int = Field(default=7, ge=1, le=30)


class BillingArgs(BaseModel):
    customer_id: str = Field(pattern=CUSTOMER_ID)
    as_of: datetime
    months: int = Field(default=3, ge=2, le=6)


class FeedInArgs(BaseModel):
    customer_id: str = Field(pattern=CUSTOMER_ID)
    as_of: datetime


class SearchArgs(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    k: int = Field(default=3, ge=1, le=5)
    language: str = Field(default="en", pattern="^(de|en)$")


def rows(sql: str, params: list) -> list[dict]:
    """Run a read-only query and return a list of dicts."""
    cursor = read_only_connection().cursor()
    result = cursor.execute(sql, params)
    names = [col[0] for col in result.description]
    return [dict(zip(names, row, strict=False)) for row in result.fetchall()]


def get_account(customer_ref: str, customer_id: str) -> dict:
    """Return tariff, language, signup date and products; no names or contact data."""
    args = AccountArgs(customer_ref=customer_ref, customer_id=customer_id)
    found = rows("""SELECT c.tariff, c.language, c.signup_date, i.pv_kwp, i.battery_kwh, i.heat_pump, i.wallbox
                    FROM customers c JOIN installations i USING (customer_id) WHERE customer_id = ?""",
                 [args.customer_id])
    account = found[0] if found else {}
    account["customer_ref"] = args.customer_ref
    return json_safe(account)


def get_installation_status(customer_id: str) -> dict:
    """Return where the installation is in the pipeline, its date and what blocks it."""
    args = CustomerArgs(customer_id=customer_id)
    found = rows("""SELECT status, scheduled_date, blocked_reason FROM installations WHERE customer_id = ?""",
                 [args.customer_id])
    return json_safe(found[0] if found else {"status": "unknown"})


def get_device_health(customer_id: str, as_of: datetime, days: int = 7) -> dict:
    """Summarise the last complete days of telemetry: solar yield, battery range, errors, last contact."""
    args = DeviceArgs(customer_id=customer_id, as_of=as_of, days=days)
    found = rows("""SELECT count(*) AS days_covered, round(avg(pv_kwh), 1) AS avg_pv_kwh_per_day,
                           min(battery_soc_min) AS lowest_battery_pct, max(battery_soc_max) AS highest_battery_pct,
                           max(inverter_last_seen) AS inverter_last_seen,
                           list(DISTINCT error_code) FILTER (WHERE error_code IS NOT NULL) AS error_codes
                    FROM telemetry_daily
                    WHERE customer_id = ? AND date < CAST(? AS DATE)
                      AND date >= CAST(? AS DATE) - ?::INTEGER""",
                 [args.customer_id, args.as_of, args.as_of, args.days])
    health = found[0]
    if health["days_covered"] == 0:
        return {"days_covered": 0, "note": "no telemetry for this customer"}
    gap = args.as_of - health["inverter_last_seen"]
    health["hours_since_inverter_seen"] = round(gap.total_seconds() / 3600, 1)
    health["error_codes"] = health["error_codes"] or []
    return json_safe(health)


def get_billing_summary(customer_id: str, as_of: datetime, months: int = 3) -> dict:
    """Return the latest issued bills and how the newest one differs from the month before."""
    args = BillingArgs(customer_id=customer_id, as_of=as_of, months=months)
    bills = rows("""SELECT month, consumption_kwh, avg_price_ct_kwh, amount_eur, billing_issue FROM bills
                    WHERE customer_id = ?
                      AND CAST(strptime(month, '%Y-%m') + INTERVAL 1 MONTH AS DATE) <= CAST(? AS DATE)
                    ORDER BY month DESC LIMIT ?""", [args.customer_id, args.as_of, args.months])
    summary = {"bills": bills}
    if len(bills) >= 2:
        latest, previous = bills[0], bills[1]
        change = (latest["consumption_kwh"] - previous["consumption_kwh"]) / previous["consumption_kwh"]
        summary["consumption_change_pct"] = round(change * 100, 1)
        summary["price_change_ct"] = round(latest["avg_price_ct_kwh"] - previous["avg_price_ct_kwh"], 1)
    return json_safe(summary)


def get_feed_in_status(customer_id: str, as_of: datetime) -> dict:
    """Return the last three finished months of feed-in and whether each was paid at the ticket time."""
    args = FeedInArgs(customer_id=customer_id, as_of=as_of)
    months = rows("""SELECT month, kwh_exported, payment_status, expected_on, paid_on FROM feed_in
                     WHERE customer_id = ?
                       AND CAST(strptime(month, '%Y-%m') + INTERVAL 1 MONTH AS DATE) <= CAST(? AS DATE)
                     ORDER BY month DESC LIMIT 3""", [args.customer_id, args.as_of])
    for month in months:
        month["state_at_ticket_time"] = payment_state(month, args.as_of.date())
        if month["state_at_ticket_time"] != "paid":
            month["paid_on"] = None  # a later payment date was not known when the ticket came in
    return json_safe({"months": months})


def payment_state(month: dict, today: date) -> str:
    """Decide if a month was paid, blocked, pending or overdue on a given day."""
    if month["payment_status"] == "blocked_registration":
        return "blocked_registration"
    if month["paid_on"] is not None and month["paid_on"] <= today:
        return "paid"
    return "pending" if today <= month["expected_on"] else "overdue"


def search_help_center(query: str, k: int = 3, language: str = "en") -> dict:
    """Find the k help-center articles closest to the query (TF-IDF), in the ticket language."""
    args = SearchArgs(query=query, k=k, language=language)
    return {"articles": search_articles(args.query, args.k, args.language)}


def contact_values(customer_id: str) -> dict[str, str]:
    """Internal only (never a model tool): the values the masking step must hide."""
    found = rows("SELECT name, email, phone, address, customer_number FROM customers WHERE customer_id = ?",
                 [CustomerArgs(customer_id=customer_id).customer_id])
    return found[0] if found else {}


def save_proposal(record: dict) -> None:
    """The only write path: store one proposal with status PENDING (replaces an older one)."""
    con = proposals_connection()
    try:
        con.execute("DELETE FROM proposals WHERE ticket_id = ? AND mode = ?", [record["ticket_id"], record["mode"]])
        columns = list(record) + ["status", "created_at"]
        values = list(record.values()) + ["PENDING", datetime.now()]
        marks = ", ".join("?" for _ in columns)
        con.execute(f"INSERT INTO proposals ({', '.join(columns)}) VALUES ({marks})", values)  # nosec B608
    finally:
        con.close()


def json_safe(value):
    """Turn dates and other values into plain JSON types so they can go into a prompt."""
    return json.loads(json.dumps(value, default=str))


# Allowlist of tools the model may ask for. The code fills customer_id and as_of itself.
TOOLS = {
    "get_account": "tariff, language, signup date and products of the customer",
    "get_installation_status": "pipeline status, scheduled installation date and blocking reason",
    "get_device_health": ("last 7 days: average solar kWh per day, lowest/highest battery %, error codes, "
                          "hours since the inverter was last seen"),
    "get_billing_summary": ("last 3 bills with consumption, average price, amount, billing issue, "
                            "and the change vs the month before"),
    "get_feed_in_status": ("last 3 months of feed-in: kWh exported, expected and actual payment date, "
                           "state at ticket time"),
    "search_help_center": "help-center articles that match a query (argument: query)",
}


def run_tool(name: str, ticket: dict, query: str = "", language: str = "en") -> dict:
    """Run one allowlisted tool for a ticket; the customer and the time come from the ticket itself."""
    customer_id, as_of = ticket["customer_id"], ticket["created_at"]
    if name == "get_account":
        return get_account(customer_ref(customer_id), customer_id)
    if name == "get_installation_status":
        return get_installation_status(customer_id)
    if name == "get_device_health":
        return get_device_health(customer_id, as_of)
    if name == "get_billing_summary":
        return get_billing_summary(customer_id, as_of)
    if name == "get_feed_in_status":
        return get_feed_in_status(customer_id, as_of)
    if name == "search_help_center":
        return search_help_center(query or ticket["subject"], 3, language)
    raise ValueError(f"tool not on the allowlist: {name}")
