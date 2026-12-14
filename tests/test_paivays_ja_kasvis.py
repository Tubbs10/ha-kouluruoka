"""Tests for the ISO day date, K-marked vegetarian option and dish names. Run: python3 -m unittest discover tests"""
import importlib.util
import unittest
from datetime import date
from pathlib import Path

_PATH = Path(__file__).resolve().parents[1] / "custom_components" / "kouluruoka" / "parser.py"
_SPEC = importlib.util.spec_from_file_location("kouluruoka_parser_2", _PATH)
parser = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(parser)


class DayDateTest(unittest.TestCase):
    def test_iso_field_wins(self):
        day = {"date": "2027-01-04", "Date": "maanantai 4.1."}
        self.assertEqual(parser.day_date(day, date(2026, 12, 30)), date(2027, 1, 4))

    def test_label_fallback(self):
        self.assertEqual(parser.day_date({"Date": "tiistai 8.12."}, date(2026, 12, 7)), date(2026, 12, 8))

    def test_bad_iso_falls_back_to_label(self):
        self.assertEqual(parser.day_date({"date": "huomenna", "Date": "ke 9.12."}, date(2026, 12, 7)), date(2026, 12, 9))

    def test_meals_for_date_uses_iso(self):
        menu = {"result": {"pageContext": {"menu": {"Days": [
            {"date": "2026-12-08", "Date": "tiistai", "Meals": [{"MealType": "Lounas", "Name": "Kalakeitto (L, G), Ruisleipä"}]},
        ]}}}}
        self.assertEqual(parser.meals_for_date(menu, date(2026, 12, 8))["lounas"]["name"], "Kalakeitto (L, G)")


class VegetarianTest(unittest.TestCase):
    def test_k_marked_variant_is_veg(self):
        meals = [
            {"MealType": "Lounas", "Name": "Broilerikastike (L, G), Riisi (K)"},
            {"MealType": "Lounas 1", "Name": "Linssikastike (L, G, K), Riisi (K)"},
        ]
        lounas, kasvis = parser.pick_side_meals(meals)
        self.assertTrue(lounas["Name"].startswith("Broilerikastike"))
        self.assertTrue(kasvis["Name"].startswith("Linssikastike"))

    def test_no_veg_without_k(self):
        meals = [{"MealType": "Lounas", "Name": "Broilerikastike (L, G)"}, {"MealType": "Lounas 1", "Name": "Kalapuikot (L)"}]
        self.assertIsNone(parser.pick_side_meals(meals)[1])


class MealTypeTest(unittest.TestCase):
    def pick(self, types):
        lounas, kasvis = parser.pick_side_meals([{"MealType": m, "Name": "Ruoka"} for m in types])
        return (lounas or {}).get("MealType"), (kasvis or {}).get("MealType")

    def test_upstream_meal_types(self):
        self.assertEqual(self.pick(["Koululounas 1", "Koululounas 2"]), ("Koululounas 1", "Koululounas 2"))
        self.assertEqual(self.pick(["*Lounas", "Lounas kasvisruoka"]), ("*Lounas", "Lounas kasvisruoka"))
        self.assertEqual(self.pick(["Kotiruokalounas", "Kasvislounas"]), ("Kotiruokalounas", "Kasvislounas"))
        self.assertEqual(self.pick(["Lounas", "Kasviskeitto"]), ("Lounas", "Kasviskeitto"))

    def test_real_veg_type_beats_koululounas_2(self):
        self.assertEqual(self.pick(["Koululounas 1", "Koululounas 2", "Kasvislounas"]), ("Koululounas 1", "Kasvislounas"))

    def test_side_options_ignored(self):
        self.assertEqual(self.pick(["Lounas", "Lounassalaatti", "Kasvislounas"]), ("Lounas", "Kasvislounas"))


class FirstDishTest(unittest.TestCase):
    def test_comma_inside_parentheses(self):
        self.assertEqual(parser.first_dish("Pinaattiletut (L, G, K), Puolukkahillo (K)"), "Pinaattiletut (L, G, K)")

    def test_plain(self):
        self.assertEqual(parser.first_dish("Pizza"), "Pizza")


if __name__ == "__main__":
    unittest.main()
