"""Run the actual application over HTTP with a fresh SQLite file per test."""
from contextlib import contextmanager
import socket
import threading
import time

import httpx
import pytest
import uvicorn

from app.main import create_app
from framework.clients.health_client import HealthClient
from framework.clients.orders_client import OrdersClient


@contextmanager
def running_api(database):
    """Use an OS-selected port and block until Uvicorn finishes startup."""
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        config = uvicorn.Config(
            create_app(database),
            host="127.0.0.1",
            port=port,
            log_level="warning",
            access_log=False,
            ws="none",
            lifespan="on",
        )
        server = uvicorn.Server(config)
        thread = threading.Thread(
            target=server.run, kwargs={"sockets": [listener]}, daemon=True
        )
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while not server.started:
                if not thread.is_alive() or time.monotonic() >= deadline:
                    raise RuntimeError("Orders API failed to start")
                time.sleep(0.01)
            with httpx.Client(
                base_url=f"http://127.0.0.1:{port}",
                timeout=5,
                trust_env=False,
            ) as client:
                yield client
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            if thread.is_alive():
                raise RuntimeError("Orders API failed to shut down")


@pytest.fixture
def database(tmp_path):
    return tmp_path / "orders.sqlite3"


@pytest.fixture
def api_factory(database):
    return lambda: running_api(database)


@pytest.fixture
def client(api_factory):
    with api_factory() as api:
        yield api


@pytest.fixture
def orders(client):
    return OrdersClient(client)


@pytest.fixture
def health(client):
    return HealthClient(client)


@pytest.fixture
def valid_order():
    return {"product": "Training bottle", "quantity": 2, "unit_price_cents": 1250}


@pytest.fixture
def order_id(orders, valid_order):
    response = orders.create(valid_order)
    assert response.status_code == 201, response.text
    return response.json()["id"]
