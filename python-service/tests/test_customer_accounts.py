"""
Tests for the CustomerAccount resource endpoints.
"""

from fastapi.testclient import TestClient


def test_create_customer_account(client: TestClient):
    response = client.post(
        "/customer-accounts/",
        json={"company": "Acme Corp", "owner": "Sarah Johnson"},
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["company"] == "Acme Corp"
    assert data["owner"] == "Sarah Johnson"
    assert "account_id" in data


def test_create_duplicate_company(client: TestClient):
    client.post(
        "/customer-accounts/",
        json={"company": "Globex", "owner": "Owner One"},
    )
    response = client.post(
        "/customer-accounts/",
        json={"company": "Globex", "owner": "Owner Two"},
    )
    assert response.status_code == 400, response.text


def test_list_customer_accounts(client: TestClient):
    client.post(
        "/customer-accounts/",
        json={"company": "List Co", "owner": "Owner"},
    )
    response = client.get("/customer-accounts/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_customer_account_not_found(client: TestClient):
    response = client.get("/customer-accounts/99999")
    assert response.status_code == 404


def test_update_customer_account(client: TestClient):
    create_resp = client.post(
        "/customer-accounts/",
        json={"company": "Update Co", "owner": "Old Owner"},
    )
    account_id = create_resp.json()["account_id"]

    response = client.put(
        f"/customer-accounts/{account_id}",
        json={"owner": "New Owner"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["owner"] == "New Owner"
    assert data["company"] == "Update Co"


def test_delete_customer_account(client: TestClient):
    create_resp = client.post(
        "/customer-accounts/",
        json={"company": "Delete Co", "owner": "Owner"},
    )
    account_id = create_resp.json()["account_id"]

    response = client.delete(f"/customer-accounts/{account_id}")
    assert response.status_code == 200

    get_resp = client.get(f"/customer-accounts/{account_id}")
    assert get_resp.status_code == 404
