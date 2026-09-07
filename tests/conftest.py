import os
from contextlib import ExitStack

import pytest
from fastapi.testclient import TestClient
from passlib.hash import pbkdf2_sha256
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Сервисы читают настройки при импорте. Тесты не должны обращаться к рабочим БД.
os.environ.update(
    DATABASE_URL="sqlite://",
    JWT_SECRET="only-for-tests",
    ADMIN_USERNAME="admin",
    ADMIN_PASSWORD_HASH=pbkdf2_sha256.hash("test-password"),
)

from services.auth.app.main import app as auth_app
from services.orders.app import db as orders_db
from services.orders.app.main import app as orders_app
from services.products.app import db as products_db
from services.products.app.main import app as products_app
from services.products.app.seed import seed_catalog


@pytest.fixture
def stores(monkeypatch):
    with ExitStack() as stack:
        for module in (products_db, orders_db):
            engine = create_engine(
                "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
            )
            stack.callback(engine.dispose)
            module.Base.metadata.create_all(engine)
            monkeypatch.setattr(
                module, "SessionLocal", sessionmaker(bind=engine)
            )
        with products_db.SessionLocal() as db:
            seed_catalog(db)
        yield


@pytest.fixture
def products(stores):
    with TestClient(products_app) as client:
        yield client


@pytest.fixture
def orders(products, monkeypatch):
    from services.orders.app import clients

    def send(url, **kwargs):
        kwargs.pop("timeout", None)
        return products.post(url.removeprefix(clients.PRODUCTS_BASE_URL), **kwargs)

    monkeypatch.setattr(clients.httpx, "post", send)
    with TestClient(orders_app) as client:
        yield client


@pytest.fixture
def admin():
    with TestClient(auth_app) as auth:
        response = auth.post("/auth/login", json={"username": "admin", "password": "test-password"})
        assert response.status_code == 200
        return {"Authorization": "Bearer " + response.json()["access_token"]}
