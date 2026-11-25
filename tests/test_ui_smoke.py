"""Drive the real main window without showing it. Skipped where Tk cannot start (no display)."""

import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest import mock

from tests.test_storage import EXAMPLES
from ui import SpatialStudioApp


class TestMainWindow(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"Tk not available: {error}")
        self.root.withdraw()
        self.app = SpatialStudioApp(self.root)
        self.addCleanup(self.root.destroy)

    def test_starts_empty_with_building_menus_disabled(self):
        self.assertIsNone(self.app.building)
        self.assertEqual(self.app.tree.get_children(), ())
        menu, label = self.app.needs_building[0]
        self.assertEqual(str(menu.entrycget(label, "state")), "disabled")

    def test_bad_file_keeps_current_building(self):
        self.assertTrue(self.app.load_path(EXAMPLES / "engineering_centre.json"))
        with mock.patch("ui.messagebox.showerror") as shown:
            self.assertFalse(self.app.load_path(EXAMPLES / "invalid_building.json"))
        shown.assert_called_once()
        self.assertEqual(self.app.building["name"], "Engineering Centre")

    def test_reference_clash_found_and_resolved(self):
        self.app.load_path(EXAMPLES / "building_with_clashes.json")
        # Office A / Storage B, and the cupboard inside the classroom (the toilet only touches)
        self.assertEqual(len(self.app.clashes), 2)
        self.assertEqual(len(self.app.clash_list.get_children()), 2)

        # Pick the Office A / Storage B clash and accept the suggested move
        self.app.clash_list.selection_set("0")
        self.app.on_clash_select()
        self.assertEqual(self.app.selected_space_id, "F0-S002")
        self.app.resolve_clash()
        self.assertEqual(self.app.form_vars["x"].get(), "6")
        self.app.apply_changes()

        self.assertEqual(len(self.app.clashes), 1)
        self.assertTrue(self.app.unsaved)
        self.assertTrue(self.root.title().endswith("*"))

    def test_invalid_edit_shows_error_and_changes_nothing(self):
        self.app.load_path(EXAMPLES / "engineering_centre.json")
        self.app.selected_space_id = "F0-S001"
        self.app.refresh()
        self.app.form_vars["width"].set("-4")
        self.app.apply_changes()
        self.assertIn("greater than 0", self.app.form_error.get())
        self.assertEqual(self.app.building["floors"][0]["spaces"][0]["width"], 6.0)
        self.assertFalse(self.app.unsaved)

    def test_edit_space_dialog_applies_form_result(self):
        self.app.load_path(EXAMPLES / "engineering_centre.json")
        self.app.selected_space_id = "F0-S001"
        result = {
            "name": "Lobby",
            "type": "office",
            "width": 5.0,
            "length": 4.0,
            "x": 0.0,
            "y": 0.0,
        }
        fake_form = mock.Mock(result=result)
        with mock.patch("ui.SpaceForm", return_value=fake_form):
            self.app.edit_space_dialog()
        space = self.app.building["floors"][0]["spaces"][0]
        self.assertEqual((space["name"], space["width"]), ("Lobby", 5.0))
        self.assertTrue(self.app.unsaved)

    def test_view_clash_results_selects_first_clash(self):
        self.app.load_path(EXAMPLES / "building_with_clashes.json")
        self.app.view.set("stats")
        self.app.view_clash_results()
        self.assertEqual(self.app.selected_clash, 0)
        self.assertEqual(self.app.view.get(), "plan")
        self.assertEqual(self.app.clash_list.selection(), ("0",))

    def test_every_view_draws(self):
        self.app.load_path(EXAMPLES / "engineering_centre.json")
        for view in ["3d", "stats", "plan"]:
            self.app.view.set(view)
            self.app.redraw()
        self.app.exploded.set(True)
        self.app.one_floor_3d.set(True)
        self.app.view.set("3d")
        self.app.redraw()
        self.assertEqual(len(self.app.figure.axes), 1)

    def test_add_floor_delete_and_save(self):
        self.app.load_path(EXAMPLES / "engineering_centre.json")
        self.app.add_floor()
        self.assertEqual(len(self.app.building["floors"]), 4)
        self.app.selected_space_id = "F0-S001"
        with mock.patch("ui.messagebox.askyesno", return_value=True):
            self.app.delete_space()
        self.assertEqual(len(self.app.building["floors"][0]["spaces"]), 3)

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "saved.json"
            self.assertTrue(self.app.save_to(path))
            self.assertTrue(path.exists())
        self.assertFalse(self.app.unsaved)


if __name__ == "__main__":
    unittest.main()
