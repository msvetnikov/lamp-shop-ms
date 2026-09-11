import os

import httpx

from .security import get_service_token

PRODUCTS_BASE_URL = os.getenv("PRODUCTS_BASE_URL", "http://localhost:8001")


class ProductsClientError(RuntimeError):
    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def _post(path: str, payload: dict):
    try:
        response = httpx.post(
            f"{PRODUCTS_BASE_URL}/internal/{path}",
            json=payload,
            headers={"Authorization": f"Bearer {get_service_token()}"},
            timeout=5.0,
        )
        if response.status_code in (404, 409):
            raise ProductsClientError(response.status_code, response.json()["detail"])
        response.raise_for_status()
        return response.json()
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        raise ProductsClientError(502, "Products service unavailable") from exc


def lookup_products(ids: list[str]) -> list[dict]:
    return _post("products/lookup", {"ids": ids})


def reserve_stock(items: list[dict]) -> None:
    _post("stock/reserve", {"items": items})


def release_stock(items: list[dict]) -> None:
    _post("stock/release", {"items": items})
