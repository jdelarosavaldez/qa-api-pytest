"""Service availability resource."""
import httpx

from framework.clients.base_client import BaseClient


class HealthClient(BaseClient):
    def get(self) -> httpx.Response:
        return self._request("GET", "/health")
