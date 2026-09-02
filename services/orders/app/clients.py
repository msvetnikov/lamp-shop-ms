import os

import httpx

from .security import get_service_token

PRODUCTS_BASE_URL = os.getenv("PRODUCTS_BASE_URL", "http://localhost:8001")


class ProductsClientError(RuntimeError):
    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def lookup_products(ids: list[str]) -> list[dict]:
    try:
        response = httpx.post(
            f"{PRODUCTS_BASE_URL}/internal/products/lookup",
            json={"ids": ids},
            headers={"Authorization": f"Bearer {get_service_token()}"},
            timeout=5.0,
        )
        response.raise_for_status()
        return response.json()
    except httpx.HTTPStatusError as exc:
        raise ProductsClientError(exc.response.status_code, exc.response.text) from exc
    except httpx.RequestError as exc:
        raise ProductsClientError(502, "Products service unavailable") from exc


def reserve_stock(items: list[dict]) -> None:
    try:
        response = httpx.post(
            f"{PRODUCTS_BASE_URL}/internal/stock/reserve",
            json={"items": items},
            headers={"Authorization": f"Bearer {get_service_token()}"},
            timeout=5.0,
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise ProductsClientError(exc.response.status_code, exc.response.text) from exc
    except httpx.RequestError as exc:
        raise ProductsClientError(502, "Products service unavailable") from exc


def release_stock(items: list[dict]) -> None:
    try:
        response = httpx.post(
            f"{PRODUCTS_BASE_URL}/internal/stock/release",
            json={"items": items},
            headers={"Authorization": f"Bearer {get_service_token()}"},
            timeout=5.0,
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise ProductsClientError(exc.response.status_code, exc.response.text) from exc
    except httpx.RequestError as exc:
        raise ProductsClientError(502, "Products service unavailable") from exc
