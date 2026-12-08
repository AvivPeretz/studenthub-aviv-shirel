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


# --- STU-304 (bonus): cart size limit ---
from shopping_service import CartLimitError

BIG_DB = {"cs": [{"id": str(i), "name": f"Course {i}", "prereqs": [], "price": 10 * i}
                 for i in range(1, 7)]}


def test_fifth_course_is_rejected_with_clear_message():
    # Given a cart with 4 courses (the default limit)
    shopping = ShoppingService(CourseService(db=BIG_DB))
    for course_id in ["1", "2", "3", "4"]:
        shopping.add_to_cart(course_id)
    # When we add a fifth one / Then it is rejected with a clear message
    with pytest.raises(CartLimitError, match="maximum of 4 courses"):
        shopping.add_to_cart("5")


def test_rejected_add_leaves_cart_unchanged():
    shopping = ShoppingService(CourseService(db=BIG_DB))
    for course_id in ["1", "2", "3", "4"]:
        shopping.add_to_cart(course_id)
    total_before = shopping.calculate_total(lambda course: DefaultStrategy())
    with pytest.raises(CartLimitError):
        shopping.add_to_cart("5")
    assert [c["id"] for c in shopping.get_items()] == ["1", "2", "3", "4"]
    assert shopping.calculate_total(lambda course: DefaultStrategy()) == total_before


def test_limit_is_injected_through_constructor():
    # Given a service with a limit of 2 (DI) / When we add a third / Then it is rejected
    shopping = ShoppingService(CourseService(db=BIG_DB), max_items=2)
    shopping.add_to_cart("1")
    shopping.add_to_cart("2")
    with pytest.raises(CartLimitError, match="maximum of 2 courses"):
        shopping.add_to_cart("3")


def test_cart_limit_error_is_a_value_error():
    # Code that already catches ValueError (like the CLI) keeps working as is
    assert issubclass(CartLimitError, ValueError)


def test_duplicate_in_full_cart_still_returns_false():
    # Edge case: a duplicate in a full cart is still "already in cart", not "cart is full"
    shopping = ShoppingService(CourseService(db=BIG_DB), max_items=1)
    shopping.add_to_cart("1")
    assert shopping.add_to_cart("1") is False


def test_after_remove_there_is_room_again():
    shopping = ShoppingService(CourseService(db=BIG_DB), max_items=1)
    shopping.add_to_cart("1")
    shopping.remove_from_cart("1")
    assert shopping.add_to_cart("2") is True
