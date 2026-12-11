"""Count personal values left after masking, over all tickets; writes reports/masking.json.

Run: python scripts/masking_report.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from resolver.db import read_only_connection  # noqa: E402
from resolver.masking import mask_text  # noqa: E402
from resolver.tickets import load_tickets  # noqa: E402
from resolver.tools import contact_values  # noqa: E402


def main() -> None:
    """Mask every ticket and check each personal value that was written into it."""
    pii = read_only_connection().cursor().execute("SELECT ticket_id, kind, value FROM ticket_pii").fetchall()
    tickets = {t["ticket_id"]: t for t in load_tickets()}
    masked = {}
    for ticket_id, ticket in tickets.items():
        masked[ticket_id], _ = mask_text(
            f"{ticket['subject']}\n{ticket['body']}", contact_values(ticket["customer_id"])
        )
    left = [(ticket_id, kind) for ticket_id, kind, value in pii if value in masked[ticket_id]]
    by_kind: dict[str, int] = {}
    for _, kind, _ in pii:
        by_kind[kind] = by_kind.get(kind, 0) + 1
    report = {"tickets": len(tickets), "personal_values": len(pii), "left_after_masking": len(left), "by_kind": by_kind}
    (ROOT / "reports" / "masking.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(f"{len(left)} of {len(pii)} personal values left after masking")


if __name__ == "__main__":
    main()
