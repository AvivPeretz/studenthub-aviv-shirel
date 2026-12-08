# shopping_service.py - STU-203: shopping cart
#
# SRP:      the cart is its own responsibility. CourseService stays a course catalog.
# DI:       ShoppingService gets a CourseService from the outside, in the constructor.
# Strategy: the cart does not know which discounts exist. The caller passes a
#           function that picks a pricing strategy for each course.
from typing import Callable

from services import CourseService
from strategies import IPricingStrategy

# Takes a course (a dict that includes "dept") and returns its pricing strategy
StrategySelector = Callable[[dict], IPricingStrategy]

DEFAULT_MAX_ITEMS = 4


class CartLimitError(ValueError):
    """STU-304: the cart is full. It extends ValueError, so code that already catches ValueError keeps working."""


class ShoppingService:

    def __init__(self, course_service: CourseService, max_items: int = DEFAULT_MAX_ITEMS):
        self._course_service = course_service
        self._max_items = max_items          # STU-304: the limit is passed in (DI)
        self._items: list[dict] = []

    def add_to_cart(self, course_id: str) -> bool:
        """
        Add a course to the cart.
        Returns True if it was added, False if it is already in the cart.
        Raises ValueError if the course does not exist, and CartLimitError if the
        cart is full. In both cases the cart is not changed.
        """
        course = self._course_service.get_course_by_id(course_id)
        if course is None:
            raise ValueError(f"Course '{course_id}' does not exist")
        if self._contains(course_id):
            return False
        if len(self._items) >= self._max_items:
            raise CartLimitError(
                f"Cart is full: you can register for a maximum of {self._max_items} courses"
            )
        self._items.append(course)
        return True

    def remove_from_cart(self, course_id: str) -> bool:
        """
        STU-301: remove a course from the cart.
        Returns True if it was in the cart and was removed,
        False if it was not in the cart (the cart is not changed).
        """
        for index, item in enumerate(self._items):
            if item["id"] == course_id:
                del self._items[index]
                return True
        return False

    def get_items(self) -> list[dict]:
        """Return a copy, so callers cannot change the cart from the outside."""
        return list(self._items)

    def get_priced_items(self, strategy_selector: StrategySelector) -> list[tuple[dict, float]]:
        """
        Return each course in the cart together with its final price.
        This is the only place that applies the pricing strategy, so line prices
        and the total always match.
        """
        return [
            (course, strategy_selector(course).calculate_price(course["price"]))
            for course in self._items
        ]

    def calculate_total(self, strategy_selector: StrategySelector) -> float:
        """Total price of the cart, with each course priced by its own strategy."""
        return sum(price for _, price in self.get_priced_items(strategy_selector))

    def _contains(self, course_id: str) -> bool:
        return any(item["id"] == course_id for item in self._items)
