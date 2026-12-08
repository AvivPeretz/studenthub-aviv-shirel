# test_main.py - STU-201: בדיקת Smoke מקצה לקצה
#
# הרעיון: לפני שמתקנים באג, כותבים בדיקה ש*משחזרת* אותו (היא חייבת להיכשל!).
# רק אחרי שראינו אותה אדומה - מתקנים, ורואים אותה הופכת לירוקה.
# מעכשיו הבאג הזה לא יוכל לחזור בלי שנדע (Regression Test).
#
# איך בודקים תוכנית שקוראת ל-input()? מחליפים את input בפונקציה מזויפת
# שמחזירה תשובות מוכנות מראש - בעזרת ה-fixture המובנה של PyTest: monkeypatch.
import builtins

import main


def run_main_with_inputs(monkeypatch, capsys, answers):
    """מריץ את main() כאילו משתמש הקליד את answers, ומחזיר את כל מה שהודפס."""
    answers_iter = iter(answers)
    monkeypatch.setattr(builtins, "input", lambda prompt="": next(answers_iter))
    main.main()
    return capsys.readouterr().out


def test_quit_immediately_does_not_crash(monkeypatch, capsys):
    # סטודנט 1, ומיד יציאה. זה בדיוק התרחיש שקרס ב-step-0
    out = run_main_with_inputs(monkeypatch, capsys, ["1", "q"])
    assert "Goodbye!" in out


def test_search_then_quit(monkeypatch, capsys):
    # סטודנט 1 (Dana, cs) -> מחלקה cs -> בלי ייצוא -> יציאה
    out = run_main_with_inputs(monkeypatch, capsys, ["1", "cs", "", "", "q"])
    assert "Intro to CS" in out
    assert "Goodbye!" in out


def test_unknown_department_shows_error(monkeypatch, capsys):
    out = run_main_with_inputs(monkeypatch, capsys, ["1", "physics", "q"])
    assert "Department 'physics' not found" in out


# --- STU-202: קריטריוני הקבלה (Acceptance Criteria) הפכו לבדיקות ---

def test_cs_student_sees_real_price_with_10_percent_discount(monkeypatch, capsys):
    # Given: Dana, סטודנטית רגילה למדמ"ח
    # When:  היא מחפשת קורסים ב-cs
    # Then:  Data Structures (150) מוצג במחיר 135.00
    out = run_main_with_inputs(monkeypatch, capsys, ["1", "cs", "", "", "q"])
    assert "Name: Data Structures, Prereqs: Intro to CS (101), Price: 135.00" in out


def test_math_student_sees_real_price_with_fixed_discount(monkeypatch, capsys):
    # Given: Yossi, סטודנט למתמטיקה
    # When:  הוא מחפש קורסים ב-math
    # Then:  Calculus 2 (180) מוצג במחיר 160.00
    out = run_main_with_inputs(monkeypatch, capsys, ["2", "math", "", "", "q"])
    assert "Name: Calculus 2" in out
    assert "Price: 160.00" in out


# --- STU-203 (AC5): cart in the CLI ---
# Answers after each department search: [add to cart, export]

def test_add_course_then_show_cart_with_total(monkeypatch, capsys):
    # Given: Dana (cs student, 10% off cs courses)
    # When:  she searches cs, adds 202 and types cart
    # Then:  Data Structures is in the cart and the total is 135.00
    out = run_main_with_inputs(monkeypatch, capsys,
                               ["1", "cs", "202", "", "cart", "q"])
    assert "Course 202 added to cart." in out
    assert "> ID: 202, Name: Data Structures, Price: 135.00" in out
    assert "Total: 135.00" in out


def test_cart_total_uses_strategy_per_course_department(monkeypatch, capsys):
    # Yossi (math student): 20 off math courses, no discount on cs
    # 901 (120 -> 100) + 101 (100 -> 100) = 200
    out = run_main_with_inputs(monkeypatch, capsys,
                               ["2", "math", "901", "", "cs", "101", "", "cart", "q"])
    assert "Total: 200.00" in out


def test_adding_same_course_twice_shows_message(monkeypatch, capsys):
    out = run_main_with_inputs(monkeypatch, capsys,
                               ["1", "cs", "101", "", "cs", "101", "", "q"])
    assert "Course 101 is already in your cart." in out


def test_adding_unknown_course_shows_error_and_does_not_crash(monkeypatch, capsys):
    out = run_main_with_inputs(monkeypatch, capsys,
                               ["1", "cs", "999", "", "cart", "q"])
    assert "Error: Course '999' does not exist" in out
    assert "Your cart is empty." in out


# --- STU-301 (bonus): remove command in the CLI ---

def test_remove_command_removes_course_and_updates_total(monkeypatch, capsys):
    # Dana adds 101 (90) and 202 (135), removes 101, and the total drops to 135
    out = run_main_with_inputs(monkeypatch, capsys,
                               ["1", "cs", "101", "", "cs", "202", "",
                                "remove 101", "cart", "q"])
    assert "Course 101 removed from cart." in out
    assert "Total: 135.00" in out


def test_remove_command_for_course_not_in_cart(monkeypatch, capsys):
    out = run_main_with_inputs(monkeypatch, capsys, ["1", "remove 202", "q"])
    assert "Course 202 is not in your cart." in out


def test_remove_command_without_id_shows_usage(monkeypatch, capsys):
    out = run_main_with_inputs(monkeypatch, capsys, ["1", "remove", "q"])
    assert "Usage: remove <course id>" in out


def test_remove_command_for_unknown_course_says_it_does_not_exist(monkeypatch, capsys):
    # Review fix: a typo in the id should not look like "not in your cart"
    out = run_main_with_inputs(monkeypatch, capsys, ["1", "remove 999", "q"])
    assert "Course 999 does not exist." in out
    assert "Course 999 is not in your cart." not in out


# --- STU-304 (bonus): cart limit in the CLI ---

def test_fifth_course_in_cli_shows_cart_full_message(monkeypatch, capsys):
    # Noa adds 4 courses (3 cs + 901), the fifth (902) is rejected, and the cart keeps 4
    answers = ["3",
               "cs", "101", "", "cs", "202", "", "cs", "303", "",
               "math", "901", "", "math", "902", "",
               "cart", "q"]
    out = run_main_with_inputs(monkeypatch, capsys, answers)
    assert "Error: Cart is full: you can register for a maximum of 4 courses" in out
    assert "ID: 902, Name: Calculus 2, Price:" not in out.split("--- Your cart ---")[1]


def test_main_passes_the_cart_limit_explicitly(monkeypatch):
    # Review fix: the secretary's rule (4 courses) is set where main() builds the objects
    import shopping_service
    monkeypatch.setattr(shopping_service, "DEFAULT_MAX_ITEMS", 99)
    created = {}
    real_init = shopping_service.ShoppingService.__init__

    def spy_init(self, course_service, max_items=shopping_service.DEFAULT_MAX_ITEMS):
        created["max_items"] = max_items
        real_init(self, course_service, max_items)

    monkeypatch.setattr(shopping_service.ShoppingService, "__init__", spy_init)
    monkeypatch.setattr(builtins, "input", lambda prompt="": "q" if "department" in prompt else "1")
    main.main()
    assert created["max_items"] == main.MAX_COURSES_PER_CART == 4
