"""Helpers that answer 'what did the account look like when the ticket was written?'."""

from datetime import date, datetime, timedelta

import pandas as pd


def bill_issue_date(month: str) -> date:
    """A bill for a month is issued on the first day of the next month."""
    year, mon = int(month[:4]), int(month[5:7])
    return date(year + (mon == 12), mon % 12 + 1, 1)


def bills_as_of(bills: pd.DataFrame, customer_id: str, as_of: datetime) -> pd.DataFrame:
    """Return the customer's bills already issued at `as_of`, newest first."""
    mine = bills[bills["customer_id"] == customer_id]
    issued = mine[[bill_issue_date(m) <= as_of.date() for m in mine["month"]]]
    return issued.sort_values("month", ascending=False)


def feed_in_as_of(feed_in: pd.DataFrame, customer_id: str, as_of: datetime) -> pd.DataFrame:
    """Return the customer's finished feed-in months at `as_of`, newest first."""
    mine = feed_in[feed_in["customer_id"] == customer_id]
    finished = mine[[bill_issue_date(m) <= as_of.date() for m in mine["month"]]]
    return finished.sort_values("month", ascending=False)


def telemetry_window(telemetry: pd.DataFrame, customer_id: str, as_of: datetime,
                     days: int = 7) -> pd.DataFrame:
    """Return the last `days` complete days of telemetry before the ticket was written."""
    end = as_of.date()
    start = end - timedelta(days=days)
    mine = telemetry[telemetry["customer_id"] == customer_id]
    return mine[(mine["date"] >= start) & (mine["date"] < end)]


def payment_state(row: pd.Series, as_of: datetime) -> str:
    """Say if a feed-in month was paid, blocked, pending or overdue at `as_of`."""
    if row["payment_status"] == "blocked_registration":
        return "blocked_registration"
    paid_on = row["paid_on"]
    if paid_on is not None and not pd.isna(paid_on) and paid_on <= as_of.date():
        return "paid"
    if as_of.date() <= row["expected_on"]:
        return "pending"
    return "overdue"
