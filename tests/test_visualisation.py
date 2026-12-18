import unittest

import matplotlib

matplotlib.use("Agg")  # draw without opening a window

from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

import building as bld
import visualisation as vis
from geometry import find_clashes, summarise_building
from tests.test_building import make_engineering_centre


def rectangles(ax):
    return [p for p in ax.patches if isinstance(p, Rectangle)]


def clash_building():
    building = bld.create_building("Clash")
    bld.add_floor(building)
    bld.add_space(building, 0, "Office A", "office", 6, 4, 0, 0)
    bld.add_space(building, 0, "Storage B", "storage", 4, 3, 4, 2)
    return building


class TestFloorPlan(unittest.TestCase):
    def test_one_rectangle_per_space_with_type_colour(self):
        ax = Figure().add_subplot()
        vis.draw_floor_plan(ax, make_engineering_centre(), 0)
        rooms = {p.get_gid(): p for p in rectangles(ax)}
        self.assertEqual(set(rooms), {"F0-S001", "F0-S002", "F0-S003", "F0-S004"})
        self.assertEqual(
            matplotlib.colors.to_hex(rooms["F0-S003"].get_facecolor()),
            vis.TYPE_COLOURS["education"].lower(),
        )

    def test_axes_titles_and_legend(self):
        ax = Figure().add_subplot()
        vis.draw_floor_plan(ax, make_engineering_centre(), 1)
        self.assertEqual(ax.get_xlabel(), "X (m)")
        self.assertEqual(ax.get_ylabel(), "Y (m)")
        self.assertEqual(ax.get_title(), "Engineering Centre — Level 1")
        self.assertEqual(ax.get_aspect(), 1.0)
        labels = [t.get_text() for t in ax.get_legend().get_texts()]
        self.assertEqual(
            labels, ["Residential", "Office", "Education", "Toilet", "Storage"]
        )

    def test_limits_include_negative_coordinates(self):
        building = bld.create_building("Neg")
        bld.add_floor(building)
        bld.add_space(building, 0, "A", "office", 4, 4, -10, -6)
        ax = Figure().add_subplot()
        vis.draw_floor_plan(ax, building, 0)
        x_min, _ = ax.get_xlim()
        y_min, _ = ax.get_ylim()
        self.assertLess(x_min, -10)
        self.assertLess(y_min, -6)

    def test_empty_floor_shows_message(self):
        building = bld.create_building("Empty")
        bld.add_floor(building)
        ax = Figure().add_subplot()
        vis.draw_floor_plan(ax, building, 0)
        texts = " ".join(t.get_text() for t in ax.texts)
        self.assertIn("No spaces", texts)

    def test_clash_overlay_drawn(self):
        building = clash_building()
        ax = Figure().add_subplot()
        vis.draw_floor_plan(ax, building, 0, clashes=find_clashes(building))
        overlays = [p for p in rectangles(ax) if p.get_gid().startswith("clash:")]
        self.assertEqual(len(overlays), 1)
        self.assertEqual(overlays[0].get_xy(), (4.0, 2.0))
        self.assertIn("4.00 m²", [t.get_text() for t in ax.texts])

    def test_selected_space_has_thick_edge(self):
        ax = Figure().add_subplot()
        vis.draw_floor_plan(ax, make_engineering_centre(), 0, selected_id="F0-S002")
        widths = {p.get_gid(): p.get_linewidth() for p in rectangles(ax)}
        self.assertGreater(widths["F0-S002"], widths["F0-S001"])

    def test_small_rooms_get_short_label(self):
        big = {"id": "F0-S001", "name": "Hall", "width": 10, "length": 10}
        tiny = {"id": "F0-S002", "name": "Cupboard", "width": 0.5, "length": 0.5}
        self.assertIn("Hall", vis.space_label(big, 20))
        self.assertEqual(vis.space_label(tiny, 20), "F0-S002")


class TestOtherViews(unittest.TestCase):
    def test_cuboid_has_six_faces_at_right_height(self):
        space = {"x": 1, "y": 2, "width": 3, "length": 4}
        faces = vis.cuboid_faces(space, z=3, height=3)
        self.assertEqual(len(faces), 6)
        heights = {corner[2] for face in faces for corner in face}
        self.assertEqual(heights, {3, 6})

    def test_3d_view_draws_every_space(self):
        ax = Figure().add_subplot(projection="3d")
        vis.draw_building_3d(ax, make_engineering_centre())
        self.assertEqual(len(ax.collections), 9)
        self.assertEqual(ax.get_zlim(), (0.0, 9.0))

    def test_exploded_3d_view_is_taller(self):
        ax = Figure().add_subplot(projection="3d")
        vis.draw_building_3d(ax, make_engineering_centre(), exploded=True)
        self.assertEqual(ax.get_zlim(), (0.0, 15.0))

    def test_3d_single_floor_keeps_real_height(self):
        ax = Figure().add_subplot(projection="3d")
        vis.draw_building_3d(ax, make_engineering_centre(), only_level=1)
        # Level 1 has 3 spaces; the full building height stays so its position is real
        self.assertEqual(len(ax.collections), 3)
        self.assertEqual(ax.get_zlim(), (0.0, 9.0))
        self.assertEqual(len(ax.texts), 1)  # only that floor's label

    def test_3d_labels_every_floor(self):
        ax = Figure().add_subplot(projection="3d")
        vis.draw_building_3d(ax, make_engineering_centre())
        self.assertEqual(len(ax.texts), 3)

    def test_statistics_view(self):
        building = make_engineering_centre()
        fig = Figure()
        vis.draw_statistics(fig, building, summarise_building(building))
        self.assertEqual(len(fig.axes), 3)
        # Horizontal bars, so the area is the bar width
        type_bars = [p.get_width() for p in fig.axes[1].patches]
        self.assertEqual(type_bars, [100.0, 109.0, 48.0, 27.0, 16.0])

    def test_summary_text_mentions_overlap_when_clashing(self):
        building = clash_building()
        text = vis.summary_text(building, summarise_building(building))
        self.assertIn("Clashes: 1", text)
        self.assertIn("Overlap (sum of clash pairs): 4.00 m²", text)

    def test_png_export(self):
        import tempfile
        from pathlib import Path

        fig = Figure()
        vis.draw_floor_plan(fig.add_subplot(), make_engineering_centre(), 0)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "plan.png"
            fig.savefig(path, dpi=100)
            self.assertEqual(path.read_bytes()[:4], b"\x89PNG")


if __name__ == "__main__":
    unittest.main()
