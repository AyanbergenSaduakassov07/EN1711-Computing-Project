# EN1711 Computing Project — Architecture

Status: implemented (Phases 1–6, 2026-11-25). Sections below describe the final code.

## 1. Final technology stack

| Technology | Use | Why |
|---|---|---|
| Python ≥ 3.10 | All code | Dev machine has 3.14.4; code avoids 3.11+ only features so an older demo PC still works |
| tkinter / ttk | Desktop UI | Standard library, Tk 8.6.17 verified working on dev machine |
| matplotlib (only external dependency) | 2D plan, 3D model, area chart, embedded via `FigureCanvasTkAgg` | One library covers all three views; built-in zoom/pan toolbar |
| json, pathlib, os, tempfile | Save / load, atomic write | Standard library |
| itertools.combinations | Unique space pairs for clash detection | One line, exactly n(n−1)/2 pairs |
| math.isfinite | Reject NaN / infinity | `float("nan")` and `json.loads("NaN")` both succeed silently |
| unittest | Automated tests | Specified; no extra install |
| uv | Virtual env + install matplotlib | Already installed; `requirements.txt` kept for plain `pip` users |

Not used: numpy (matplotlib pulls it in, but our code does not need it), pandas, any web stack, databases, classes for the data model.

## 2. Module structure (7 source files)

```text
en1711-computing-project/
├── main.py            # entry point: python main.py
├── building.py        # data model: create/add/edit/remove, IDs, input parsing, validation
├── geometry.py        # area, bounds, overlap, clash detection, building statistics
├── storage.py         # save/load JSON (atomic write, validate before accept)
├── visualisation.py   # draw 2D floor plan, clash overlay, 3D model, statistics onto a given Axes/Figure
├── dialogs.py         # NewBuildingDialog and SpaceForm (tkinter.simpledialog.Dialog)
├── ui.py              # BuildingApp: menus, tree, plot, properties, clash list, files
├── examples/          # engineering_centre.json, residential_building.json,
│                      # building_with_clashes.json, invalid_building.json
├── tests/             # test_building, test_geometry, test_storage, test_visualisation, test_ui_smoke
├── docs/
├── requirements.txt   # matplotlib==3.11.2
├── Readme.md
└── .gitignore
```

Changes from the original proposal:

- `constants.py` dropped: space types live in `building.py`, colours in `visualisation.py` — each constant sits next to the only code that uses it.
- `validation.py` dropped: validation is part of the data model (`building.py`). `storage.py` calls `validate_building()` before accepting a file.
- Analytics goes in `geometry.py` because it needs `calculate_area()` and `find_clashes()`; this keeps `building.py` free of imports from other project modules.
- `ui.py` reached ~780 lines, so the two dialog classes moved to `dialogs.py` (D-16).

### Dependency direction (no cycles)

```text
main.py → ui.py → dialogs.py ──→ building.py
                → storage.py ──→ building.py
                → visualisation.py → geometry.py → building.py
                → geometry.py
```

`building.py` imports nothing from the project. Only `ui.py` and `dialogs.py` import tkinter. Only `visualisation.py` (and `ui.py` for the canvas widget) import matplotlib. Every module except `ui.py` and `dialogs.py` is testable without a window; `ui.py` has a hidden-window smoke test.

## 3. Data model

Plain nested dicts and lists, identical in memory and on disk.

```json
{
  "schema_version": 1,
  "name": "Engineering Centre",
  "floors": [
    {
      "level": 0,
      "name": "Ground floor",
      "spaces": [
        {"id": "F0-S001", "name": "Reception", "type": "office",
         "width": 6.0, "length": 4.0, "x": 0.0, "y": 0.0}
      ]
    }
  ]
}
```

Rules:

| Field | Rule |
|---|---|
| `schema_version` | int, must equal 1 |
| `name` (building) | non-empty string after strip, ≤ 80 chars |
| `floors` | list, ≥ 1 floor; `level` is a unique int; floors kept sorted by level |
| floor `name` | optional string; default generated ("Ground floor", "Level 1", …) |
| `spaces` | list, may be empty |
| `id` | `F{level}-S{nnn}`, unique across the building; assigned by the program, never typed by the user |
| space `name` | non-empty string, ≤ 40 chars |
| `type` | one of `residential`, `office`, `education`, `toilet`, `storage` (stored lowercase, shown title-case) |
| `width`, `length` | finite number > 0 (metres). `bool` rejected (Python treats `True` as `1`) |
| `x`, `y` | finite number, negative allowed (metres) |

Not stored (calculated when needed): area, perimeter, floor count, space count, clashes, statistics.

ID generation: `next_space_id(floor)` = highest existing number on that floor + 1. Levels never change after creation, so IDs stay unique through edit, delete, load and add. Deleting the last space and adding a new one may reuse its number; this is harmless because nothing stores IDs outside the building dict.

## 4. Coordinate convention

- Cartesian, metres. `(x, y)` = **bottom-left corner** of an axis-aligned rectangle.
- left = x, right = x + width, bottom = y, top = y + length.
- area = width × length, perimeter = 2 × (width + length).
- Width runs along X, length along Y.
- 3D: z = level × 3.0 m (`STOREY_HEIGHT` in visualisation.py, a documented modelling assumption, not building data).

### Clash rule and tolerance

```text
overlap_width  = min(right_a, right_b) − max(left_a, left_b)
overlap_length = min(top_a, top_b)     − max(bottom_a, bottom_b)
clash  ⇔  overlap_width > EPSILON  and  overlap_length > EPSILON     (EPSILON = 1e-9 m)
```

- Tolerance is applied to each **dimension**, not to area. Two rooms touching at x = 0.3 where one edge is stored as `0.1 + 0.2 = 0.30000000000000004` give an overlap of 4e-17 m, below EPSILON, so they correctly count as touching.
- Shared edge → one dimension is 0 → no clash. Shared corner → both 0 → no clash.
- 1e-9 m is far below any real drawing precision (1 mm = 1e-3 m), so no genuine overlap is ever hidden.
- Clashes are only computed between spaces of the **same floor**; floors are never compared.

## 5. Function interfaces

Signatures are the contract for implementation. Errors: validation functions **return a list of messages** (empty = valid) so the UI can show all problems at once; mutating functions **raise `ValueError`** with those messages joined. No custom exception classes.

### building.py

| Function | Returns | Notes |
|---|---|---|
| `SPACE_TYPES` | tuple of 5 str | the five mandatory classifications |
| `create_building(name)` | building dict, no floors | validates name |
| `rename_building(building, name)` | `None` | validates name |
| `add_floor(building, name=None)` | new floor dict | level = highest + 1 (0 for first) |
| `add_space(building, level, name, space_type, width, length, x, y)` | new space dict | validates, assigns ID |
| `edit_space(building, space_id, changes)` | updated space | `changes` is a dict of fields; validates the merged result **before** applying, so a failed edit changes nothing; `id` cannot change |
| `remove_space(building, space_id)` | removed space | `ValueError` if unknown |
| `get_floor(building, level)` | floor or `None` | |
| `find_space(building, space_id)` | `(floor, space)` or `(None, None)` | |
| `next_space_id(floor)` | str | |
| `floor_label(floor)` | str | floor name or "Ground floor"/"Level n" |
| `parse_number(text, field)` | float | `ValueError` on empty, non-numeric, NaN, inf; used by every UI input |
| `parse_space_form(texts)` | dict of checked values | parses the six form strings; `ValueError` lists every problem at once |
| `parse_floor_count(text)` / `parse_space_counts(text, floor_count)` | int / list[int] | wizard input: 1–20 floors; "4" or "4, 3, 0" spaces (0–50 each) |
| `validate_space_fields(name, space_type, width, length, x, y)` | list[str] | shared by add, edit, load |
| `validate_building(data)` | list[str] | full structure check for loaded files: types, schema version, duplicate levels/IDs, every space |

### geometry.py

| Function | Returns |
|---|---|
| `EPSILON` | `1e-9` |
| `calculate_area(space)` / `calculate_perimeter(space)` | float |
| `get_bounds(space)` | `(left, bottom, right, top)` |
| `calculate_overlap(a, b)` | `None` or `{"x", "y", "width", "length", "area"}` (intersection rectangle) |
| `find_floor_clashes(floor)` | list of clash dicts: `level, space_a, space_b, name_a, name_b, x, y, width, length, area` |
| `find_clashes(building)` | all clashes, floor by floor |
| `clashing_space_ids(clashes)` | set of space IDs involved in any clash (tree colouring) |
| `suggest_resolution(a, b)` | `{"x", "y"}`: the smallest move of b (right, left, up or down) that clears a; ties go right |
| `summarise_building(building)` | dict: floor/space counts, summed area, area per floor, area and % per type, largest/smallest/average space, clash count, total pairwise overlap area |

`summarise_building` reports **summed room area** and labels it as such. It does not claim a footprint or net floor area. Computing true occupied area (rectangle union) is out of scope; when clashes exist the UI shows "summed area may double-count overlapping regions".

### storage.py

| Function | Returns / raises |
|---|---|
| `save_building(building, path)` | `None`. Writes to a temp file in the same folder, then `os.replace` (a crash mid-save never corrupts the old file). `json.dump(..., indent=2, allow_nan=False)` |
| `load_building(path)` | new building dict. Raises `OSError` (missing, permission) or `ValueError` (bad JSON — `json.JSONDecodeError` is a `ValueError` subclass — or failed `validate_building`). Converts int dimensions to float. |

The UI only replaces its current building after `load_building` returns, so a failed load never touches the open design.

### visualisation.py

Every draw function takes a matplotlib `Axes` and draws onto it; it never creates windows. The UI owns one `Figure`; tests use a `Figure` with the Agg backend and inspect `ax.patches`.

| Function | Purpose |
|---|---|
| `TYPE_COLOURS`, `CLASH_COLOUR`, `STOREY_HEIGHT` | palette, 3 m storey assumption |
| `plan_limits(spaces)` | axis limits with a margin; 0–10 m for an empty floor |
| `draw_floor_plan(ax, building, level, clashes=(), selected_id=None)` | rectangles, labels, legend, axes in m, equal aspect, auto limits with margin, title "Building — Floor" |
| `draw_clashes(ax, clashes)` | red hatched semi-transparent intersection rectangles + area label |
| `space_label(space, plan_span)` | "Name\nID\narea" for large rooms, ID only for small ones (full name always in properties panel) |
| `cuboid_faces(space, z_bottom, height)` | 6 faces as lists of (x, y, z) corners — pure, unit-tested |
| `draw_building_3d(ax, building, exploded=False, only_level=None)` | `Poly3DCollection` boxes per space, equal box aspect, a label per storey; exploded adds a gap between floors; only_level draws one floor at its real height |
| `draw_statistics(fig, building, summary)` | three panels: summary text, area by type, area by floor |
| `summary_text(building, summary)` | the text panel, with a double-count note when clashes exist |

### ui.py

Classes only where Tk needs persistent widget state and callbacks:

- `ui.BuildingApp` — holds `building`, `file_path`, `unsaved`, `selected_level`, `selected_space_id`, `selected_clash`, `clashes`, and Tk variables for the view, the exploded switch, the status bar and the properties form. `refresh()` recomputes clashes and rebuilds tree, form, clash list, plot and status from the building dict (single source of truth); `changed(message)` marks unsaved work and calls it. Commands: new building + wizard, open/`load_path`, save/save as/`save_to`, export PNG, add floor, add/apply/delete space, rename, run clash check, resolve clash, quit.
- `dialogs.NewBuildingDialog` — name, floor count, spaces per floor; result `(name, counts)`.
- `dialogs.SpaceForm` — used by the wizard and Add Space (with a floor picker). Validates with `parse_space_form`; errors in red; result is a dict or `None` on cancel.

Editing an existing space happens in the properties panel, not a dialog, so the plan stays visible while you change numbers.

## 6. UI structure

```text
┌ File  Building  View  Analysis  Help ─────────────────────────────────────┐
├──────────────┬─────────────────────────────────────┬─────────────────────┤
│ Project tree │ [Plan] [3D] [Statistics]  ← tabs    │ Properties          │
│ ▾ Eng Centre │                                     │ ID      F0-S001     │
│  ▾ Ground    │      embedded matplotlib canvas     │ Name    [Reception] │
│     Reception│                                     │ Type    [Office ▾]  │
│     Storage  │                                     │ Width   [6.0] m     │
│  ▸ Level 1   │                                     │ ...     Area 24 m²  │
│  ▸ Level 2   │      matplotlib toolbar (zoom/pan)  │ Clash   None        │
│              │                                     │ [Apply] [Delete]    │
│              │                                     ├─────────────────────┤
│              │                                     │ Clashes (2)         │
│              │                                     │ F0-S001×F0-S002 4m² │
├──────────────┴─────────────────────────────────────┴─────────────────────┤
│ Engineering Centre — Ground floor │ 4 spaces │ 0 clashes │ ● unsaved      │
└──────────────────────────────────────────────────────────────────────────┘
```

- The view switch is a row of radio buttons above the plot (also in the View menu), not notebook tabs: one Figure is reused for all three views.
- Empty state (no building): canvas shows "No building open. File → New Building (Cmd/Ctrl+N) or File → Open (Cmd/Ctrl+O)"; building-only menu items disabled.
- Selecting a floor in the tree → plan of that floor. Selecting a space → its floor plan, space outlined thick, properties filled.
- Selecting a clash row → jump to its floor, select the second space (space B) and say the overlap in the status bar. "Resolve Selected Clash" fills X/Y with `suggest_resolution`; the user checks and presses Apply.
- Clicking the plan selects the smallest space under the cursor (so a cupboard inside a classroom can be picked); clicks while zoom/pan is active are ignored.
- Clash check runs automatically after every change (it is instant for these sizes); the Analysis menu item also triggers it explicitly for the demo.
- Window title shows `*` when unsaved. Close / New / Open ask Save / Don't save / Cancel.
- Keyboard shortcuts (Cmd on macOS, Ctrl elsewhere): N new, O open, S save, Shift+S save as, E export, D add space, K clash check, Q quit. Delete/Backspace removes the selected space (with confirmation) unless the cursor is in a text box.
- Palette: residential green, office blue, education amber, toilet slate, storage purple, clash red; muted fills (alpha ≈ 0.55), dark edges.

No terminal fallback (see Decisions D-04).
