import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import building as bld
from storage import load_building, save_building
from tests.test_building import make_engineering_centre

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


class StorageTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp_dir.name)
        self.addCleanup(self.temp_dir.cleanup)

    def write_text(self, text):
        path = self.folder / "building.json"
        path.write_text(text, encoding="utf-8")
        return path


class TestSaveAndLoad(StorageTestCase):
    def test_round_trip_gives_identical_building(self):
        original = make_engineering_centre()
        path = self.folder / "centre.json"
        save_building(original, path)
        self.assertEqual(load_building(path), original)

    def test_saved_file_is_indented_json(self):
        path = self.folder / "centre.json"
        save_building(make_engineering_centre(), path)
        text = path.read_text(encoding="utf-8")
        self.assertIn('\n  "name": "Engineering Centre"', text)
        self.assertEqual(json.loads(text)["schema_version"], 1)

    def test_whole_numbers_load_as_floats_and_floors_are_sorted(self):
        data = make_engineering_centre()
        data["floors"].reverse()
        data["floors"][0]["spaces"][0]["width"] = 5
        path = self.write_text(json.dumps(data))
        loaded = load_building(path)
        self.assertEqual([f["level"] for f in loaded["floors"]], [0, 1, 2])
        self.assertIsInstance(loaded["floors"][2]["spaces"][0]["width"], float)

    def test_missing_floor_name_gets_default(self):
        data = make_engineering_centre()
        del data["floors"][1]["name"]
        loaded = load_building(self.write_text(json.dumps(data)))
        self.assertEqual(loaded["floors"][1]["name"], "Level 1")

    def test_save_replaces_existing_file(self):
        path = self.folder / "centre.json"
        save_building(make_engineering_centre(), path)
        changed = make_engineering_centre()
        changed["name"] = "Renamed"
        save_building(changed, path)
        self.assertEqual(load_building(path)["name"], "Renamed")
        self.assertEqual(list(self.folder.glob("*.tmp")), [])


class TestSaveErrors(StorageTestCase):
    def test_invalid_building_is_not_saved(self):
        data = make_engineering_centre()
        data["floors"][0]["spaces"][0]["width"] = float("nan")
        path = self.folder / "bad.json"
        with self.assertRaises(ValueError):
            save_building(data, path)
        self.assertFalse(path.exists())

    def test_failed_write_keeps_old_file(self):
        path = self.folder / "centre.json"
        save_building(make_engineering_centre(), path)
        before = path.read_text(encoding="utf-8")
        changed = make_engineering_centre()
        changed["name"] = "Changed"
        # Simulate the disk failing at the final step
        disk_failure = mock.patch(
            "storage.os.replace", side_effect=OSError("disk full")
        )
        with disk_failure, self.assertRaises(OSError):
            save_building(changed, path)
        self.assertEqual(path.read_text(encoding="utf-8"), before)
        self.assertEqual(list(self.folder.glob("*.tmp")), [])

    def test_missing_folder(self):
        with self.assertRaises(OSError):
            save_building(make_engineering_centre(), self.folder / "nope" / "b.json")


class TestLoadErrors(StorageTestCase):
    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            load_building(self.folder / "missing.json")

    def test_folder_instead_of_file(self):
        with self.assertRaises(OSError):
            load_building(self.folder)

    def test_corrupted_json(self):
        path = self.write_text('{"name": "Broken", "floors": [')
        with self.assertRaises(ValueError) as caught:
            load_building(path)
        self.assertIn("not valid JSON", str(caught.exception))

    def test_empty_file(self):
        with self.assertRaises(ValueError):
            load_building(self.write_text(""))

    def test_wrong_structure(self):
        for text in ["[1, 2, 3]", '"hello"', '{"schema_version": 1}', "null"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                load_building(self.write_text(text))

    def test_unsupported_schema_version(self):
        data = make_engineering_centre()
        data["schema_version"] = 99
        with self.assertRaises(ValueError) as caught:
            load_building(self.write_text(json.dumps(data)))
        self.assertIn("schema version", str(caught.exception))

    def test_nan_in_file_is_rejected(self):
        text = json.dumps(make_engineering_centre()).replace(
            '"width": 6.0', '"width": NaN', 1
        )
        with self.assertRaises(ValueError):
            load_building(self.write_text(text))

    def test_failed_load_leaves_current_building_alone(self):
        current = make_engineering_centre()
        snapshot = json.dumps(current)
        try:
            current = load_building(self.write_text("{broken"))
        except ValueError:
            pass
        self.assertEqual(json.dumps(current), snapshot)


class TestExampleFiles(unittest.TestCase):
    def test_engineering_centre_matches_reference(self):
        self.assertEqual(
            load_building(EXAMPLES / "engineering_centre.json"),
            make_engineering_centre(),
        )

    def test_other_valid_examples_load(self):
        for name in ["residential_building.json", "building_with_clashes.json"]:
            with self.subTest(name=name):
                building = load_building(EXAMPLES / name)
                self.assertEqual(bld.validate_building(building), [])

    def test_invalid_example_is_rejected_with_reasons(self):
        with self.assertRaises(ValueError) as caught:
            load_building(EXAMPLES / "invalid_building.json")
        message = str(caught.exception)
        for expected in [
            "Building name",
            "greater than 0",
            "Type",
            "finite",
            "Duplicate",
        ]:
            self.assertIn(expected, message)


if __name__ == "__main__":
    unittest.main()
