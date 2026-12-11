"""Load tickets (without labels) from the read-only account database."""

from resolver.db import read_only_connection


def load_tickets(split: str | None = None) -> list[dict]:
    """Return tickets as dicts, oldest first; `split` is 'dev', 'test' or None for all."""
    sql = "SELECT ticket_id, created_at, customer_id, channel, subject, body, split FROM tickets"
    params: list = []
    if split:
        sql += " WHERE split = ?"
        params.append(split)
    cursor = read_only_connection().cursor()
    result = cursor.execute(sql + " ORDER BY created_at, ticket_id", params)
    names = [col[0] for col in result.description]
    return [dict(zip(names, row, strict=False)) for row in result.fetchall()]


def load_ticket(ticket_id: str) -> dict:
    """Return one ticket by id."""
    cursor = read_only_connection().cursor()
    result = cursor.execute("SELECT ticket_id, created_at, customer_id, channel, subject, body, split "
                            "FROM tickets WHERE ticket_id = ?", [ticket_id])
    names = [col[0] for col in result.description]
    row = result.fetchone()
    if row is None:
        raise KeyError(ticket_id)
    return dict(zip(names, row, strict=False))
