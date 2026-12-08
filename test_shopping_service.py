# test_shopping_service.py - STU-203: shopping cart
#
# Each acceptance criterion from the ticket is a test here (AC1..AC4).
# AC5 (the CLI) is tested in test_main.py.
import pytest

from services import CourseService
from shopping_service import ShoppingService
from strategies import (
    DefaultStrategy,
    FixedDiscountStrategy,
    PercentageDiscountStrategy,
)

# A small fake database, so these tests do not depend on future changes in data.py
MOCK_DB = {
    "cs": [
        {"id": "101", "name": "Intro to CS", "prereqs": [], "price": 100},
        {"id": "202", "name": "Data Structures", "prereqs": ["101"], "price": 150},
    ],
    "math": [
        {"id": "901", "name": "Calculus 1", "prereqs": [], "price": 120},
    ],
}


@pytest.fixture
def shopping():
    # DI: we pass in a CourseService with a fake database. The cart does not create it.
    return ShoppingService(CourseService(db=MOCK_DB))


# --- AC1 ---
def test_add_existing_course_to_empty_cart_returns_true(shopping):
    # Given an empty cart
    assert shopping.get_items() == []
    # When we add an existing course id
    result = shopping.add_to_cart("101")
    # Then the course is in the cart and add_to_cart returns True
    assert result is True
    assert [c["id"] for c in shopping.get_items()] == ["101"]


# --- AC2 ---
def test_add_same_course_twice_returns_false_without_duplicate(shopping):
    # Given a course that is already in the cart
    shopping.add_to_cart("101")
    # When we add it again
    result = shopping.add_to_cart("101")
    # Then we get False and no duplicate
    assert result is False
    assert len(shopping.get_items()) == 1


# --- AC3 ---
def test_add_unknown_course_raises_value_error_and_cart_unchanged(shopping):
    # Given a cart with one course
    shopping.add_to_cart("101")
    # When we add an id that does not exist / Then ValueError
    with pytest.raises(ValueError):
        shopping.add_to_cart("999")
    # and the cart does not change
    assert [c["id"] for c in shopping.get_items()] == ["101"]


def test_get_items_returns_a_copy(shopping):
    # Edge case: changing the returned list must not change the cart
    shopping.add_to_cart("101")
    shopping.get_items().clear()
    assert len(shopping.get_items()) == 1


# --- AC4 ---
def test_total_of_empty_cart_is_zero(shopping):
    assert shopping.calculate_total(lambda course: DefaultStrategy()) == 0


def test_total_without_discount_is_sum_of_prices(shopping):
    shopping.add_to_cart("101")
    shopping.add_to_cart("901")
    assert shopping.calculate_total(lambda course: DefaultStrategy()) == 220


def test_total_applies_strategy_chosen_per_course(shopping):
    # Given one cs course and one math course in the cart
    shopping.add_to_cart("202")   # 150
    shopping.add_to_cart("901")   # 120

    # Pick a strategy by each course's department: 10% off cs, 20 off math
    def selector(course):
        if course["dept"] == "cs":
            return PercentageDiscountStrategy(10)
        return FixedDiscountStrategy(20)

    # When we calculate / Then 150*0.9 + (120-20) = 135 + 100
    assert shopping.calculate_total(selector) == pytest.approx(235)


def test_priced_items_match_the_total(shopping):
    # Review fix: line prices and the total come from the same method, so they always agree
    shopping.add_to_cart("202")   # 150 -> 135
    shopping.add_to_cart("901")   # 120 -> 100

    def selector(course):
        if course["dept"] == "cs":
            return PercentageDiscountStrategy(10)
        return FixedDiscountStrategy(20)

    priced = shopping.get_priced_items(selector)
    assert [(course["id"], price) for course, price in priced] == [("202", 135), ("901", 100)]
    assert sum(price for _, price in priced) == pytest.approx(shopping.calculate_total(selector))


def test_selector_receives_each_course_in_cart(shopping):
    shopping.add_to_cart("101")
    shopping.add_to_cart("901")
    seen = []

    def spy_selector(course):
        seen.append(course["id"])
        return DefaultStrategy()

    shopping.calculate_total(spy_selector)
    assert sorted(seen) == ["101", "901"]


# --- STU-301 (bonus): remove from cart ---

def test_remove_course_in_cart_returns_true_and_total_updates(shopping):
    # Given two courses in the cart
    shopping.add_to_cart("101")   # 100
    shopping.add_to_cart("901")   # 120
    # When we remove one of them
    result = shopping.remove_from_cart("101")
    # Then we get True and the total is updated
    assert result is True
    assert [c["id"] for c in shopping.get_items()] == ["901"]
    assert shopping.calculate_total(lambda course: DefaultStrategy()) == 120


def test_remove_course_not_in_cart_returns_false(shopping):
    # Given a course that exists in the catalog but is not in the cart
    shopping.add_to_cart("101")
    # When we remove it / Then False, and the cart does not change
    assert shopping.remove_from_cart("202") is False
    assert [c["id"] for c in shopping.get_items()] == ["101"]


def test_remove_unknown_id_returns_false(shopping):
    # Edge case: an id that does not exist at all. Still False, not an exception
    assert shopping.remove_from_cart("999") is False
