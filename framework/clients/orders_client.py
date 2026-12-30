"""Orders resource operations; payloads stay raw for negative contract tests."""
from typing import Any

import httpx

from framework.clients.base_client import BaseClient


class OrdersClient(BaseClient):
    def create(self, payload: dict[str, Any]) -> httpx.Response:
        return self._request("POST", "/orders", json=payload)

    def list(self) -> httpx.Response:
        return self._request("GET", "/orders")

    def get(self, order_id: int) -> httpx.Response:
        return self._request("GET", f"/orders/{order_id}")

    def update(self, order_id: int, payload: dict[str, Any]) -> httpx.Response:
        return self._request("PATCH", f"/orders/{order_id}", json=payload)

    def update_status(self, order_id: int, payload: dict[str, Any]) -> httpx.Response:
        return self._request("PATCH", f"/orders/{order_id}/status", json=payload)

    def delete(self, order_id: int) -> httpx.Response:
        return self._request("DELETE", f"/orders/{order_id}")
