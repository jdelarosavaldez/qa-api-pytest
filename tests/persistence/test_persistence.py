"""Persistence API scenarios; assertions remain in the test layer."""
import pytest

from framework.clients.orders_client import OrdersClient


@pytest.mark.persistence
def test_persists_after_server_restart(api_factory, valid_order):
    with api_factory() as transport:
        first = OrdersClient(transport)
        created = first.create(valid_order)
        assert created.status_code == 201
        order = created.json()
        updated = first.update_status(order["id"], {"status": "confirmed"})
        assert updated.status_code == 200
    with api_factory() as transport:
        restarted = OrdersClient(transport)
        persisted = restarted.get(order["id"])
        assert persisted.status_code == 200
        assert persisted.json() == updated.json()
