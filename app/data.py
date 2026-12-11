"""Small read/write helpers for the Streamlit pages."""

import json
from datetime import datetime

import duckdb
import pandas as pd

from resolver.config import load_config, repo_path
from resolver.db import proposals_connection
from resolver.graph import proposal_record
from resolver.tools import save_proposal


def load_eval() -> dict:
    """Read reports/eval.json (empty dict if the eval has not run yet)."""
    path = repo_path(load_config()["paths"]["reports"]) / "eval.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"modes": {}}


def mart_table(name: str) -> pd.DataFrame:
    """Read one table from the dbt mart (read-only); empty if dbt has not run yet."""
    path = repo_path(load_config()["paths"]["mart_db"])
    if not path.exists():
        return pd.DataFrame()
    with duckdb.connect(str(path), read_only=True) as con:
        return con.execute(f"SELECT * FROM main.{name}").df()  # nosec B608 - fixed table names from the pages


def stored_status(ticket_id: str, mode: str) -> str | None:
    """Return the review status of a stored proposal, if there is one."""
    con = proposals_connection()
    try:
        row = con.execute("SELECT status FROM proposals WHERE ticket_id = ? AND mode = ?", [ticket_id, mode]).fetchone()
    finally:
        con.close()
    return row[0] if row else None


def record_review(state: dict, mode: str, status: str, edited_reply: str | None) -> None:
    """A person approves, edits or rejects a proposal. This is a human action, not an agent tool."""
    save_proposal(proposal_record(state, mode))
    con = proposals_connection()
    try:
        con.execute("UPDATE proposals SET status = ?, reviewed_at = ?, edited_reply = ? "
                    "WHERE ticket_id = ? AND mode = ?",
                    [status, datetime.now(), edited_reply, state["ticket"]["ticket_id"], mode])
    finally:
        con.close()
