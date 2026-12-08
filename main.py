# main.py - V5: STU-202 - מחיר אמיתי לכל קורס
# מה השתנה מ-step-1?
#   הקבוע BASE_PRICE נמחק. כל קורס מגיע עם "price" משלו מ-data.py.
from data import COURSES_DB
from services import CourseService
from student import Student          # מייבאים את המחלקה, לא את המודול
from strategies import (
    IPricingStrategy,
    DefaultStrategy,
    FixedDiscountStrategy,
    PercentageDiscountStrategy,
)
from exporters import CsvExporter, HtmlExporter
from shopping_service import ShoppingService

# STU-304: the secretary's rule. Set here, where main() builds the objects.
MAX_COURSES_PER_CART = 4

def choose_pricing_strategy(student: Student, course_dept: str) -> IPricingStrategy:
    """
    הלוגיקה של *בחירת* האסטרטגיה נמצאת אצל הלקוח (Client), לא ב-Service.
    הוצאנו אותה לפונקציה כדי שנוכל לבדוק אותה ב-PyTest.
    """
    if student.is_excellent:
        return PercentageDiscountStrategy(25)
    if student.department == "cs" and course_dept == "cs":
        return PercentageDiscountStrategy(10)
    if student.department == "math" and course_dept == "math":
        return FixedDiscountStrategy(20)
    return DefaultStrategy()


def format_cart(shopping: ShoppingService, student: Student) -> str:
    """STU-203: return the cart items and the total as text (kept apart from print so it is easy to test)."""
    def selector(course):
        return choose_pricing_strategy(student, course["dept"])

    priced_items = shopping.get_priced_items(selector)
    if not priced_items:
        return "Your cart is empty."

    lines = ["--- Your cart ---"]
    for course, price in priced_items:
        lines.append(f"> ID: {course['id']}, Name: {course['name']}, Price: {price:.2f}")
    lines.append(f"Total: {sum(price for _, price in priced_items):.2f}")
    return "\n".join(lines)


def ask_add_to_cart(shopping: ShoppingService) -> None:
    """STU-203: after the course list, ask whether to add a course to the cart."""
    course_id = input("Add a course to cart? (id, Enter to skip): ").strip()
    if not course_id:
        return
    try:
        if shopping.add_to_cart(course_id):
            print(f"Course {course_id} added to cart.")
        else:
            print(f"Course {course_id} is already in your cart.")
    except ValueError as e:
        print(f"Error: {e}")


def handle_remove(shopping: ShoppingService, course_service: CourseService, command: str) -> None:
    """STU-301: handle the 'remove <id>' CLI command."""
    parts = command.split()
    if len(parts) != 2:
        print("Usage: remove <course id>")
        return
    course_id = parts[1]
    if course_service.get_course_by_id(course_id) is None:
        print(f"Course {course_id} does not exist.")
        return
    if shopping.remove_from_cart(course_id):
        print(f"Course {course_id} removed from cart.")
    else:
        print(f"Course {course_id} is not in your cart.")


def select_student(students: dict) -> Student:
    """בחירת הסטודנט המחובר (במקום מערכת התחברות אמיתית)."""
    print("Choose a student:")
    for key, s in students.items():
        print(f"  {key}) {s}")
    while True:
        choice = input("> ").strip()
        if choice in students:
            return students[choice]
        print("Invalid choice, try again.")


def main():
    # 1. שלב ההרכבה (Composition) - כאן יוצרים את כל האובייקטים
    service = CourseService(db=COURSES_DB)
    shopping = ShoppingService(course_service=service, max_items=MAX_COURSES_PER_CART)   # DI
    exporters = {"html": HtmlExporter(), "csv": CsvExporter()}
    students = {
        "1": Student("1", "Dana", "cs"),
        "2": Student("2", "Yossi", "math"),
        "3": Student("3", "Noa", "cs", is_excellent=True),
    }
    student = select_student(students)

    # 2. שלב הריצה (Execution)
    print("Welcome to the Course Search Engine")
    while True:
        dept = input("Enter department (cs/math), 'cart', 'remove <id>' or 'q' to quit: ").strip().lower()

        if dept == "q":
            print("Goodbye!")
            break

        if dept == "remove" or dept.startswith("remove "):
            handle_remove(shopping, service, dept)
            continue

        if dept == "cart":
            print(format_cart(shopping, student))
            continue

        courses = service.find_courses_by_dept(dept)

        if courses is None:
            print(f"Error: Department '{dept}' not found.")
            continue

        print(f"--- Courses in '{dept}' ---")

        if not courses:
            print("No courses found.")
            continue

        # האסטרטגיה תלויה בסטודנט ובמחלקה בלבד, אז בוחרים אותה פעם אחת
        strategy = choose_pricing_strategy(student, dept)

        for course in courses:
            prereq_str = service.get_formatted_prereqs(course)
            final_price = service.calculate_price(strategy, course["price"])
            print(f"> ID: {course['id']}, Name: {course['name']}, "
                  f"Prereqs: {prereq_str}, Price: {final_price:.2f}")

        print("-" * (len(dept) + 18) + "\n")

        ask_add_to_cart(shopping)

        # ייצוא - Template Method
        fmt = input("Export report? (html/csv, Enter to skip): ").strip().lower()
        exporter = exporters.get(fmt)
        if exporter:
            print(exporter.export(courses))


if __name__ == "__main__":
    main()
