# shopping_service.py - STU-203: עגלת קניות
#
# SRP:      העגלה היא אחריות נפרדת. CourseService נשאר "קטלוג קורסים" בלבד.
# DI:       ShoppingService מקבל CourseService מבחוץ (בבנאי) ולא יוצר אותו.
# Strategy: העגלה לא יודעת אילו הנחות קיימות. מי שקורא ל-calculate_total
#           מעביר פונקציה שבוחרת אסטרטגיה לכל קורס, בלי if/elif של הנחות כאן.
from typing import Callable

from services import CourseService
from strategies import IPricingStrategy

# פונקציה שמקבלת קורס (dict עם "dept") ומחזירה את אסטרטגיית התמחור שלו
StrategySelector = Callable[[dict], IPricingStrategy]

DEFAULT_MAX_ITEMS = 4


class CartLimitError(ValueError):
    """STU-304: העגלה מלאה. יורשת מ-ValueError, כך שקוד קיים שתופס ValueError ממשיך לעבוד."""


class ShoppingService:

    def __init__(self, course_service: CourseService, max_items: int = DEFAULT_MAX_ITEMS):
        self._course_service = course_service
        self._max_items = max_items          # STU-304: המגבלה מוזרקת (DI)
        self._items: list[dict] = []

    def add_to_cart(self, course_id: str) -> bool:
        """
        מוסיפה קורס לעגלה.
        True  - הקורס נוסף.
        False - הקורס כבר בעגלה (אין כפילויות).
        ValueError - אין קורס עם המזהה הזה (והעגלה לא משתנה).
        CartLimitError - העגלה מלאה (והעגלה לא משתנה).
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
        STU-301: מסירה קורס מהעגלה.
        True  - הקורס היה בעגלה והוסר.
        False - הקורס לא היה בעגלה (העגלה לא משתנה).
        """
        for index, item in enumerate(self._items):
            if item["id"] == course_id:
                del self._items[index]
                return True
        return False

    def get_items(self) -> list[dict]:
        """מחזירה עותק, כדי שאי אפשר יהיה לשנות את העגלה מבחוץ."""
        return list(self._items)

    def calculate_total(self, strategy_selector: StrategySelector) -> float:
        """סכום העגלה, כשכל קורס מתומחר לפי האסטרטגיה שנבחרה עבורו."""
        return sum(
            strategy_selector(course).calculate_price(course["price"])
            for course in self._items
        )

    def _contains(self, course_id: str) -> bool:
        return any(item["id"] == course_id for item in self._items)
