# EN1711 Computing Project — Test Results

Only tests that were actually run are recorded here.

## Phase 1 — Foundation (2026-11-25)

Command: `.venv/bin/python -m unittest -v` (Python 3.14.4, macOS)

Result: **30 tests, 30 passed, 0 failed** (0.001 s).

| Test class | Tests | Covers |
|---|---:|---|
| TestCreateBuilding | 3 | name stored stripped, empty / too-long name rejected |
| TestFloors | 3 | levels 0, 1, 2; floor labels; get_floor |
| TestAddSpace | 6 | fields + ID, per-floor IDs, all 5 types, case-insensitive type, unknown floor, 10 invalid inputs (empty name, bad type, 0, negative, NaN, ±inf, bool, string) with nothing added |
| TestEditAndRemove | 6 | edit every field, failed edit changes nothing, id/unknown field refused, unknown space, remove, IDs unique after delete + add |
| TestParseNumber | 2 | valid ints/decimals/exponent; empty, text, "5m", nan, inf rejected with field name |
| TestValidateBuilding | 8 | valid file, non-dict, missing/wrong schema/name/floors, duplicate level, duplicate ID, 8 bad space values (incl. 400-digit integer), missing field, empty floor valid |
| TestEngineeringCentre | 2 | 3 floors, 9 spaces, 100 m² per floor; area 24 m², perimeter 20 m |

Bug found and fixed during self-review: a 400-digit integer in a file made `math.isfinite` raise `OverflowError` instead of returning a validation message. Regression case added to `test_bad_space_values`.

Unresolved failures: none.

## Phases 2–7 — Persistence, clashes, views, UI (2026-11-25)

Command: `.venv/bin/python -m unittest -v` (Python 3.14.4, macOS, matplotlib 3.11.2, Tk 8.6.17)

Result: **100 tests, 100 passed, 0 failed** (0.43 s).

After fixes 1–4 (menu items, horizontal bar charts, single-floor 3D, shorter functions): **104 tests, 104 passed, 0 failed** (0.51 s), same command and machine. The clean-environment run below was not repeated.

Clean-environment check: a fresh `uv venv` (Python 3.13.14) with only `pip install -r requirements.txt` also ran **100 / 100 passed**.

Lint: `ruff check .` → no issues. Grep for `print(` and bare `except:` in all project `.py` files → no matches.

| File | Class | Tests | Covers |
|---|---|---:|---|
| test_building | (Phase 1 classes) | 30 | see above |
| test_building | TestParseSpaceForm | 2 | valid form text → floats; every bad field reported at once |
| test_building | TestWizardInput | 4 | floor count 1–20; "4" vs "4, 3, 0"; wrong count / negative / too many; rename |
| test_geometry | TestBasics | 2 | area, perimeter, bounds |
| test_geometry | TestOverlapEdgeCases | 14 | separate (both / x only), horizontal and vertical overlap, reference 4 m² overlap and its fix, identical, contained, shared edge, shared corner, negative and decimal coordinates, float-noise touch, tiny real overlap |
| test_geometry | TestFloorClashes | 5 | empty and one-room floors, every clash field, several clashes at once, same coords on different floors = no clash, clashes per floor |
| test_geometry | TestSuggestResolution | 2 | reference pair → (6, 2); suggestion really clears the clash |
| test_geometry | TestSummary | 3 | Engineering Centre = §18 numbers, overlap area counted separately, building without spaces |
| test_storage | TestSaveAndLoad | 5 | round trip, indent, floats + sorting, default floor name, overwrite |
| test_storage | TestSaveErrors | 3 | invalid building not written, failing `os.replace` keeps old file and leaves no temp file, missing folder |
| test_storage | TestLoadErrors | 8 | missing file, folder, corrupt JSON, empty, wrong structure, schema 99, NaN, failed load keeps current building |
| test_storage | TestExampleFiles | 3 | Engineering Centre matches §18, other valid examples load, invalid example rejected with its reasons |
| test_visualisation | TestFloorPlan | 7 | rectangle size/position/colour, axes/title/legend, negative limits, empty floor, clash overlay at (4, 2) labelled 4.00 m², selected edge, labels |
| test_visualisation | TestOtherViews | 6 | cuboid faces, 3D z-limit 9 m (15 m exploded), statistics bars [100, 109, 48, 27, 16], summary text, PNG export |
| test_ui_smoke | TestMainWindow | 6 | hidden real window: empty start + disabled menus, invalid file keeps building, reference clash select → resolve → x = 6 → Apply → clash gone + title `*`, invalid edit shows red error and changes nothing, all views draw, add floor / delete / save |

### Visual check (done)

The live app was started from a script, and each view was saved from its own Figure and looked at:
- clash example plan: hatched 4.00 m² overlap, selected Storage B outlined
- 3D view
- statistics
- residential plan with negative X

Two problems were found and fixed:
- the clash area label sat on top of the room labels; it now sits in a small boxed tag at the bottom of the overlap
- tilted bar labels ran into each other; they are now right-aligned

A full-window screenshot was not possible, because `screencapture` lacks Screen Recording permission in this terminal.

### Manual checklist (to be ticked by the developer on the demo machine — not yet run)

Dialogs and pop-ups cannot be clicked from the automated tests, so these need a person:

- [ ] File → New Building with "3" floors and "4, 3, 0" spaces; the wizard asks 7 times; Cancel halfway keeps the entered spaces
- [ ] Wizard / Add Space form: type "abc" as width → red message, form stays open
- [ ] File → Open `examples/invalid_building.json` → error listing the problems; current building still shown
- [ ] Edit a space, then File → Open / New / close window → Save / Don't save / Cancel prompt; Cancel keeps everything
- [ ] Save As to a new file, reopen it → same building
- [ ] Click spaces on the plan; zoom with the toolbar; clicks while zooming do not change the selection
- [ ] Delete key on a selected space asks first; Backspace inside a text box only deletes text
- [ ] Export View as PNG for plan, 3D and statistics; open the files
- [ ] Rotate the 3D view with the mouse; Exploded 3D and Selected Floor Only (3D) toggles
- [ ] Building → Edit Selected Space… pop-up; Analysis → View Clash Results
- [ ] Resize the window to its minimum and to 1366 × 768; nothing is cut off
- [ ] Keyboard shortcuts: Cmd/Ctrl + N, O, S, Shift+S, E, D, K

Unresolved failures: none in automated tests.

## Final check (2026-12-18)

Fresh `uv venv` with `pip install -r requirements.txt` (Python 3.13.14, macOS), then `.venv/bin/python -m unittest`: **104 tests, 104 passed, 0 failed**. Every function and class has a docstring.
