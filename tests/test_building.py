import math
import unittest

import building as bld
from geometry import calculate_area, calculate_perimeter


def make_engineering_centre():
    """The reference demo building from the specification (section 18)."""
    centre = bld.create_building("Engineering Centre")
    rooms = [
        [
            ("Reception", "office", 6, 4, 0, 0),
            ("Storage", "storage", 4, 4, 6, 0),
            ("Classroom", "education", 8, 6, 0, 4),
            ("Toilet", "toilet", 2, 6, 8, 4),
        ],
        [
            ("Office A", "office", 5, 10, 0, 0),
            ("Office B", "office", 5, 7, 5, 0),
            ("Toilet", "toilet", 5, 3, 5, 7),
        ],
        [
            ("Apartment A", "residential", 5, 10, 0, 0),
            ("Apartment B", "residential", 5, 10, 5, 0),
        ],
    ]
    for floor_rooms in rooms:
        floor = bld.add_floor(centre)
        for name, space_type, width, length, x, y in floor_rooms:
            bld.add_space(centre, floor["level"], name, space_type, width, length, x, y)
    return centre


class TestCreateBuilding(unittest.TestCase):
    def test_new_building_has_name_schema_and_no_floors(self):
        building = bld.create_building("  Library  ")
        self.assertEqual(building["name"], "Library")
        self.assertEqual(building["schema_version"], bld.SCHEMA_VERSION)
        self.assertEqual(building["floors"], [])

    def test_rejects_empty_name(self):
        for name in ["", "   "]:
            with self.assertRaises(ValueError):
                bld.create_building(name)

    def test_rejects_too_long_name(self):
        with self.assertRaises(ValueError):
            bld.create_building("x" * (bld.MAX_BUILDING_NAME + 1))


class TestFloors(unittest.TestCase):
    def test_levels_count_up_from_zero(self):
        building = bld.create_building("B")
        levels = [bld.add_floor(building)["level"] for _ in range(3)]
        self.assertEqual(levels, [0, 1, 2])

    def test_floor_labels(self):
        building = bld.create_building("B")
        ground = bld.add_floor(building)
        first = bld.add_floor(building)
        named = bld.add_floor(building, "Roof plant")
        self.assertEqual(bld.floor_label(ground), "Ground floor")
        self.assertEqual(bld.floor_label(first), "Level 1")
        self.assertEqual(bld.floor_label(named), "Roof plant")

    def test_get_floor(self):
        building = bld.create_building("B")
        bld.add_floor(building)
        self.assertEqual(bld.get_floor(building, 0)["level"], 0)
        self.assertIsNone(bld.get_floor(building, 5))


class TestAddSpace(unittest.TestCase):
    def setUp(self):
        self.building = bld.create_building("B")
        bld.add_floor(self.building)
        bld.add_floor(self.building)

    def test_space_fields_and_id(self):
        space = bld.add_space(self.building, 0, "Reception", "office", 6, 4, -1.5, 2)
        self.assertEqual(
            space,
            {
                "id": "F0-S001",
                "name": "Reception",
                "type": "office",
                "width": 6.0,
                "length": 4.0,
                "x": -1.5,
                "y": 2.0,
            },
        )
        self.assertIsInstance(space["width"], float)

    def test_ids_are_per_floor(self):
        bld.add_space(self.building, 0, "A", "office", 1, 1, 0, 0)
        second = bld.add_space(self.building, 0, "B", "office", 1, 1, 1, 0)
        upstairs = bld.add_space(self.building, 1, "C", "office", 1, 1, 0, 0)
        self.assertEqual(second["id"], "F0-S002")
        self.assertEqual(upstairs["id"], "F1-S001")

    def test_all_five_types_accepted(self):
        for space_type in ["residential", "office", "education", "toilet", "storage"]:
            bld.add_space(self.building, 0, space_type, space_type, 1, 1, 0, 0)
        self.assertEqual(len(bld.get_floor(self.building, 0)["spaces"]), 5)

    def test_type_is_case_insensitive(self):
        space = bld.add_space(self.building, 0, "A", "Office", 1, 1, 0, 0)
        self.assertEqual(space["type"], "office")

    def test_unknown_floor(self):
        with self.assertRaises(ValueError):
            bld.add_space(self.building, 9, "A", "office", 1, 1, 0, 0)

    def test_invalid_values_rejected_and_nothing_added(self):
        bad_inputs = [
            ("", "office", 1, 1, 0, 0),
            ("A", "kitchen", 1, 1, 0, 0),
            ("A", "office", 0, 1, 0, 0),
            ("A", "office", 1, -2, 0, 0),
            ("A", "office", math.nan, 1, 0, 0),
            ("A", "office", math.inf, 1, 0, 0),
            ("A", "office", 1, 1, -math.inf, 0),
            ("A", "office", 1, 1, 0, math.nan),
            ("A", "office", True, 1, 0, 0),
            ("A", "office", "5", 1, 0, 0),
        ]
        for values in bad_inputs:
            with self.subTest(values=values), self.assertRaises(ValueError):
                bld.add_space(self.building, 0, *values)
        self.assertEqual(bld.get_floor(self.building, 0)["spaces"], [])


class TestEditAndRemove(unittest.TestCase):
    def setUp(self):
        self.building = bld.create_building("B")
        bld.add_floor(self.building)
        self.space = bld.add_space(self.building, 0, "Office", "office", 6, 4, 0, 0)

    def test_edit_every_field(self):
        changes = {
            "name": "Store",
            "type": "storage",
            "width": 2.5,
            "length": 3,
            "x": -4,
            "y": 7.25,
        }
        edited = bld.edit_space(self.building, "F0-S001", changes)
        self.assertEqual(
            edited,
            {
                "id": "F0-S001",
                "name": "Store",
                "type": "storage",
                "width": 2.5,
                "length": 3.0,
                "x": -4.0,
                "y": 7.25,
            },
        )

    def test_failed_edit_changes_nothing(self):
        before = dict(self.space)
        with self.assertRaises(ValueError):
            bld.edit_space(self.building, "F0-S001", {"name": "New", "width": -1})
        self.assertEqual(self.space, before)

    def test_cannot_change_id_or_unknown_field(self):
        for changes in [{"id": "F0-S999"}, {"colour": "red"}]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                bld.edit_space(self.building, "F0-S001", changes)

    def test_edit_unknown_space(self):
        with self.assertRaises(ValueError):
            bld.edit_space(self.building, "F0-S404", {"name": "X"})

    def test_remove_space(self):
        removed = bld.remove_space(self.building, "F0-S001")
        self.assertEqual(removed["name"], "Office")
        self.assertEqual(bld.find_space(self.building, "F0-S001"), (None, None))
        with self.assertRaises(ValueError):
            bld.remove_space(self.building, "F0-S001")

    def test_ids_stay_unique_after_delete_and_add(self):
        bld.add_space(self.building, 0, "Two", "office", 1, 1, 0, 0)
        bld.add_space(self.building, 0, "Three", "office", 1, 1, 0, 0)
        bld.remove_space(self.building, "F0-S002")
        new_space = bld.add_space(self.building, 0, "Four", "office", 1, 1, 0, 0)
        ids = [s["id"] for s in bld.get_floor(self.building, 0)["spaces"]]
        self.assertEqual(new_space["id"], "F0-S004")
        self.assertEqual(len(ids), len(set(ids)))


class TestParseNumber(unittest.TestCase):
    def test_valid_numbers(self):
        cases = {"5": 5.0, " 2.75 ": 2.75, "-3": -3.0, "1e2": 100.0, "0": 0.0}
        for text, expected in cases.items():
            self.assertEqual(bld.parse_number(text, "Width"), expected)

    def test_invalid_numbers(self):
        for text in ["", "   ", "abc", "5m", "nan", "NaN", "inf", "-Infinity"]:
            with self.subTest(text=text), self.assertRaises(ValueError) as caught:
                bld.parse_number(text, "Width")
            self.assertIn("Width", str(caught.exception))


class TestParseSpaceForm(unittest.TestCase):
    def test_valid_form(self):
        texts = {
            "name": " Lab ",
            "type": "Education",
            "width": "8",
            "length": "6.5",
            "x": "-2",
            "y": "0",
        }
        self.assertEqual(
            bld.parse_space_form(texts),
            {
                "name": "Lab",
                "type": "education",
                "width": 8.0,
                "length": 6.5,
                "x": -2.0,
                "y": 0.0,
            },
        )

    def test_every_problem_reported_at_once(self):
        texts = {
            "name": "",
            "type": "garage",
            "width": "-1",
            "length": "abc",
            "x": "",
            "y": "nan",
        }
        with self.assertRaises(ValueError) as caught:
            bld.parse_space_form(texts)
        message = str(caught.exception)
        for expected in [
            "Space name",
            "Type",
            "Width must be greater",
            "Length must be a number",
            "X is required",
            "Y must be a finite",
        ]:
            self.assertIn(expected, message)


class TestWizardInput(unittest.TestCase):
    def test_floor_count(self):
        self.assertEqual(bld.parse_floor_count(" 3 "), 3)
        for text in ["", "0", "-1", "2.5", "abc", str(bld.MAX_FLOORS + 1)]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                bld.parse_floor_count(text)

    def test_space_counts_same_or_per_floor(self):
        self.assertEqual(bld.parse_space_counts("4", 3), [4, 4, 4])
        self.assertEqual(bld.parse_space_counts("4, 3, 0", 3), [4, 3, 0])

    def test_space_counts_invalid(self):
        for text in [
            "",
            "4, 3",
            "a",
            "-1",
            "2.5",
            "4,,3",
            str(bld.MAX_SPACES_PER_FLOOR + 1),
        ]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                bld.parse_space_counts(text, 3)

    def test_rename_building(self):
        building = bld.create_building("Old")
        bld.rename_building(building, " New ")
        self.assertEqual(building["name"], "New")
        with self.assertRaises(ValueError):
            bld.rename_building(building, "")
        self.assertEqual(building["name"], "New")


class TestValidateBuilding(unittest.TestCase):
    def setUp(self):
        self.data = make_engineering_centre()

    def test_valid_building_has_no_errors(self):
        self.assertEqual(bld.validate_building(self.data), [])

    def test_not_a_dict(self):
        self.assertTrue(bld.validate_building([1, 2]))

    def test_missing_and_wrong_top_level_fields(self):
        cases = [
            ("schema_version", None, "missing"),
            ("schema_version", 2, "replace"),
            ("name", "", "replace"),
            ("name", None, "missing"),
            ("floors", "lots", "replace"),
            ("floors", [], "replace"),
        ]
        for key, value, mode in cases:
            data = make_engineering_centre()
            if mode == "missing":
                del data[key]
            else:
                data[key] = value
            with self.subTest(key=key, value=value):
                self.assertTrue(bld.validate_building(data))

    def test_duplicate_level(self):
        self.data["floors"][1]["level"] = 0
        self.assertTrue(any("level" in e for e in bld.validate_building(self.data)))

    def test_duplicate_space_id(self):
        spaces = self.data["floors"][0]["spaces"]
        spaces[1]["id"] = spaces[0]["id"]
        self.assertTrue(any("Duplicate" in e for e in bld.validate_building(self.data)))

    def test_bad_space_values(self):
        cases = [
            ("width", 0),
            ("length", math.nan),
            ("x", math.inf),
            ("type", "garage"),
            ("y", 10**400),
            ("width", True),
            ("width", "6"),
            ("name", ""),
        ]
        for key, value in cases:
            data = make_engineering_centre()
            data["floors"][0]["spaces"][0][key] = value
            with self.subTest(key=key, value=value):
                self.assertTrue(bld.validate_building(data))

    def test_missing_space_field(self):
        del self.data["floors"][2]["spaces"][0]["x"]
        self.assertTrue(bld.validate_building(self.data))

    def test_floor_without_spaces_is_valid(self):
        bld.add_floor(self.data)
        self.assertEqual(bld.validate_building(self.data), [])


class TestEngineeringCentre(unittest.TestCase):
    def test_structure_and_areas_match_specification(self):
        centre = make_engineering_centre()
        floors = centre["floors"]
        self.assertEqual(len(floors), 3)
        self.assertEqual(sum(len(f["spaces"]) for f in floors), 9)
        for floor in floors:
            floor_area = sum(calculate_area(s) for s in floor["spaces"])
            self.assertAlmostEqual(floor_area, 100.0)

    def test_area_and_perimeter(self):
        space = {"width": 6.0, "length": 4.0}
        self.assertEqual(calculate_area(space), 24.0)
        self.assertEqual(calculate_perimeter(space), 20.0)


if __name__ == "__main__":
    unittest.main()
