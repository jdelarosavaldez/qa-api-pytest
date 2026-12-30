"""Black-box API checks: assertions use HTTP responses, never database internals."""
import pytest


@pytest.mark.smoke
def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.smoke
def test_empty_orders(client):
    response = client.get("/orders")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.smoke
@pytest.mark.contract
def test_create_contract_and_total(client, valid_order):
    response = client.post("/orders", json=valid_order)
    assert response.status_code == 201
    assert response.headers["content-type"].startswith("application/json")
    payload = response.json()
    assert type(payload["id"]) is int
    assert payload["id"] > 0
    assert payload == {
        **valid_order, "id": payload["id"], "status": "pending", "total_cents": 2500
    }


@pytest.mark.smoke
def test_read_order(client, order_id, valid_order):
    response = client.get(f"/orders/{order_id}")
    assert response.status_code == 200
    assert response.json() == {
        **valid_order, "id": order_id, "status": "pending", "total_cents": 2500
    }


@pytest.mark.smoke
def test_list_orders(client, valid_order, order_id):
    created = client.post("/orders", json=valid_order)
    assert created.status_code == 201
    second = created.json()["id"]
    result = client.get("/orders")
    assert result.status_code == 200
    assert second != order_id
    assert [o["id"] for o in result.json()] == [order_id, second]


@pytest.mark.smoke
def test_update_quantity_recalculates_total(client, order_id):
    result = client.patch(f"/orders/{order_id}", json={"quantity": 3})
    assert result.status_code == 200
    assert result.json()["total_cents"] == 3750
    persisted = client.get(f"/orders/{order_id}")
    assert persisted.status_code == 200
    assert persisted.json() == result.json()


@pytest.mark.smoke
def test_delete_pending_order(client, order_id):
    deleted = client.delete(f"/orders/{order_id}")
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.get(f"/orders/{order_id}").status_code == 404
    assert client.get("/orders").json() == []


@pytest.mark.contract
@pytest.mark.parametrize("field,value", [
    ("quantity", 1), ("quantity", 100),
    ("unit_price_cents", 1), ("unit_price_cents", 1_000_000),
    ("product", "x"), ("product", "x" * 100),
])
def test_valid_boundaries(client, valid_order, field, value):
    payload = {**valid_order, field: value}
    result = client.post("/orders", json=payload)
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
def test_invalid_input(client, valid_order, field, value):
    result = client.post("/orders", json={**valid_order, field: value})
    assert result.status_code == 422
    assert any(error["loc"] == ["body", field] for error in result.json()["detail"])
    assert client.get("/orders").json() == []


@pytest.mark.contract
@pytest.mark.parametrize("field", ["product", "quantity", "unit_price_cents"])
def test_missing_required_field(client, valid_order, field):
    valid_order.pop(field)
    assert client.post("/orders", json=valid_order).status_code == 422
    assert client.get("/orders").json() == []


@pytest.mark.contract
@pytest.mark.parametrize("field,value", [
    ("id", 999), ("total_cents", 1), ("status", "shipped"),
])
def test_extra_fields_rejected(client, valid_order, field, value):
    assert client.post("/orders", json={**valid_order, field: value}).status_code == 422
    assert client.get("/orders").json() == []


@pytest.mark.contract
def test_product_trimmed(client, valid_order):
    response = client.post("/orders", json={**valid_order, "product": "  Bottle  "})
    assert response.status_code == 201
    assert response.json()["product"] == "Bottle"


@pytest.mark.contract
@pytest.mark.parametrize("body", [
    {}, {"quantity": 0}, {"quantity": 101}, {"quantity": "3"},
    {"quantity": 2, "unit_price_cents": 1},
])
def test_invalid_quantity_updates_preserve_order(client, order_id, body):
    path = f"/orders/{order_id}"
    before = client.get(path).json()
    assert client.patch(path, json=body).status_code == 422
    assert client.get(path).json() == before


@pytest.mark.contract
@pytest.mark.parametrize("method,path,body", [
    ("GET", "/orders/999", None),
    ("PATCH", "/orders/999", {"quantity": 3}),
    ("DELETE", "/orders/999", None),
    ("PATCH", "/orders/999/status", {"status": "confirmed"}),
])
def test_missing_order(client, method, path, body):
    kwargs = {"json": body} if body is not None else {}
    result = client.request(method, path, **kwargs)
    assert result.status_code == 404
    assert result.json() == {"detail": "Order not found"}


@pytest.mark.smoke
@pytest.mark.business
@pytest.mark.parametrize("states", [
    ("confirmed", "shipped"), ("cancelled",), ("confirmed", "cancelled"),
])
def test_valid_status_lifecycle(client, order_id, states):
    uri = f"/orders/{order_id}/status"
    for state in states:
        result = client.patch(uri, json={"status": state})
        assert result.status_code == 200
        assert result.json()["status"] == state
    assert client.get(f"/orders/{order_id}").json()["status"] == states[-1]


@pytest.mark.business
@pytest.mark.parametrize("initial,target", [
    ((), "shipped"), ((), "pending"),
    (("confirmed",), "pending"), (("confirmed",), "confirmed"),
    (("confirmed", "shipped"), "cancelled"),
    (("confirmed", "shipped"), "shipped"),
    (("cancelled",), "confirmed"), (("cancelled",), "cancelled"),
])
def test_invalid_transitions_preserve_order(client, order_id, initial, target):
    path = f"/orders/{order_id}"
    for state in initial:
        assert client.patch(f"{path}/status", json={"status": state}).status_code == 200
    before = client.get(path).json()
    result = client.patch(f"{path}/status", json={"status": target})
    assert result.status_code == 409
    assert result.json() == {"detail": "Invalid status transition"}
    assert client.get(path).json() == before


@pytest.mark.contract
def test_invalid_status(client, order_id):
    response = client.patch(f"/orders/{order_id}/status", json={"status": "bogus"})
    assert response.status_code == 422
    assert client.get(f"/orders/{order_id}").json()["status"] == "pending"


@pytest.mark.business
@pytest.mark.parametrize("states", [
    ("confirmed",), ("confirmed", "shipped"), ("cancelled",),
])
def test_non_pending_orders_cannot_be_edited_or_deleted(client, order_id, states):
    path = f"/orders/{order_id}"
    for state in states:
        assert client.patch(f"{path}/status", json={"status": state}).status_code == 200
    before = client.get(path).json()
    assert client.patch(path, json={"quantity": 4}).status_code == 409
    assert client.delete(path).status_code == 409
    assert client.get(path).json() == before


@pytest.mark.persistence
def test_persists_after_server_restart(api_factory, valid_order):
    with api_factory() as first:
        created = first.post("/orders", json=valid_order)
        assert created.status_code == 201
        order = created.json()
        updated = first.patch(f"/orders/{order['id']}/status", json={"status": "confirmed"})
        assert updated.status_code == 200
    with api_factory() as restarted:
        persisted = restarted.get(f"/orders/{order['id']}")
        assert persisted.status_code == 200
        assert persisted.json() == updated.json()
