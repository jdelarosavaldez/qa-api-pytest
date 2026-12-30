"""Shared transport for resource clients; never hides HTTP errors from tests."""
from typing import Any

import httpx


class BaseClient:
    def __init__(self, transport: httpx.Client) -> None:
        self._transport = transport

    def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        return self._transport.request(method, path, **kwargs)
