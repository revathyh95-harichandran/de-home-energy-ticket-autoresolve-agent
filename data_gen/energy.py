"""Synthetic device telemetry, monthly bills and feed-in payments for active customers."""

from datetime import date, datetime, time, timedelta

import numpy as np
import pandas as pd

# Typical daily solar yield in kWh per kWp by month (Berlin area, rough values).
YIELD_PER_KWP = {8: 3.6, 9: 2.8, 10: 1.7, 11: 0.8}
# Device error codes the monitoring portal reports. Safety codes only appear in ticket text.
DEVICE_ERRORS = ["E101", "E205", "E312"]
BASE_FEE_EUR = 12.9


def make_fault_plan(active: pd.DataFrame, rng: np.random.Generator, days: list[date]) -> dict:
    """Pick about one in ten battery customers for a fault episode (offline or error code)."""
    plan = {}
    for customer_id in active.loc[active["battery_kwh"] > 0, "customer_id"]:
        if rng.random() < 0.10:
            start = int(rng.integers(0, len(days) - 3))
            length = int(rng.integers(3, 12))
            kind = "offline" if rng.random() < 0.5 else str(rng.choice(DEVICE_ERRORS))
            plan[customer_id] = (days[start], days[min(start + length, len(days) - 1)], kind)
    return plan


def telemetry_for_customer(row: pd.Series, days: list[date], fault: tuple | None,
                           rng: np.random.Generator) -> list[dict]:
    """Build one row per day for one customer: solar yield, battery range, last contact, error."""
    rows = []
    last_seen = None
    for day in days:
        weather = rng.uniform(0.25, 1.3)
        pv = row["pv_kwp"] * YIELD_PER_KWP[day.month] * weather
        last_seen = datetime.combine(day, time(23, 50)) - timedelta(minutes=int(rng.integers(0, 40)))
        error = None
        in_fault = fault is not None and fault[0] <= day <= fault[1]
        if in_fault and fault[2] == "offline":
            last_seen = datetime.combine(fault[0], time(9, 15))
            pv = 0.0
        elif in_fault:
            error = fault[2]
            pv = pv * 0.3
        soc_min, soc_max = battery_range(row["battery_kwh"], pv, day, rng)
        rows.append({"customer_id": row["customer_id"], "date": day, "pv_kwh": round(pv, 1),
                     "battery_soc_min": soc_min, "battery_soc_max": soc_max,
                     "inverter_last_seen": last_seen, "error_code": error})
    return rows


def battery_range(battery_kwh: float, pv: float, day: date, rng: np.random.Generator) -> tuple:
    """Estimate the lowest and highest battery charge of the day from the solar yield."""
    if battery_kwh == 0:
        return None, None
    soc_max = int(min(100, 10 + pv / battery_kwh * 70))
    # In autumn the battery is often empty by morning because the house uses it all night.
    soc_min = 0 if (day.month >= 10 or rng.random() < 0.4) else int(rng.integers(1, 15))
    return soc_min, max(soc_max, soc_min)


def make_telemetry(active: pd.DataFrame, rng: np.random.Generator, first_day: date,
                   n_days: int) -> tuple[pd.DataFrame, dict]:
    """Create daily telemetry for every active customer and return it with the fault plan."""
    days = [first_day + timedelta(days=i) for i in range(n_days)]
    faults = make_fault_plan(active, rng, days)
    rows = []
    for _, row in active.iterrows():
        rows.extend(telemetry_for_customer(row, days, faults.get(row["customer_id"]), rng))
    return pd.DataFrame(rows), faults


def month_start(month: str) -> date:
    """Turn '2026-10' into the date 2026-10-01."""
    return date(int(month[:4]), int(month[5:7]), 1)


def next_month_day(month: str, day: int) -> date:
    """Return the given day of the month after `month`."""
    start = month_start(month)
    nxt = date(start.year + (start.month == 12), start.month % 12 + 1, 1)
    return nxt.replace(day=day)


def make_bills(active: pd.DataFrame, customers: pd.DataFrame, months: list[str],
               rng: np.random.Generator) -> pd.DataFrame:
    """Create one bill per active customer per month, with seasonal heating and price changes."""
    tariffs = customers.set_index("customer_id")["tariff"]
    rows = []
    for _, row in active.iterrows():
        base = rng.uniform(220, 450)
        fixed_price = rng.uniform(33.9, 37.9)
        price_rise = rng.random() < 0.25
        for month in months:
            m = int(month[5:7])
            kwh = base * rng.uniform(0.9, 1.1)
            if row["heat_pump"]:
                kwh += {9: 60, 10: 260}.get(m, 0)
            if row["wallbox"]:
                kwh += rng.uniform(80, 200)
            if tariffs[row["customer_id"]] == "dynamic":
                price = rng.uniform(24, 34)
            else:
                price = fixed_price + (2.5 if price_rise and m >= 10 else 0)
            rows.append({"customer_id": row["customer_id"], "month": month,
                         "consumption_kwh": int(kwh), "avg_price_ct_kwh": round(price, 1),
                         "billing_issue": None})
    bills = pd.DataFrame(rows)
    issue_mask = rng.random(len(bills)) < 0.02
    bills.loc[issue_mask, "billing_issue"] = rng.choice(["duplicate_charge", "wrong_meter_reading"],
                                                        size=int(issue_mask.sum()))
    return add_amounts(bills)


def add_amounts(bills: pd.DataFrame) -> pd.DataFrame:
    """Compute the bill amount; a duplicate charge doubles it on purpose."""
    amount = bills["consumption_kwh"] * bills["avg_price_ct_kwh"] / 100 + BASE_FEE_EUR
    doubled = bills["billing_issue"] == "duplicate_charge"
    bills["amount_eur"] = (amount * np.where(doubled, 2, 1)).round(2)
    return bills


def make_feed_in(active: pd.DataFrame, months: list[str], snapshot: date,
                 rng: np.random.Generator) -> pd.DataFrame:
    """Create monthly feed-in payments; a few customers are blocked by a missing grid registration."""
    rows = []
    for _, row in active.iterrows():
        blocked = rng.random() < 0.04
        for month in months:
            m = int(month[5:7])
            kwh = row["pv_kwp"] * YIELD_PER_KWP.get(m, 3.9) * 30 * rng.uniform(0.35, 0.6)
            expected = next_month_day(month, 20)
            paid_on = expected + timedelta(days=int(rng.integers(0, 4)))
            if rng.random() < 0.05:
                paid_on = expected + timedelta(days=int(rng.integers(10, 26)))
            status = "paid"
            if blocked:
                status, paid_on = "blocked_registration", None
            elif paid_on > snapshot:
                status, paid_on = "pending", None
            rows.append({"customer_id": row["customer_id"], "month": month, "kwh_exported": int(kwh),
                         "payment_status": status, "expected_on": expected, "paid_on": paid_on})
    return pd.DataFrame(rows)
