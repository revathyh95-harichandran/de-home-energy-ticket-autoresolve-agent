"""Queue replay (simulated): the twelve weeks of tickets handled by hand vs with the pipeline.

Run after the eval: python -m eval.queue_replay   (writes reports/business_case.json)
All assumptions are in config.yaml. "After" uses the per-intent outcome rates the main mode reached on the
held-out test set: correct auto-replies need no person, wrong ones come back and are handled by hand,
correctly routed tickets save the lookup minutes.
"""

import heapq
import json
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

from eval.labels import load_labels
from resolver.config import load_config, repo_path
from resolver.tickets import load_tickets


def work_clock(moment: datetime, start: datetime, shift_start: int, shift_hours: int) -> float:
    """Minutes of shift time between the window start and `moment` (Mon-Fri, shift hours only)."""
    minutes, day = 0.0, start.date()
    while day < moment.date():
        minutes += shift_hours * 60 if day.weekday() < 5 else 0
        day += timedelta(days=1)
    if moment.weekday() < 5:
        into_shift = (moment.hour - shift_start) * 60 + moment.minute
        minutes += min(max(into_shift, 0), shift_hours * 60)
    return minutes


def outcome_rates(mode: str) -> pd.DataFrame:
    """Per true intent: share auto-resolved correctly, auto-resolved wrongly, routed correctly."""
    rows = pd.read_parquet(repo_path("reports") / "raw" / f"{mode}_test.parquet")
    rows["auto_ok"] = (rows["action"] == "AUTO_RESOLVE") & rows["fully_ok"]
    rows["auto_wrong"] = (rows["action"] == "AUTO_RESOLVE") & ~rows["fully_ok"]
    rows["route_ok"] = (rows["action"] == "ROUTE") & rows["decision_ok"]
    return rows.groupby("true_intent")[["auto_ok", "auto_wrong", "route_ok"]].mean()


def human_minutes(intents: pd.Series, outcomes: list[str], factor: float) -> list[float]:
    """Minutes a person spends per ticket; zero for a correct auto-reply."""
    a = load_config()["assumptions"]
    minutes = []
    for intent, outcome in zip(intents, outcomes, strict=True):
        base = a["handling_minutes"][intent] * factor
        if outcome == "auto_ok":
            minutes.append(0.0)
        elif outcome == "route_ok":
            minutes.append(max(base - a["lookup_minutes_saved_on_route"] * factor, 1.0))
        else:
            minutes.append(base)
    return minutes


def run_queue(arrivals: list[float], minutes: list[float]) -> tuple[list[float], list[float]]:
    """First come, first served with N agents. Returns start time and wait (shift minutes) per ticket."""
    a = load_config()["assumptions"]
    # An agent spends only part of the shift on tickets, so a ticket occupies more shift time than its minutes.
    stretch = a["shift_hours_per_day"] / a["ticket_hours_per_agent_per_day"]
    free_at = [0.0] * a["agents_on_shift"]
    heapq.heapify(free_at)
    starts, waits = [], []
    for arrival, work in zip(arrivals, minutes, strict=True):
        if work == 0:
            starts.append(arrival)
            waits.append(0.0)
            continue
        start = max(arrival, heapq.heappop(free_at))
        heapq.heappush(free_at, start + work * stretch)
        starts.append(start)
        waits.append(start - arrival)
    return starts, waits


def backlog(arrivals: list[float], starts: list[float], shift_minutes: int) -> list[int]:
    """Tickets that arrived but were not started at the end of each workday."""
    days = int(max(arrivals) // shift_minutes) + 1
    ends = [(d + 1) * shift_minutes for d in range(days)]
    return [sum(1 for a, s in zip(arrivals, starts, strict=True) if a <= end < s) for end in ends]


def simulate(tickets: pd.DataFrame, outcomes: list[str], factor: float) -> dict:
    """Run the queue once and summarise waits (in shift hours), backlog and staff hours."""
    shift_minutes = load_config()["assumptions"]["shift_hours_per_day"] * 60
    minutes = human_minutes(tickets["true_intent"], outcomes, factor)
    starts, waits = run_queue(list(tickets["clock"]), minutes)
    queue = backlog(list(tickets["clock"]), starts, shift_minutes)
    return {
        "median_first_response_h": round(float(np.median(waits)) / 60, 2),
        "p90_first_response_h": round(float(np.percentile(waits, 90)) / 60, 2),
        "mean_backlog_end_of_day": round(float(np.mean(queue)), 1),
        "max_backlog_end_of_day": int(max(queue)),
        "staff_hours": round(sum(minutes) / 60, 1),
    }


def main() -> None:
    """Replay before and after for each sensitivity factor and save the result."""
    cfg = load_config()
    a, weeks = cfg["assumptions"], cfg["data"]["weeks"]
    report = json.loads((repo_path("reports") / "eval.json").read_text(encoding="utf-8"))
    mode = next(m for m in ("agent", "agent_local", "rules") if m in report["modes"])
    tickets = pd.DataFrame(load_tickets()).merge(load_labels(), on="ticket_id").sort_values("created_at")
    start = datetime.combine(tickets["created_at"].min().date(), datetime.min.time())
    tickets["clock"] = [
        work_clock(t, start, a["shift_start_hour"], a["shift_hours_per_day"]) for t in tickets["created_at"]
    ]
    rates, rng = outcome_rates(mode), np.random.default_rng(cfg["seed"])
    after_outcomes = []
    for intent in tickets["true_intent"]:
        p = rates.loc[intent] if intent in rates.index else pd.Series({"auto_ok": 0, "auto_wrong": 0, "route_ok": 0})
        draw = rng.random()
        after_outcomes.append(
            "auto_ok"
            if draw < p["auto_ok"]
            else "auto_wrong"
            if draw < p["auto_ok"] + p["auto_wrong"]
            else "route_ok"
            if draw < p["auto_ok"] + p["auto_wrong"] + p["route_ok"]
            else "manual"
        )
    months = weeks / (52 / 12)
    rows = []
    for factor in a["sensitivity_factors"]:
        before = simulate(tickets, ["manual"] * len(tickets), factor)
        after = simulate(tickets, after_outcomes, factor)
        saved = (before["staff_hours"] - after["staff_hours"]) / months
        rows.append(
            {
                "factor": factor,
                "before": before,
                "after": after,
                "hours_saved_per_month": round(saved, 1),
                "eur_saved_per_month": round(saved * a["eur_per_agent_hour"], 0),
            }
        )
    main_row = next(r for r in rows if r["factor"] == 1.0)
    result = {
        "label": "simulated, assumptions in config.yaml",
        "mode": mode,
        "tickets": int(len(tickets)),
        "weeks": weeks,
        **main_row,
        "sensitivity": rows,
        "after_outcome_counts": {k: after_outcomes.count(k) for k in ("auto_ok", "auto_wrong", "route_ok", "manual")},
    }
    (repo_path("reports") / "business_case.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
