# SpatialStudio — Test Results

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
