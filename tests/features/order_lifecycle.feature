@bdd @business
Feature: Order lifecycle
  Orders may progress only through allowed business states.
  Non-pending orders cannot be edited or deleted.

  Background:
    Given a pending order exists

  @smoke
  Scenario: Confirm and ship an order
    When the order is transitioned to "confirmed"
    And the order is transitioned to "shipped"
    Then the stored order status is "shipped"

  @smoke
  Scenario: Cancel a pending order
    When the order is transitioned to "cancelled"
    Then the stored order status is "cancelled"

  @smoke
  Scenario: Cancel a confirmed order
    When the order is transitioned to "confirmed"
    And the order is transitioned to "cancelled"
    Then the stored order status is "cancelled"

  Scenario Outline: Reject an illegal status transition
    Given the order has reached "<initial>"
    When a transition to "<target>" is requested
    Then the API rejects the transition with status 409
    And the stored order remains unchanged

    Examples:
      | initial   | target    |
      | pending   | shipped   |
      | pending   | pending   |
      | confirmed | pending   |
      | confirmed | confirmed |
      | shipped   | cancelled |
      | shipped   | shipped   |
      | cancelled | confirmed |
      | cancelled | cancelled |

  Scenario Outline: Protect non-pending orders from modification
    Given the order has reached "<initial>"
    When an edit and a deletion are requested
    Then both operations are rejected with status 409
    And the stored order remains unchanged

    Examples:
      | initial   |
      | confirmed |
      | shipped   |
      | cancelled |
