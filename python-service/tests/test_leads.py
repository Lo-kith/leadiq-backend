"""
Tests for the Lead resource endpoints and service logic.
"""

from fastapi.testclient import TestClient
from app.services.lead_service import find_duplicate_emails


def test_create_lead(client: TestClient):
    response = client.post(
        "/leads/",
        json={
            "name": "John Doe",
            "email": "john@example.com",
            "company": "Test Corp",
            "country": "US",
            "employees": 100,
            "source": "website",
            "status": "new",
        },
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["name"] == "John Doe"
    assert data["email"] == "john@example.com"
    assert data["company"] == "Test Corp"
    assert "lead_id" in data
    assert "created_date" in data


def test_create_lead_duplicate_email_case_insensitive(client: TestClient):
    """Email uniqueness is enforced case-insensitively via SQL LOWER()."""
    client.post(
        "/leads/",
        json={
            "name": "Alice",
            "email": "alice@example.com",
            "company": "Acme",
            "status": "new",
        },
    )
    response = client.post(
        "/leads/",
        json={
            "name": "Alice 2",
            "email": "ALICE@EXAMPLE.COM",  # same email, different case
            "company": "Acme",
            "status": "new",
        },
    )
    assert response.status_code == 400, response.text
    assert "already exists" in response.json()["detail"]


def test_list_leads(client: TestClient):
    client.post(
        "/leads/",
        json={
            "name": "List Lead",
            "email": "list@example.com",
            "company": "List Co",
            "status": "new",
        },
    )
    response = client.get("/leads/")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1


def test_get_lead_not_found(client: TestClient):
    response = client.get("/leads/99999")
    assert response.status_code == 404


def test_update_lead(client: TestClient):
    create_resp = client.post(
        "/leads/",
        json={
            "name": "Update Me",
            "email": "update@example.com",
            "company": "Old Co",
            "status": "new",
        },
    )
    lead_id = create_resp.json()["lead_id"]

    response = client.put(
        f"/leads/{lead_id}",
        json={"company": "New Co", "status": "contacted"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["company"] == "New Co"
    assert data["status"] == "contacted"
    assert data["name"] == "Update Me"  # unchanged


def test_delete_lead(client: TestClient):
    create_resp = client.post(
        "/leads/",
        json={
            "name": "Delete Me",
            "email": "delete@example.com",
            "company": "Temp Co",
            "status": "new",
        },
    )
    lead_id = create_resp.json()["lead_id"]

    response = client.delete(f"/leads/{lead_id}")
    assert response.status_code == 200

    get_resp = client.get(f"/leads/{lead_id}")
    assert get_resp.status_code == 404


def test_find_duplicate_emails_sql(client: TestClient, db_session):
    """Duplicate email detection executes a real SQL GROUP BY/LOWER query."""
    from app.models.lead import Lead

    db_session.add_all(
        [
            Lead(
                name="Dup One",
                email="dup@example.com",
                company="C1",
                status="new",
            ),
            Lead(
                name="Dup Two",
                email="DUP@EXAMPLE.COM",  # same email, different case
                company="C2",
                status="new",
            ),
            Lead(
                name="Unique",
                email="unique@example.com",
                company="C3",
                status="new",
            ),
        ]
    )
    db_session.commit()

    dupes = find_duplicate_emails(db_session)
    emails = {row[0] for row in dupes}
    assert "dup@example.com" in emails
    # The unique email should not appear.
    assert "unique@example.com" not in emails
