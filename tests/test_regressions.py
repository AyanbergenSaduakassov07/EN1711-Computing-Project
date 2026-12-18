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


if __name__ == "__main__":
    unittest.main()
