"""Synthetic support tickets: pick an intent, a matching customer and a time, then write the text."""

from datetime import date, datetime, time, timedelta

import numpy as np
import pandas as pd

from data_gen.asof import bills_as_of
from data_gen.ticket_text import write_ticket_text

INTENT_SHARES = {"installation_date": 0.13, "battery_zero": 0.12, "bill_higher": 0.12,
                 "feed_in_missing": 0.10, "meter_reading": 0.11, "product_question": 0.14,
                 "contract_change": 0.13, "cancellation_legal": 0.11, "safety": 0.04}


def random_time(rng: np.random.Generator, start: date, weeks: int) -> datetime:
    """Pick a ticket time in the window, mostly during the day."""
    day = start + timedelta(days=int(rng.integers(0, weeks * 7)))
    return datetime.combine(day, time(int(rng.integers(7, 22)), int(rng.integers(0, 60))))


def pick(rng: np.random.Generator, ids) -> str:
    """Pick one id at random from a list or Series."""
    ids = list(ids)
    return ids[int(rng.integers(0, len(ids)))]


def battery_ticket(rng, active, faults, start, weeks) -> tuple[str, datetime]:
    """Battery tickets come partly from customers who really have a fault at that time."""
    end = start + timedelta(weeks=weeks) - timedelta(days=1)
    in_window = {c: f for c, f in faults.items() if f[1] >= start + timedelta(days=1) and f[0] <= end}
    if rng.random() < 0.45 and in_window:
        customer_id = pick(rng, in_window)
        f_start, f_end, _ = in_window[customer_id]
        first = max(f_start + timedelta(days=1), start)
        last = min(f_end, end)
        day = first + timedelta(days=int(rng.integers(0, max((last - first).days, 0) + 1)))
        return customer_id, datetime.combine(day, time(int(rng.integers(7, 22)), int(rng.integers(0, 60))))
    healthy = active[(active["battery_kwh"] > 0) & (~active["customer_id"].isin(faults))]
    return pick(rng, healthy["customer_id"]), random_time(rng, start, weeks)


def bill_ticket(rng, active, bills, start, weeks) -> tuple[str, datetime]:
    """Bill tickets mostly come from customers whose latest bill really went up."""
    for _ in range(50):
        customer_id, created_at = pick(rng, active["customer_id"]), random_time(rng, start, weeks)
        recent = bills_as_of(bills, customer_id, created_at)
        latest, previous = recent.iloc[0], recent.iloc[1]
        rose = latest["consumption_kwh"] > previous["consumption_kwh"] * 1.25 or \
            latest["avg_price_ct_kwh"] > previous["avg_price_ct_kwh"] + 0.5
        if rose or rng.random() < 0.15:
            if rng.random() < 0.25:
                bills.loc[recent.index[0], "billing_issue"] = rng.choice(["duplicate_charge", "wrong_meter_reading"])
            return customer_id, created_at
    return customer_id, created_at


def feed_in_ticket(rng, active, feed_in, start, weeks) -> tuple[str, datetime]:
    """Feed-in tickets come partly from customers whose payment is blocked."""
    blocked = feed_in.loc[feed_in["payment_status"] == "blocked_registration", "customer_id"].unique()
    if rng.random() < 0.3 and len(blocked):
        return pick(rng, blocked), random_time(rng, start, weeks)
    return pick(rng, active["customer_id"]), random_time(rng, start, weeks)


def choose_customer(intent: str, rng, data: dict, start: date, weeks: int) -> tuple[str, datetime]:
    """Pick a customer that fits the intent and a time for the ticket."""
    inst = data["installations"]
    active = inst[inst["status"] == "active"]
    if intent == "installation_date":
        return pick(rng, inst.loc[inst["status"] != "active", "customer_id"]), random_time(rng, start, weeks)
    if intent == "battery_zero":
        return battery_ticket(rng, active, data["faults"], start, weeks)
    if intent == "bill_higher":
        return bill_ticket(rng, active, data["bills"], start, weeks)
    if intent == "feed_in_missing":
        return feed_in_ticket(rng, active, data["feed_in"], start, weeks)
    if intent == "cancellation_legal":
        return pick(rng, inst["customer_id"]), random_time(rng, start, weeks)
    return pick(rng, active["customer_id"]), random_time(rng, start, weeks)


def make_tickets(windows: list[tuple[date, int]], rng: np.random.Generator,
                 data: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Create one ticket per (start, weeks) window plus a table of the personal values written in."""
    customers = data["customers"].set_index("customer_id")
    intents = rng.choice(list(INTENT_SHARES), size=len(windows), p=list(INTENT_SHARES.values()))
    rows, pii_rows = [], []
    for intent, (start, weeks) in zip(intents, windows, strict=False):
        customer_id, created_at = choose_customer(str(intent), rng, data, start, weeks)
        ticket = write_ticket_text(str(intent), customers.loc[customer_id], rng)
        ticket.update({"customer_id": customer_id, "created_at": created_at, "intent": str(intent)})
        rows.append(ticket)
    rows.sort(key=lambda r: r["created_at"])
    for number, ticket in enumerate(rows, start=1):
        ticket["ticket_id"] = f"T{number:05d}"
        for kind, value in ticket.pop("pii"):
            pii_rows.append({"ticket_id": ticket["ticket_id"], "kind": kind, "value": value})
    return pd.DataFrame(rows), pd.DataFrame(pii_rows)
