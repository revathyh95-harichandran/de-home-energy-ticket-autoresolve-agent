"""Masking must remove every personal value before a model sees the text."""

from resolver.db import read_only_connection
from resolver.masking import customer_ref, mask_text
from resolver.tickets import load_tickets
from resolver.tools import contact_values


def test_patterns_hide_values_without_account_data():
    """Emails, IBANs, phones, customer numbers and addresses are found by their shape alone."""
    text = ("Mail max.mustermann@example.org, IBAN DE12 3456 7890 1234 5678 90, call +49 151 23456789 "
            "or 030 1234567, Kundennummer KD-123456, Hauptstraße 5, 10115 Berlin")
    masked, count = mask_text(text)
    for value in ["max.mustermann@example.org", "DE12 3456", "23456789", "1234567", "KD-123456",
                  "Hauptstraße 5", "10115"]:
        assert value not in masked
    assert count >= 7


def test_meter_readings_and_dates_are_kept():
    """Numbers that are not personal (readings, dates, error codes) stay readable."""
    masked, _ = mask_text("Zählerstand 34567 kWh am 2026-11-02, Fehler E101")
    assert "34567" in masked and "2026-11-02" in masked and "E101" in masked


def test_customer_ref_is_opaque_and_stable():
    """The reference never contains the customer id and is the same every time."""
    assert customer_ref("C00001") == customer_ref("C00001")
    assert "C00001" not in customer_ref("C00001")


def test_zero_personal_values_left_in_all_tickets():
    """Across all tickets, none of the personal values written into them survives masking."""
    pii = read_only_connection().cursor().execute("SELECT ticket_id, value FROM ticket_pii").fetchall()
    tickets = {t["ticket_id"]: t for t in load_tickets()}
    left = 0
    for ticket_id, value in pii:
        ticket = tickets[ticket_id]
        masked, _ = mask_text(f"{ticket['subject']}\n{ticket['body']}", contact_values(ticket["customer_id"]))
        left += value in masked
    assert len(pii) > 1000
    assert left == 0
