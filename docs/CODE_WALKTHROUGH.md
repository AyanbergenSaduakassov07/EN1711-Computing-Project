# SpatialStudio — Code Walkthrough

## Phase 1: `building.py` and `geometry.py`

### What a building looks like in memory

```python
{
    "schema_version": 1,
    "name": "Engineering Centre",
    "floors": [
        {"level": 0, "name": "Ground floor", "spaces": [
            {"id": "F0-S001", "name": "Reception", "type": "office",
             "width": 6.0, "length": 4.0, "x": 0.0, "y": 0.0},
        ]},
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
   return errors        # [] means valid
   ```
2. **Raising `ValueError` with a message** — callers decide how to show it.
   ```python
   if errors:
       raise ValueError("\n".join(errors))
   ```
3. **Two traps in numbers:** `float("nan")` works, and `True` counts as an `int`.
   ```python
   isinstance(True, int)        # True!
   math.isfinite(float("inf"))  # False
   ```
4. **Validate a copy, then write** (`edit_space`):
   ```python
   merged = dict(space)      # copy
   merged.update(changes)    # apply changes to the copy only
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
