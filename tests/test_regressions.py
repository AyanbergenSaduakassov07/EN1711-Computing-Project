"""Regression tests for bugs found while reviewing the finished program."""

import unittest

import matplotlib

matplotlib.use("Agg")
from matplotlib.figure import Figure

import building as bld
from visualisation import draw_floor_plan


class TestHugeNumbers(unittest.TestCase):
    def test_huge_size_and_position_are_rejected(self):
        errors = bld.validate_space_fields("Lab", "office", 1e308, 1e308, 1e308, 0)
        self.assertEqual(len(errors), 3)

    def test_normal_values_still_pass(self):
        self.assertEqual(bld.validate_space_fields("Lab", "office", 5, 4, -3, 2), [])


class TestDollarInName(unittest.TestCase):
    def test_plan_draws_with_dollar_signs_in_names(self):
        site = bld.create_building("Lab $A_$")
        bld.add_floor(site)
        bld.add_space(site, 0, "Room $x_", "office", 4, 4, 0, 0)
        draw_floor_plan(Figure().add_subplot(), site, 0)  # raised ValueError before


class TestCountLimits(unittest.TestCase):
    """The floor and space limits must hold however the building is made."""

    def test_add_floor_stops_at_limit(self):
        building = bld.create_building("Tower")
        for _ in range(bld.MAX_FLOORS):
            bld.add_floor(building)
        with self.assertRaises(ValueError):
            bld.add_floor(building)

    def test_add_space_stops_at_limit(self):
        building = bld.create_building("Block")
        bld.add_floor(building)
        for i in range(bld.MAX_SPACES_PER_FLOOR):
            bld.add_space(building, 0, f"R{i}", "office", 1, 1, i * 2, 0)
        with self.assertRaises(ValueError):
            bld.add_space(building, 0, "Extra", "office", 1, 1, 500, 0)

    def test_loader_rejects_too_many_floors(self):
        building = bld.create_building("Tower")
        for level in range(bld.MAX_FLOORS + 1):
            building["floors"].append(
                {"level": level, "name": f"L{level}", "spaces": []}
            )
        self.assertTrue(bld.validate_building(building))


class TestResolutionAvoidsOthers(unittest.TestCase):
    def test_blocked_move_is_skipped(self):
        from geometry import suggest_resolution

        a = {"x": 0, "y": 0, "width": 6, "length": 4}
        b = {"x": 4, "y": 2, "width": 4, "length": 3}
        wall = {
            "x": 6,
            "y": 2,
            "width": 4,
            "length": 3,
        }  # sits where the right move lands
        self.assertEqual(suggest_resolution(a, b), {"x": 6, "y": 2})
        self.assertNotEqual(suggest_resolution(a, b, [wall]), {"x": 6, "y": 2})


class TestNullSpaces(unittest.TestCase):
    def test_spaces_null_is_an_error_not_a_crash(self):
        building = bld.create_building("Null")
        bld.add_floor(building)
        building["floors"][0]["spaces"] = None
        self.assertTrue(bld.validate_building(building))


class TestOddFiles(unittest.TestCase):
    def test_bom_and_deep_nesting(self):
        import os
        import tempfile

        from storage import load_building, save_building

        building = bld.create_building("Bom")
        bld.add_floor(building)
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "a.json")
            save_building(building, path)
            with open(path, encoding="utf-8") as file:
                text = file.read()
            with open(path, "w", encoding="utf-8-sig") as file:
                file.write(text)
            self.assertEqual(load_building(path)["name"], "Bom")
            with open(path, "w", encoding="utf-8") as file:
                file.write("[" * 100_000)
            with self.assertRaises(ValueError):
                load_building(path)


if __name__ == "__main__":
    unittest.main()
