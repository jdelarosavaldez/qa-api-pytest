"""Executable business rules, mapped to reusable resource clients."""
from pytest_bdd import given, parsers, scenarios, then, when


scenarios("../features/order_lifecycle.feature")


@given("a pending order exists", target_fixture="scenario_order")
def pending_order(orders, order_id):
    response = orders.get(order_id)
    assert response.status_code == 200
    assert response.json()["status"] == "pending"
    return order_id


def transition(orders, order_id, state):
    response = orders.update_status(order_id, {"status": state})
    assert response.status_code == 200, response.text
    assert response.json()["status"] == state


@given(parsers.parse('the order has reached "{state}"'), target_fixture="original_order")
def reach_state(orders, scenario_order, state):
    paths = {
        "pending": (),
        "confirmed": ("confirmed",),
        "shipped": ("confirmed", "shipped"),
        "cancelled": ("cancelled",),
    }
    for next_state in paths[state]:
        transition(orders, scenario_order, next_state)
    response = orders.get(scenario_order)
    assert response.status_code == 200
    return response.json()


@when(parsers.parse('the order is transitioned to "{state}"'))
def change_state(orders, scenario_order, state):
    transition(orders, scenario_order, state)


@then(parsers.parse('the stored order status is "{state}"'))
def assert_stored_state(orders, scenario_order, state):
    response = orders.get(scenario_order)
    assert response.status_code == 200
    assert response.json()["status"] == state


@when(parsers.parse('a transition to "{target}" is requested'), target_fixture="transition_response")
def request_transition(orders, scenario_order, target):
    return orders.update_status(scenario_order, {"status": target})


@then("the API rejects the transition with status 409")
def assert_rejected_transition(transition_response):
    assert transition_response.status_code == 409
    assert transition_response.json() == {"detail": "Invalid status transition"}


@when("an edit and a deletion are requested", target_fixture="operation_responses")
def edit_and_delete(orders, scenario_order):
    return (
        orders.update(scenario_order, {"quantity": 4}),
        orders.delete(scenario_order),
    )


@then("both operations are rejected with status 409")
def assert_rejected_operations(operation_responses):
    edit, deletion = operation_responses
    assert edit.status_code == 409
    assert deletion.status_code == 409


@then("the stored order remains unchanged")
def assert_unchanged(orders, scenario_order, original_order):
    response = orders.get(scenario_order)
    assert response.status_code == 200
    assert response.json() == original_order
