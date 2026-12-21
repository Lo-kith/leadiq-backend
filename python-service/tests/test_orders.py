"""
Tests for the Order resource endpoints.
"""

from fastapi.testclient import TestClient


def _create_quote(client: TestClient) -> int:
    # Lead
    lead_resp = client.post(
        "/leads/",
        json={
            "name": "Order Lead",
            "email": "orderlead@example.com",
            "company": "Order Company",
            "status": "new",
        },
    )
    assert lead_resp.status_code == 201
    lead_id = lead_resp.json()["lead_id"]

    # Account
    account_resp = client.post(
        "/customer-accounts/",
        json={"company": "Order Account", "owner": "Owner"},
    )
    assert account_resp.status_code == 201
    account_id = account_resp.json()["account_id"]

    # Opportunity
    opp_resp = client.post(
        "/opportunities/",
        json={
            "account": account_id,
            "lead_id": lead_id,
            "stage": "negotiation",
            "amount": 200000,
            "owner": "Alice",
        },
    )
    assert opp_resp.status_code == 201
    opp_id = opp_resp.json()["opp_id"]

    # Quote
    quote_resp = client.post(
        "/quotes/",
        json={
            "opp_id": opp_id,
            "list_price": 150000,
            "discount_pct": 0,
            "net_price": 150000,
            "status": "accepted",
        },
    )
    assert quote_resp.status_code == 201
    return quote_resp.json()["quote_id"]


def test_create_order(client: TestClient):
    quote_id = _create_quote(client)

    response = client.post(
        "/orders/",
        json={
            "quote_id": quote_id,
            "status": "pending",
        },
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["quote_id"] == quote_id
    assert data["status"] == "pending"
    assert "order_id" in data
    assert "order_date" in data


def test_create_order_invalid_quote(client: TestClient):
    response = client.post(
        "/orders/",
        json={
            "quote_id": 99999,  # does not exist
            "status": "pending",
        },
    )
    assert response.status_code == 400, response.text


def test_list_orders(client: TestClient):
    quote_id = _create_quote(client)
    client.post(
        "/orders/",
        json={"quote_id": quote_id, "status": "completed"},
    )
    response = client.get("/orders/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_delete_order(client: TestClient):
    quote_id = _create_quote(client)
    order_resp = client.post(
        "/orders/",
        json={"quote_id": quote_id, "status": "pending"},
    )
    assert order_resp.status_code == 201
    order_id = order_resp.json()["order_id"]

    del_resp = client.delete(f"/orders/{order_id}")
    assert del_resp.status_code == 200

    get_resp = client.get(f"/orders/{order_id}")
    assert get_resp.status_code == 404
