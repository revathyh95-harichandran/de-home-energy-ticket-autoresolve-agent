"""Lookups can only read; the single write path is save_proposal into its own database."""

from datetime import datetime

import duckdb
import pytest
from pydantic import ValidationError

from resolver import tools
from resolver.db import proposals_connection, read_only_connection

WRITES = ["INSERT INTO customers (customer_id) VALUES ('X')", "UPDATE bills SET amount_eur = 0",
          "DELETE FROM tickets", "DROP TABLE labels", "CREATE TABLE hack (x INT)",
          "ALTER TABLE customers ADD COLUMN x INT"]


@pytest.mark.parametrize("sql", WRITES)
def test_every_write_is_refused(sql):
    """The account database is opened read-only, so every kind of write fails."""
    with pytest.raises(duckdb.Error):
        read_only_connection().cursor().execute(sql)


def test_tool_allowlist_has_no_write_tool():
    """The model can only ask for read-only lookups."""
    assert "save_proposal" not in tools.TOOLS
    with pytest.raises(ValueError):
        tools.run_tool("save_proposal", {"customer_id": "C00001", "created_at": datetime(2026, 11, 2),
                                         "subject": "x"})


def test_arguments_are_validated():
    """Bad arguments are rejected before any query runs."""
    with pytest.raises(ValidationError):
        tools.get_installation_status("1; DROP TABLE customers")
    with pytest.raises(ValidationError):
        tools.get_device_health("C00001", datetime(2026, 11, 2), days=400)


def test_lookups_return_plain_json():
    """Each tool returns a JSON-ready dict with the fields the deciders read."""
    as_of = datetime(2026, 11, 10, 12, 0)
    assert "status" in tools.get_installation_status("C00001")
    assert "bills" in tools.get_billing_summary("C00001", as_of)
    assert "months" in tools.get_feed_in_status("C00001", as_of)
    assert "articles" in tools.search_help_center("battery empty", 3, "en")
    account = tools.get_account("CREF-0123456789", "C00001")
    assert "name" not in account and "email" not in account


def test_save_proposal_is_pending_and_replaces(temp_proposals):
    """A saved proposal starts as PENDING, and saving again replaces it (no duplicates)."""
    record = {"ticket_id": "T00001", "mode": "rules", "action": "ROUTE", "team": "billing", "reply": "",
              "summary": "s", "facts_used": "[]"}
    tools.save_proposal(record)
    tools.save_proposal(record)
    con = proposals_connection()
    rows = con.execute("SELECT status FROM proposals").fetchall()
    con.close()
    assert rows == [("PENDING",)]
