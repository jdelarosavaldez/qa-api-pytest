"""Smoke API scenarios; assertions remain in the test layer."""
import pytest


@pytest.mark.smoke
def test_health(health):
    response = health.get()
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.smoke
def test_empty_orders(orders):
    response = orders.list()
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.smoke
@pytest.mark.contract
def test_create_contract_and_total(orders, valid_order):
    response = orders.create(valid_order)
    assert response.status_code == 201
    assert response.headers["content-type"].startswith("application/json")
    payload = response.json()
    assert type(payload["id"]) is int
    assert payload["id"] > 0
    assert payload == {
        **valid_order, "id": payload["id"], "status": "pending", "total_cents": 2500
    }


@pytest.mark.smoke
def test_read_order(orders, order_id, valid_order):
    response = orders.get(order_id)
    assert response.status_code == 200
    assert response.json() == {
        **valid_order, "id": order_id, "status": "pending", "total_cents": 2500
    }


@pytest.mark.smoke
def test_list_orders(orders, valid_order, order_id):
    created = orders.create(valid_order)
    assert created.status_code == 201
    second = created.json()["id"]
    result = orders.list()
    assert result.status_code == 200
    assert second != order_id
    assert [o["id"] for o in result.json()] == [order_id, second]


@pytest.mark.smoke
def test_update_quantity_recalculates_total(orders, order_id):
    result = orders.update(order_id, {"quantity": 3})
    assert result.status_code == 200
    assert result.json()["total_cents"] == 3750
    persisted = orders.get(order_id)
    assert persisted.status_code == 200
    assert persisted.json() == result.json()


@pytest.mark.smoke
def test_delete_pending_order(orders, order_id):
    deleted = orders.delete(order_id)
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert orders.get(order_id).status_code == 404
    assert orders.list().json() == []
