from services.orders.app.security import get_service_token
from services.products.app import db as products_db
from services.products.app.seed import seed_catalog


def test_catalog_is_seeded_once(products, admin):
    rows = products.get("/products?limit=100").json()
    assert len(rows) == len({row["sku"] for row in rows}) == 23
    assert {row["socket"] for row in rows} == {"E27", "E14", "GU10", "GU5.3", "GX53"}
    path = "/products/" + rows[0]["id"]
    assert products.patch(path, json={"price": "120.50"}, headers=admin).status_code == 200
    with products_db.SessionLocal() as db:
        seed_catalog(db)
    assert products.get(path).json()["price"] == "120.50"


def test_access_and_soft_delete(products, admin):
    product = products.get("/products").json()[0]
    path = "/products/" + product["id"]
    service = {"Authorization": "Bearer " + get_service_token()}
    assert products.delete(path).status_code == 401
    assert products.delete(path, headers=service).status_code == 403
    lookup = {"ids": [product["id"]]}
    assert products.post("/internal/products/lookup", json=lookup, headers=admin).status_code == 403
    assert products.delete(path, headers=admin).status_code == 204
    assert products.get(path).status_code == 404
    assert products.get("/products?is_active=false").json() == []
    assert products.get(path, headers=admin).json()["is_active"] is False


def test_invalid_updates_leave_product_unchanged(products, admin):
    first, second = products.get("/products?limit=2").json()
    path = "/products/" + first["id"]
    for change in ({"stock": None}, {"name": " "}, {"price": "1.555"}, {"watts": -2}):
        assert products.patch(path, headers=admin, json=change).status_code == 422
    assert products.patch(path, headers=admin, json={"sku": second["sku"]}).status_code == 409
    assert products.get(path).json() == first
