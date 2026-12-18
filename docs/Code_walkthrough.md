# EN1711 Computing Project — Code Walkthrough

## Phase 1: `building.py` and `geometry.py`

### What a building looks like in memory

```python
{
    "schema_version": 1,
    "name": "Engineering Centre",
    "floors": [
        {
            "level": 0,
            "name": "Ground floor",
            "spaces": [
                {
                    "id": "F0-S001",
                    "name": "Reception",
                    "type": "office",
                    "width": 6.0,
                    "length": 4.0,
                    "x": 0.0,
                    "y": 0.0,
                },
            ],
        },
    ],
}
```

Simple version: a building is a dictionary holding a list of floors, and each floor holds a list of rooms.
Precise version: nested `dict`/`list` structures that match JSON exactly, so saving is one `json.dump` and loading one `json.load` plus validation. Area, room count and clashes are never stored. They are worked out when needed, so they can never go out of date.

### Functions and how data moves

| Function | Input → output | Key idea |
|---|---|---|
| `create_building(name)` | str → building dict | validates the name first |
| `add_floor(building, name=None)` | building → new floor | level = highest level + 1, so levels never repeat |
| `add_space(building, level, name, type, w, l, x, y)` | → new space | finds the floor, calls `build_space`, appends |
| `build_space(id, ...)` | values → validated space dict | the **one** place that cleans and checks space values; used by add and edit |
| `edit_space(building, id, changes)` | changes dict → updated space | copy → merge → validate → write. A failed edit writes nothing |
| `remove_space(building, id)` | → removed space | `list.remove` on the floor's list |
| `get_floor`, `find_space` | lookups | plain `for` loops, return `None` if not found |
| `next_space_id(floor)` | floor → `"F0-S004"` | highest number on the floor + 1; `:03d` pads with zeros |
| `parse_number(text, field)` | `"4.5"` → `4.5` | used by every form field in the UI |
| `validate_space_fields(...)` | values → list of messages | empty list means valid |
| `validate_building(data)` | anything from a file → list of messages | never crashes on odd shapes; checks schema, names, levels, IDs, every space |

Data flow for "add a room" (Phase 5 UI):

```text
text boxes ──parse_number──► floats ──add_space──► build_space ──validate_space_fields──►
   errors? ── yes ──► ValueError(messages) ──► UI shows them, building unchanged
            └─ no ──► new dict appended to floor["spaces"]
```

### Python concepts used

1. **Returning a list of errors instead of stopping at the first one** — the user sees all problems at once.
   ```python
   errors = []
   if width <= 0:
       errors.append("Width must be greater than 0.")
   return errors  # [] means valid
   ```
2. **Raising `ValueError` with a message** — callers decide how to show it.
   ```python
   if errors:
       raise ValueError("\n".join(errors))
   ```
3. **Two traps in numbers:** `float("nan")` works, and `True` counts as an `int`.
   ```python
   isinstance(True, int)  # True!
   math.isfinite(float("inf"))  # False
   ```
4. **Validate a copy, then write** (`edit_space`):
   ```python
   merged = dict(space)  # copy
   merged.update(changes)  # apply changes to the copy only
   checked = build_space(...)  # raises if invalid -> original untouched
   space.update(checked)
   ```
5. **f-string formatting:** `f"F{level}-S{number:03d}"` gives `F0-S007`.

### Edge cases handled

| Input | Result |
|---|---|
| `""`, `"   "` name | "… is required." |
| width `0` or `-2` | "Width must be greater than 0." |
| `"nan"`, `"inf"` typed | "… must be a finite number." |
| `"5m"`, `"abc"` | "… must be a number, e.g. 4.5." |
| `true` as width in a file | rejected (bool check) |
| 400-digit integer in a file | rejected (`OverflowError` caught) |
| type `"Office"` | accepted, stored as `"office"` |
| delete F0-S002 of three, then add | new ID is F0-S004 (no duplicates) |
| negative x / y | valid |

### Exercises

1. Without looking, write `calculate_area(space)` and `next_space_id(floor)`. Test them on `{"level": 2, "spaces": [{"id": "F2-S005"}]}` (answer: `F2-S006`).
2. Write `is_finite_number(value)` so that `5`, `2.5`, `-3` pass and `True`, `"5"`, `float("nan")` fail.
3. Build the first floor of the Engineering Centre with `create_building`, `add_floor` and three `add_space` calls, then check that the areas add up to 100 m².

### Comprehension questions

1. Why is the room count not stored in the file?
2. What would go wrong in `edit_space` if we wrote each change straight into `space` and then validated?
3. Why does `next_space_id` use the highest number instead of `len(spaces) + 1`?
4. Why must `is_finite_number` check `bool` before `int`?
5. Why does `validate_building` return a list instead of raising on the first problem?

## Phase 2: `storage.py` — saving and loading

### How data moves

```text
save_building(building, path)
  validate_building(building)      → refuse to write a broken file
  json.dump(..., allow_nan=False)  → into a temp file in the same folder (mkstemp)
  os.replace(temp, path)           → swaps the files in one step

load_building(path)
  read text → json.loads           → JSONDecodeError becomes "not valid JSON (line, column)"
  validate_building(data)          → every problem, shown as bullets (at most 8)
  clean_copy(data)                 → known fields only, numbers as floats, floors sorted
```

### Python concepts used

- `tempfile.mkstemp` + `os.replace`: if the program crashes halfway through writing, only the temp file is broken and the old save survives. `os.replace` is atomic on the same disk, which is why the temp file goes in the same folder.
- `try / finally` removes the temp file when writing fails.
- `json.JSONDecodeError` is a subclass of `ValueError`, so the UI only needs to catch `(OSError, ValueError)`.
- `allow_nan=False`: Python's json would otherwise write `NaN`, which is not valid JSON.

### Edge cases handled

missing file, a folder instead of a file, empty file, corrupt JSON, a list instead of an object, wrong schema version, NaN, duplicate IDs, a disk error during save (old file kept, no temp file left behind).

### Exercises

1. Open `examples/invalid_building.json`, predict the five messages, then load it in Python and compare.
2. Comment out `os.replace` and use `open(path, "w")` directly. Which test fails, and why does it matter?
3. Add a field `"colour"` to one space in a copy of an example. Does it load? Is it saved back? (Answer: it loads, and `clean_copy` drops it.)

### Comprehension questions

1. Why does the UI swap in the new building only after `load_building` returns?
2. Why validate before saving, when the UI already validated every edit?
3. Why are whole numbers like `6` converted to `6.0` on load?

## Phase 3: `visualisation.py` — the three views

### How data moves

`ui.redraw()` clears the one `Figure`, makes the right kind of `Axes`, and passes it to a draw function together with the building dict. Draw functions never create windows and never change the building.

- `draw_floor_plan`: one `Rectangle` per space (bottom-left `(x, y)`, width, length), coloured from `TYPE_COLOURS`, `gid` = space ID so tests can find it. `set_aspect("equal")` keeps 1 m the same length on both axes. `plan_limits` adds a margin, so negative coordinates just work.
- `draw_clashes`: draws the overlap rectangle from the clash dict, red and hatched `///`, with the area as a boxed label.
- `draw_building_3d`: `cuboid_faces` returns the 6 faces of a box; `Poly3DCollection` draws them; z = level × 3 m (doubled gap when exploded).
- `draw_statistics`: a text panel and two bar charts from `summarise_building`.

### Python / matplotlib concepts used

- The object-oriented matplotlib API (`Figure`, `Axes`) instead of `pyplot`, because pyplot keeps hidden global state and opens its own windows.
- The Agg backend in tests: drawing without a screen.
- List comprehensions for the 8 corners / 6 faces of a cuboid.

### Exercises

1. Change `STOREY_HEIGHT` to 4. Which test fails? Fix the test number and explain why.
2. Make toilets red. Why is that a bad idea? (Clashes are red.)
3. Add the space perimeter to `space_label` for large rooms.

### Comprehension questions

1. What does `set_aspect("equal")` protect against in a floor plan?
2. Why does each Rectangle get a `gid`?
3. Why is the overlap area counted twice in "total area" when rooms clash, and where is that said to the user?

## Phase 4: clash detection and the suggested fix (`geometry.py`)

### How data moves

```text
find_clashes(building) → for each floor → find_floor_clashes(floor)
  for a, b in itertools.combinations(spaces, 2):   # every pair once
      overlap = calculate_overlap(a, b)            # None if they only touch or are apart
      if overlap: record level, both IDs and names, x, y, width, length, area
```

`suggest_resolution(a, b)` works out how far B must move right, left, up or down to just clear A, and returns the smallest move. For Office A (0, 0, 6×4) and Storage B (4, 2, 4×3): right 2 m, left 8 m, up 2 m, down 5 m → tie between right and up, ties go right → B to (6, 2).

### Python concepts used

- `itertools.combinations(spaces, 2)`: n(n−1)/2 pairs, never a room against itself, never the same pair twice.
- `min(moves, key=lambda move: move[0])`: picks the tuple with the smallest distance; `min` keeps the first of equal items, which is how "ties go right" works.
- `EPSILON` on each dimension separately (see Architecture §4).

### Exercises

1. By hand: Classroom (0, 0, 8×6) and Cupboard (1, 1, 2×2). What is the overlap? What does `suggest_resolution` return? Check in Python.
2. Write a test: three rooms that all overlap each other → 3 clashes.
3. The suggestion can push B into a third room. Write a building where that happens. Why is the suggestion still only a suggestion?

### Comprehension questions

1. Why is `0.1 + 0.2` touching `0.3` not a clash?
2. Why compare rooms only within one floor?
3. How many pairs are checked on a floor with 50 rooms? Is that fast enough?

## Phases 5–6: `dialogs.py`, `ui.py`, `main.py`

### How data moves

```text
user action → command method (e.g. apply_changes)
  → building.py function (validates; raises ValueError on bad input)
  → on error: red message, nothing changed
  → on success: self.changed(message) → unsaved = True → refresh()
refresh(): find_clashes → check_selection → refresh_tree → refresh_form
           → refresh_clash_list → redraw → refresh_status (title, status bar, menu states)
```

Because `refresh()` rebuilds everything from `self.building`, no widget ever keeps its own copy of the data.

Selection loop guard: `refresh_tree` re-selects the current tree item, which fires `<<TreeviewSelect>>` again. `on_tree_select` returns early when the selection did not change, so the loop stops.

### Python / Tk concepts used

- Classes, because Tk callbacks need somewhere to keep state between clicks. Everything else is functions.
- `tk.StringVar` / `BooleanVar`: a widget and the code share one value.
- `simpledialog.Dialog`: modal pop-up with OK/Cancel; returning `False` from `validate()` keeps it open.
- `lambda event, command=command: ...` in `bind_keys`: the default argument freezes the current loop value (otherwise every key would run the last command).
- `FigureCanvasTkAgg` puts the matplotlib Figure inside the Tk window; `mpl_connect("button_press_event")` gives plan clicks in metres (`event.xdata`, `event.ydata`).
- `unittest.mock.patch` in the smoke test replaces `messagebox.askyesno` so the test can "press Yes".

### Edge cases handled

cancel in any dialog; invalid typing (all problems listed); a failed open or save leaves the program as it was; unsaved changes on New / Open / Quit / window close; Backspace in text boxes; clicks while zooming; a room fully inside another (smallest room wins); duplicate floor names in the floor picker.

### Exercises

1. Add a "Duplicate Space" item to the Building menu: copy the selected space 1 m to the right. Which building.py function do you reuse?
2. Make the status bar show the selected space's perimeter.
3. Trace on paper what happens, function by function, when you press Apply with width "abc".

### Comprehension questions

1. Why does Resolve only fill in X/Y instead of moving the space?
2. Why does `save_as` return a bool, and who uses it?
3. What would break if `on_tree_select` did not compare with the current selection?
4. Why is there no Edit Space dialog?
