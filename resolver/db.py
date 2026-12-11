"""Database connections: the account data is read-only; proposals live in their own small file."""

from functools import lru_cache

import duckdb

from resolver.config import db_path, load_config, repo_path


@lru_cache(maxsize=1)
def read_only_connection() -> duckdb.DuckDBPyConnection:
    """Open the account database read-only, so a lookup can never change customer data."""
    return duckdb.connect(str(db_path()), read_only=True)


def proposals_path() -> str:
    """Path of the separate database that holds proposals (the only place the agent writes)."""
    return str(repo_path(load_config()["paths"]["proposals_db"]))


def proposals_connection() -> duckdb.DuckDBPyConnection:
    """Open the proposals database for writing and make sure the table exists."""
    con = duckdb.connect(proposals_path())
    con.execute("""
        CREATE TABLE IF NOT EXISTS proposals (
            ticket_id VARCHAR, mode VARCHAR, intent VARCHAR, action VARCHAR, team VARCHAR,
            reply VARCHAR, summary VARCHAR, facts_used VARCHAR, confidence DOUBLE,
            raw_action VARCHAR, guardrail_notes VARCHAR, tool_calls VARCHAR, fallback BOOLEAN,
            model_calls INTEGER, tokens_in INTEGER, tokens_out INTEGER, latency_s DOUBLE,
            status VARCHAR, created_at TIMESTAMP, reviewed_at TIMESTAMP, edited_reply VARCHAR,
            PRIMARY KEY (ticket_id, mode))
    """)
    return con
