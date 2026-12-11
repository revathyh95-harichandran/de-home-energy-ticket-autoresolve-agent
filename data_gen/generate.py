"""Synthetic data generator: writes all tables to DuckDB, small CSV samples and a data profile.

Run: python -m data_gen.generate
"""

import json
from datetime import date, timedelta

import duckdb
import numpy as np
import pandas as pd

from data_gen.accounts import make_customers, make_installations
from data_gen.energy import add_amounts, make_bills, make_feed_in, make_telemetry
from data_gen.help_center import make_help_center
from data_gen.labels import label_ticket
from data_gen.tickets import make_tickets
from resolver.config import db_path, load_config, repo_path

TICKET_COLUMNS = ["ticket_id", "created_at", "customer_id", "channel", "subject", "body", "split"]


def build_accounts(cfg: dict, rng: np.random.Generator) -> dict:
    """Create customers, installations, telemetry, bills, feed-in and the help center."""
    start = date.fromisoformat(cfg["data"]["ticket_start"])
    customers = make_customers(cfg["data"]["n_customers"], rng, start)
    installations = make_installations(customers, rng)
    active = installations[installations["status"] == "active"]
    n_days = cfg["data"]["weeks"] * 7 + cfg["data"]["telemetry_days_before_start"]
    first_day = start - timedelta(days=cfg["data"]["telemetry_days_before_start"])
    telemetry, faults = make_telemetry(active, rng, first_day, n_days)
    snapshot = start + timedelta(weeks=cfg["data"]["weeks"]) - timedelta(days=1)
    months = cfg["data"]["bill_months"]
    return {"customers": customers, "installations": installations, "telemetry": telemetry,
            "faults": faults, "bills": make_bills(active, customers, months, rng),
            "feed_in": make_feed_in(active, months, snapshot, rng), "help_center": make_help_center()}


def build_tickets(cfg: dict, rng: np.random.Generator, data: dict) -> tuple:
    """Create tickets, then compute their labels from the final account data."""
    start = date.fromisoformat(cfg["data"]["ticket_start"])
    dev_weeks, test_weeks = cfg["data"]["dev_weeks"], cfg["data"]["weeks"] - cfg["data"]["dev_weeks"]
    split_day = start + timedelta(weeks=dev_weeks)
    # Tickets per window follow the weeks: 9 of 12 weeks -> 900 dev tickets, 3 of 12 -> 300 test.
    n_dev = cfg["data"]["n_tickets"] * dev_weeks // cfg["data"]["weeks"]
    windows = [(start, dev_weeks)] * n_dev + [(split_day, test_weeks)] * (cfg["data"]["n_tickets"] - n_dev)
    tickets, pii = make_tickets(windows, rng, data)
    data["bills"] = add_amounts(data["bills"])  # some bills got a billing issue while picking tickets
    tickets["split"] = np.where(tickets["created_at"].dt.date < split_day, "dev", "test")
    label_rows = []
    for ticket in tickets.to_dict("records"):
        row = label_ticket(ticket, data)
        row.update({"ticket_id": ticket["ticket_id"], "ticket_language": ticket["language"],
                    "topic": ticket["topic"], "angry": ticket["angry"]})
        row["key_facts"] = json.dumps(row["key_facts"])
        label_rows.append(row)
    return tickets, pd.DataFrame(label_rows), pii


def write_duckdb(tables: dict[str, pd.DataFrame]) -> None:
    """Replace every table in the DuckDB file with the new data."""
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(path)) as con:
        for name, frame in tables.items():
            con.register("frame", frame)
            con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM frame")  # nosec B608 - fixed table names
            con.unregister("frame")


def write_samples(tables: dict[str, pd.DataFrame], sample_dir: str) -> None:
    """Write the first 20 rows of each table as a small CSV for readers of the repo."""
    folder = repo_path(sample_dir)
    folder.mkdir(parents=True, exist_ok=True)
    for name, frame in tables.items():
        frame.head(20).to_csv(folder / f"{name}.csv", index=False, encoding="utf-8")


def profile(tickets: pd.DataFrame, labels: pd.DataFrame, tables: dict) -> dict:
    """Summarise the data: row counts, splits, action mix and the share that needs a lookup."""
    merged = tickets[TICKET_COLUMNS].merge(labels, on="ticket_id")
    return {
        "seed": load_config()["seed"],
        "rows": {name: int(len(frame)) for name, frame in tables.items()},
        "tickets_dev": int((merged["split"] == "dev").sum()),
        "tickets_test": int((merged["split"] == "test").sum()),
        "needs_lookup_share": round(float(merged["needs_lookup"].mean()), 3),
        "safety_share": round(float((merged["intent"] == "safety").mean()), 3),
        "german_share": round(float((merged["ticket_language"] == "de").mean()), 3),
        "action_mix": {k: int(v) for k, v in merged["true_action"].value_counts().items()},
        "intent_mix": {k: int(v) for k, v in merged["intent"].value_counts().items()},
        "action_by_intent": {f"{i}/{a}/{t}": int(n) for (i, a, t), n in merged.groupby(
            ["intent", "true_action", merged["true_team"].fillna("-")]).size().items()},
        "personal_values_in_tickets": int(len(tables["ticket_pii"])),
    }


def main() -> None:
    """Build everything with a fixed seed and save it."""
    cfg = load_config()
    rng = np.random.default_rng(cfg["seed"])
    data = build_accounts(cfg, rng)
    tickets, labels, pii = build_tickets(cfg, rng, data)
    tables = {"customers": data["customers"], "installations": data["installations"],
              "telemetry_daily": data["telemetry"], "bills": data["bills"], "feed_in": data["feed_in"],
              "help_center": data["help_center"], "tickets": tickets[TICKET_COLUMNS],
              "labels": labels, "ticket_pii": pii}
    write_duckdb(tables)
    write_samples(tables, cfg["paths"]["sample_dir"])
    summary = profile(tickets, labels, tables)
    out = repo_path(cfg["paths"]["reports"]) / "data_profile.json"
    out.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
