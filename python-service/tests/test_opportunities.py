"""
Tests for the Opportunity resource endpoints.
"""

from fastapi.testclient import TestClient


def _create_lead(client: TestClient) -> int:
    resp = client.post(
        "/leads/",
        json={
            "name": "Opp Lead",
            "email": "oplead@example.com",
            "company": "Opp Company",
            "status": "new",
        },
    )
    assert resp.status_code == 201
    return resp.json()["lead_id"]


def _create_account(client: TestClient) -> int:
    resp = client.post(
        "/customer-accounts/",
        json={"company": "Opp Account", "owner": "Owner"},
    )
    assert resp.status_code == 201
    return resp.json()["account_id"]


def test_create_opportunity(client: TestClient):
    lead_id = _create_lead(client)
    account_id = _create_account(client)

    response = client.post(
        "/opportunities/",
        json={
            "account": account_id,
            "lead_id": lead_id,
            "stage": "qualification",
            "amount": 50000,
            "owner": "Alice",
        },
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["account"] == account_id
    assert data["lead_id"] == lead_id
    assert data["stage"] == "qualification"
    assert data["amount"] == 50000
    assert "opp_id" in data


def test_create_opportunity_invalid_lead(client: TestClient):
    account_id = _create_account(client)
    response = client.post(
        "/opportunities/",
        json={
            "account": account_id,
            "lead_id": 99999,  # does not exist
            "stage": "prospecting",
            "amount": 1000,
            "owner": "Bob",
        },
    )
    assert response.status_code == 400, response.text


def test_create_opportunity_invalid_account(client: TestClient):
    lead_id = _create_lead(client)
    response = client.post(
        "/opportunities/",
        json={
            "account": 99999,  # does not exist
            "lead_id": lead_id,
            "stage": "prospecting",
            "amount": 1000,
            "owner": "Bob",
        },
    )
    assert response.status_code == 400, response.text


def test_list_opportunities(client: TestClient):
    lead_id = _create_lead(client)
    account_id = _create_account(client)
    client.post(
        "/opportunities/",
        json={
            "account": account_id,
            "lead_id": lead_id,
            "stage": "proposal",
            "amount": 75000,
            "owner": "Carol",
        },
    )
    response = client.get("/opportunities/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_delete_opportunity_cascades(client: TestClient):
    lead_id = _create_lead(client)
    account_id = _create_account(client)

    opp_resp = client.post(
        "/opportunities/",
        json={
            "account": account_id,
            "lead_id": lead_id,
            "stage": "negotiation",
            "amount": 100000,
            "owner": "David",
        },
    )
    opp_id = opp_resp.json()["opp_id"]

    # Delete the opportunity; it should succeed.
    del_resp = client.delete(f"/opportunities/{opp_id}")
    assert del_resp.status_code == 200

    get_resp = client.get(f"/opportunities/{opp_id}")
    assert get_resp.status_code == 404
