"""The API answers health checks and turns a ticket into a proposal (rules mode, no key)."""

from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_ticket_becomes_a_proposal(temp_proposals):
    """A safety ticket is escalated with no reply."""
    response = client.post("/tickets", json={"ticket_id": "API-1", "customer_id": "C00001",
                                             "subject": "Smoke", "body": "Smoke from the inverter!"})
    body = response.json()
    assert response.status_code == 200
    assert body["action"] == "ESCALATE" and body["reply_draft"] == "" and body["status"] == "PENDING"


def test_bad_input_is_rejected():
    """An invalid customer id never reaches the database."""
    response = client.post("/tickets", json={"ticket_id": "API-2", "customer_id": "x' OR 1=1",
                                             "subject": "s", "body": "b"})
    assert response.status_code == 422
