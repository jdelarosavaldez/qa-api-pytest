"""Contract API scenarios; assertions remain in the test layer."""
import pytest

from framework.clients.orders_client import OrdersClient


@pytest.mark.contract
@pytest.mark.parametrize("field,value", [
    ("quantity", 1), ("quantity", 100),
    ("unit_price_cents", 1), ("unit_price_cents", 1_000_000),
    ("product", "x"), ("product", "x" * 100),
])
def test_valid_boundaries(orders, valid_order, field, value):
    payload = {**valid_order, field: value}
    result = orders.create(payload)
    assert result.status_code == 201
    assert result.json()[field] == value
    assert result.json()["total_cents"] == payload["quantity"] * payload["unit_price_cents"]


@pytest.mark.contract
@pytest.mark.parametrize("field,value", [
    ("quantity", 0), ("quantity", 101), ("quantity", "2"),
    ("quantity", 2.5), ("quantity", True), ("quantity", None),
    ("unit_price_cents", 0), ("unit_price_cents", 1_000_001),
    ("unit_price_cents", "1250"), ("unit_price_cents", 1.5),
    ("product", ""), ("product", " " * 5), ("product", "x" * 101),
    ("product", 123), ("product", None),
])
def test_invalid_input(orders, valid_order, field, value):
    result = orders.create({**valid_order, field: value})
    assert result.status_code == 422
    assert any(error["loc"] == ["body", field] for error in result.json()["detail"])
    assert orders.list().json() == []


@pytest.mark.contract
@pytest.mark.parametrize("field", ["product", "quantity", "unit_price_cents"])
def test_missing_required_field(orders, valid_order, field):
    valid_order.pop(field)
    assert orders.create(valid_order).status_code == 422
    assert orders.list().json() == []


@pytest.mark.contract
@pytest.mark.parametrize("field,value", [
    ("id", 999), ("total_cents", 1), ("status", "shipped"),
])
def test_extra_fields_rejected(orders, valid_order, field, value):
    assert orders.create({**valid_order, field: value}).status_code == 422
    assert orders.list().json() == []


@pytest.mark.contract
def test_product_trimmed(orders, valid_order):
    response = orders.create({**valid_order, "product": "  Bottle  "})
    assert response.status_code == 201
    assert response.json()["product"] == "Bottle"


@pytest.mark.contract
@pytest.mark.parametrize("body", [
    {}, {"quantity": 0}, {"quantity": 101}, {"quantity": "3"},
    {"quantity": 2, "unit_price_cents": 1},
])
def test_invalid_quantity_updates_preserve_order(orders, order_id, body):
    before = orders.get(order_id).json()
    assert orders.update(order_id, body).status_code == 422
    assert orders.get(order_id).json() == before


@pytest.mark.contract
@pytest.mark.parametrize("operation,args", [
    (OrdersClient.get, (999,)),
    (OrdersClient.update, (999, {"quantity": 3})),
    (OrdersClient.delete, (999,)),
    (OrdersClient.update_status, (999, {"status": "confirmed"})),
], ids=["retrieve", "update", "delete", "status-update"])
def test_missing_order(orders, operation, args):
    result = operation(orders, *args)
    assert result.status_code == 404
    assert result.json() == {"detail": "Order not found"}


@pytest.mark.contract
def test_invalid_status(orders, order_id):
    response = orders.update_status(order_id, {"status": "bogus"})
    assert response.status_code == 422
    assert orders.get(order_id).json()["status"] == "pending"
