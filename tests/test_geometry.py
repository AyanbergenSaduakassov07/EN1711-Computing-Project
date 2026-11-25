import unittest

import building as bld
import geometry as geo
from tests.test_building import make_engineering_centre


def room(x, y, width, length, space_id="S", name="Room"):
    return {
        "id": space_id,
        "name": name,
        "type": "office",
        "width": width,
        "length": length,
        "x": x,
        "y": y,
    }


def floor_of(*spaces, level=0):
    return {"level": level, "name": "Test floor", "spaces": list(spaces)}


class TestBasics(unittest.TestCase):
    def test_bounds(self):
        self.assertEqual(geo.get_bounds(room(-2, 3, 4, 5)), (-2, 3, 2, 8))

    def test_area_and_perimeter(self):
        space = room(0, 0, 2.5, 4)
        self.assertEqual(geo.calculate_area(space), 10.0)
        self.assertEqual(geo.calculate_perimeter(space), 13.0)


class TestOverlapEdgeCases(unittest.TestCase):
    """The geometric edge cases from section 10.6 of the specification."""

    def assert_overlap(self, a, b, x, y, width, length):
        overlap = geo.calculate_overlap(a, b)
        self.assertIsNotNone(overlap)
        self.assertAlmostEqual(overlap["x"], x)
        self.assertAlmostEqual(overlap["y"], y)
        self.assertAlmostEqual(overlap["width"], width)
        self.assertAlmostEqual(overlap["length"], length)
        self.assertAlmostEqual(overlap["area"], width * length)
        # The order of the two rooms must not matter
        self.assertEqual(overlap, geo.calculate_overlap(b, a))

    def assert_no_overlap(self, a, b):
        self.assertIsNone(geo.calculate_overlap(a, b))
        self.assertIsNone(geo.calculate_overlap(b, a))

    def test_completely_separate(self):
        self.assert_no_overlap(room(0, 0, 2, 2), room(5, 5, 2, 2))

    def test_separate_in_x_only(self):
        # Y ranges overlap but X ranges do not
        self.assert_no_overlap(room(0, 0, 2, 4), room(3, 1, 2, 4))

    def test_horizontal_overlap(self):
        # Side by side, sliding into each other along X
        self.assert_overlap(
            room(0, 0, 4, 3), room(3, 0, 4, 3), x=3, y=0, width=1, length=3
        )

    def test_vertical_overlap(self):
        self.assert_overlap(
            room(0, 0, 3, 4), room(0, 2.5, 3, 4), x=0, y=2.5, width=3, length=1.5
        )

    def test_partial_overlap_reference_scenario(self):
        office_a = room(0, 0, 6, 4)
        storage_b = room(4, 2, 4, 3)
        self.assert_overlap(office_a, storage_b, x=4, y=2, width=2, length=2)

    def test_reference_scenario_resolved_by_moving(self):
        self.assert_no_overlap(room(0, 0, 6, 4), room(6, 0, 4, 3))

    def test_identical_rooms(self):
        self.assert_overlap(
            room(1, 1, 4, 4), room(1, 1, 4, 4), x=1, y=1, width=4, length=4
        )

    def test_contained_room(self):
        self.assert_overlap(
            room(0, 0, 10, 10), room(3, 4, 2, 2), x=3, y=4, width=2, length=2
        )

    def test_shared_edge_is_not_a_clash(self):
        self.assert_no_overlap(room(0, 0, 4, 4), room(4, 0, 4, 4))
        self.assert_no_overlap(room(0, 0, 4, 4), room(1, 4, 2, 2))

    def test_shared_corner_is_not_a_clash(self):
        self.assert_no_overlap(room(0, 0, 4, 4), room(4, 4, 2, 2))

    def test_negative_coordinates(self):
        self.assert_overlap(
            room(-5, -5, 4, 4), room(-3, -3, 4, 4), x=-3, y=-3, width=2, length=2
        )

    def test_decimal_coordinates(self):
        self.assert_overlap(
            room(0.25, 0.5, 2.5, 1.75),
            room(2.0, 1.0, 3.0, 3.0),
            x=2.0,
            y=1.0,
            width=0.75,
            length=1.25,
        )

    def test_floating_point_boundary_counts_as_touching(self):
        # 0.1 + 0.2 is 0.30000000000000004 in binary floating point
        self.assert_no_overlap(room(0.1, 0, 0.2, 1), room(0.3, 0, 1, 1))

    def test_tiny_real_overlap_is_still_found(self):
        # 1 mm overlap is far above EPSILON
        self.assert_overlap(
            room(0, 0, 2.001, 2), room(2, 0, 2, 2), x=2, y=0, width=0.001, length=2
        )


class TestFloorClashes(unittest.TestCase):
    def test_empty_and_single_room_floors(self):
        self.assertEqual(geo.find_floor_clashes(floor_of()), [])
        self.assertEqual(geo.find_floor_clashes(floor_of(room(0, 0, 2, 2))), [])

    def test_clash_result_fields(self):
        floor = floor_of(
            room(0, 0, 6, 4, "F0-S001", "Office A"),
            room(4, 2, 4, 3, "F0-S002", "Storage B"),
        )
        self.assertEqual(
            geo.find_floor_clashes(floor),
            [
                {
                    "level": 0,
                    "space_a": "F0-S001",
                    "space_b": "F0-S002",
                    "name_a": "Office A",
                    "name_b": "Storage B",
                    "x": 4,
                    "y": 2,
                    "width": 2,
                    "length": 2,
                    "area": 4,
                }
            ],
        )

    def test_multiple_simultaneous_clashes(self):
        # Three identical rooms: every pair clashes -> 3 clashes
        floor = floor_of(
            room(0, 0, 2, 2, "A"), room(0, 0, 2, 2, "B"), room(0, 0, 2, 2, "C")
        )
        clashes = geo.find_floor_clashes(floor)
        pairs = [(c["space_a"], c["space_b"]) for c in clashes]
        self.assertEqual(pairs, [("A", "B"), ("A", "C"), ("B", "C")])
        self.assertEqual(geo.clashing_space_ids(clashes), {"A", "B", "C"})

    def test_same_coordinates_on_different_floors_do_not_clash(self):
        building = bld.create_building("Tower")
        for level in range(2):
            bld.add_floor(building)
            bld.add_space(building, level, "Office", "office", 5, 5, 0, 0)
        self.assertEqual(geo.find_clashes(building), [])

    def test_clashes_reported_per_floor(self):
        building = bld.create_building("Two clashes")
        for level in range(2):
            bld.add_floor(building)
            bld.add_space(building, level, "A", "office", 4, 4, 0, 0)
            bld.add_space(building, level, "B", "office", 4, 4, 2, 2)
        clashes = geo.find_clashes(building)
        self.assertEqual([c["level"] for c in clashes], [0, 1])
        self.assertEqual([c["area"] for c in clashes], [4.0, 4.0])


class TestSuggestResolution(unittest.TestCase):
    def test_reference_scenario_moves_storage_right(self):
        office_a = room(0, 0, 6, 4)
        storage_b = room(4, 2, 4, 3)
        self.assertEqual(geo.suggest_resolution(office_a, storage_b), {"x": 6, "y": 2})

    def test_suggestion_always_removes_the_overlap(self):
        a = room(0, 0, 10, 10)
        for b in [
            room(9, 3, 4, 2),
            room(-3, 3, 4, 2),
            room(3, 9, 2, 4),
            room(3, -3, 2, 4),
            room(4, 4, 1, 1),
        ]:
            with self.subTest(b=b):
                moved = dict(b, **geo.suggest_resolution(a, b))
                self.assertIsNone(geo.calculate_overlap(a, moved))


class TestSummary(unittest.TestCase):
    def test_engineering_centre_statistics(self):
        summary = geo.summarise_building(make_engineering_centre())
        self.assertEqual(summary["floor_count"], 3)
        self.assertEqual(summary["space_count"], 9)
        self.assertEqual(summary["total_area"], 300.0)
        self.assertEqual(summary["area_by_level"], {0: 100.0, 1: 100.0, 2: 100.0})
        self.assertEqual(
            summary["area_by_type"],
            {
                "residential": 100.0,
                "office": 109.0,
                "education": 48.0,
                "toilet": 27.0,
                "storage": 16.0,
            },
        )
        self.assertAlmostEqual(summary["percent_by_type"]["office"], 109 / 3)
        self.assertAlmostEqual(sum(summary["percent_by_type"].values()), 100.0)
        self.assertEqual(
            summary["largest"]["name"], "Office A"
        )  # first 50 m² room found
        self.assertEqual(summary["smallest"]["name"], "Toilet")
        self.assertAlmostEqual(summary["average_area"], 300 / 9)
        self.assertEqual(summary["clash_count"], 0)
        self.assertEqual(summary["overlap_area"], 0)

    def test_summary_counts_overlap_separately(self):
        building = bld.create_building("Clash")
        bld.add_floor(building)
        bld.add_space(building, 0, "Office A", "office", 6, 4, 0, 0)
        bld.add_space(building, 0, "Storage B", "storage", 4, 3, 4, 2)
        summary = geo.summarise_building(building)
        self.assertEqual(summary["total_area"], 36.0)  # summed, double-counts 4 m²
        self.assertEqual(summary["clash_count"], 1)
        self.assertEqual(summary["overlap_area"], 4.0)

    def test_building_without_spaces(self):
        building = bld.create_building("Empty")
        bld.add_floor(building)
        summary = geo.summarise_building(building)
        self.assertEqual(summary["space_count"], 0)
        self.assertIsNone(summary["largest"])
        self.assertEqual(summary["average_area"], 0.0)
        self.assertEqual(summary["percent_by_type"]["office"], 0.0)


if __name__ == "__main__":
    unittest.main()
