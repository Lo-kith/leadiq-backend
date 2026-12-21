"""
Tests for the Quote resource endpoints.
"""

from fastapi.testclient import TestClient


def _create_opportunity(client: TestClient) -> int:
    # Lead
    lead_resp = client.post(
        "/leads/",
        json={
            "name": "Quote Lead",
            "email": "quotelead@example.com",
            "company": "Quote Company",
            "status": "new",
        },
    )
    assert lead_resp.status_code == 201
    lead_id = lead_resp.json()["lead_id"]

    # Account
    account_resp = client.post(
        "/customer-accounts/",
        json={"company": "Quote Account", "owner": "Owner"},
    )
    assert account_resp.status_code == 201
    account_id = account_resp.json()["account_id"]

    # Opportunity
    opp_resp = client.post(
        "/opportunities/",
        json={
            "account": account_id,
            "lead_id": lead_id,
            "stage": "proposal",
            "amount": 100000,
            "owner": "Alice",
        },
    )
    assert opp_resp.status_code == 201
    return opp_resp.json()["opp_id"]


def test_create_quote(client: TestClient):
    opp_id = _create_opportunity(client)

    response = client.post(
        "/quotes/",
        json={
            "opp_id": opp_id,
            "list_price": 100000,
            "discount_pct": 10,
            "net_price": 90000,
            "status": "sent",
        },
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["opp_id"] == opp_id
    assert data["list_price"] == 100000
    assert data["discount_pct"] == 10
    assert data["net_price"] == 90000
    assert data["status"] == "sent"
    assert "quote_id" in data


def test_create_quote_invalid_opportunity(client: TestClient):
    response = client.post(
        "/quotes/",
        json={
            "opp_id": 99999,  # does not exist
            "list_price": 1000,
            "discount_pct": 0,
            "net_price": 1000,
            "status": "draft",
        },
    )
    assert response.status_code == 400, response.text


def test_list_quotes(client: TestClient):
    opp_id = _create_opportunity(client)
    client.post(
        "/quotes/",
        json={
            "opp_id": opp_id,
            "list_price": 50000,
            "discount_pct": 0,
            "net_price": 50000,
            "status": "draft",
        },
    )
    response = client.get("/quotes/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_delete_quote(client: TestClient):
    opp_id = _create_opportunity(client)
    quote_resp = client.post(
        "/quotes/",
        json={
            "opp_id": opp_id,
            "list_price": 1000,
            "discount_pct": 0,
            "net_price": 1000,
            "status": "draft",
        },
    )
    assert quote_resp.status_code == 201
    quote_id = quote_resp.json()["quote_id"]

    del_resp = client.delete(f"/quotes/{quote_id}")
    assert del_resp.status_code == 200

    get_resp = client.get(f"/quotes/{quote_id}")
    assert get_resp.status_code == 404
