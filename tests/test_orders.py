import httpx
import pytest

from services.orders.app.security import get_service_token


@pytest.fixture
def checkout(products):
    product = products.get("/products").json()[0]
    return {
        "customer_name": " Ирина ",
        "customer_phone": "+7 (900) 000-00-00",
        "delivery_address": "Казань, ул. Садовая, 7",
        "payment": "cash",
        "items": [{"product_id": product["id"], "quantity": 1}],
    }


def test_guest_checkout_and_admin_cancellation(orders, products, admin, checkout):
    product_path = "/products/" + checkout["items"][0]["product_id"]
    initial = products.get(product_path).json()["stock"]
    checkout["items"] *= 2
    response = orders.post("/orders", json={**checkout, "expected_total": "298.00"})
    assert response.status_code == 201
    order = response.json()
    assert order["customer_name"] == "Ирина"
    assert order["payment"] == "cash"
    assert order["total_amount"] == "298.00"
    assert len(order["items"]) == 1 and order["items"][0]["quantity"] == 2
    assert products.get(product_path).json()["stock"] == initial - 2
    path = "/orders/" + order["id"]
    assert orders.get("/orders").status_code == orders.get(path).status_code == 401
    assert orders.delete(path).status_code == 401
    service = {"Authorization": "Bearer " + get_service_token()}
    assert orders.get("/orders", headers=service).status_code == 403
    assert orders.patch(path, json={"status": "processing"}, headers=admin).status_code == 200
    assert orders.patch(path + "/status", json={"status": "cancelled"}, headers=admin).status_code == 200
    assert orders.delete(path, headers=admin).status_code == 204
    assert products.get(product_path).json()["stock"] == initial
    assert orders.patch(path, json={"status": "new"}, headers=admin).status_code == 409


def test_rejected_orders_do_not_change_stock(orders, products, admin, checkout):
    first, second = products.get("/products?limit=2").json()
    response = orders.post("/orders", json={**checkout, "expected_total": 1})
    assert response.status_code == 409 and response.json()["detail"] == "Price changed"
    checkout["items"].append({"product_id": second["id"], "quantity": second["stock"] + 1})
    response = orders.post("/orders", json=checkout)
    assert response.status_code == 409 and response.json()["detail"] == "Insufficient stock"
    assert products.get("/products?limit=2").json() == [first, second]
    assert orders.get("/orders", headers=admin).json() == []


@pytest.mark.parametrize("change", [
    {"customer_phone": "123"}, {"customer_name": " "}, {"payment": "online"},
    {"customer_email": "bad-address"}, {"items": []},
])
def test_bad_input(orders, checkout, change):
    assert orders.post("/orders", json={**checkout, **change}).status_code == 422


def test_catalog_unavailable(orders, checkout, monkeypatch):
    def offline(*args, **kwargs):
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(httpx, "post", offline)
    assert orders.post("/orders", json=checkout).status_code == 502
