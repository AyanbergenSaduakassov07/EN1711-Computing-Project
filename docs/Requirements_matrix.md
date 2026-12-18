# EN1711 Computing Project — Requirements Traceability Matrix

Eval categories: **CF** core functionality (30), **FC** functions & comments (10), **LD** live demo (40), **AF** additional feature (20).
Demo steps refer to `Demo_guide.md` stages (1 intro … 7 technical). Status updated after Phase 7 (2026-11-25). MT = manual test, see Test_results.md checklist.

## Mandatory functional requirements

| ID | Requirement | Eval | Module | Functions | Tests | Demo | Phase | Status |
|---|---|---|---|---|---|---|---|---|
| FR-01 | Create building: name, floor count, spaces per floor (may differ), guided workflow | CF, LD | building, ui | `create_building`, `add_floor`, `add_space`; `BuildingApp.new_building` wizard, `SpaceForm` | test_building: single/multi floor, differing counts | 2 | 1, 5 | Done |
| FR-02 | Space fields: width, length, x, y, type + name + auto ID; metres / m² | CF | building | `add_space`, `next_space_id`, `validate_space_fields`, `parse_number` | test_building: all 5 types, ID format | 2 | 1 | Done |
| FR-02a | Five classifications unchanged | CF | building | `SPACE_TYPES` | test_building: each type accepted, others rejected | 2 | 1 | Done |
| FR-03 | Hierarchy Building → Floors → Spaces; same coords on other floors ≠ clash | CF | building, geometry | data model, `find_floor_clashes` | test_geometry: identical coords on two floors → 0 | 5 | 1, 4 | Done |
| FR-04 | Save to JSON, all data preserved | CF, LD | storage | `save_building` | test_storage: round trip, atomic write | 4 | 2 | Done |
| FR-05 | Load with validation; missing/corrupt/invalid handled; failed load keeps open building | CF, LD | storage, building, ui | `load_building`, `validate_building`, `load_path` | test_storage: missing, corrupt, bad schema, NaN, duplicate ID; MT open-invalid | 4 | 2, 5 | Done |
| FR-06 | 2D floor plan: true size/position, equal aspect, type colours, names+IDs, axes in m, legend, title, auto limits, negative coords, small-room labels | CF, LD | visualisation | `draw_floor_plan`, `space_label` | test_visualisation: patch xy/size, aspect, limits, legend, negative, empty floor | 3 | 3 | Done |
| FR-07 | Menu reaches every function without editing code | CF, LD | ui | `build_menus` + command methods | MT checklist | all | 5 | Done (MT) |
| FR-08 | UX: instructions, messages, confirmations, unsaved-changes guard, empty state | CF, LD | ui | `confirm_discard`, messagebox errors, empty-state canvas, Help menu | MT checklist | 2–4 | 5 | Done (MT) |
| FR-09 | Edit/rename/retype/move/resize/add/remove spaces; views update immediately | CF, LD | building, ui | `edit_space`, `remove_space`, `refresh` | test_building: edit all-or-nothing, remove; MT | 5 | 1, 5 | Done |

## Primary additional feature — clash detection

| ID | Requirement | Eval | Module | Functions | Tests | Demo | Phase | Status |
|---|---|---|---|---|---|---|---|---|
| CD-01 | Rectangle intersection with per-dimension tolerance; touching ≠ clash | AF | geometry | `get_bounds`, `calculate_overlap`, `EPSILON` | 14 edge cases of spec §10.6 | 5, 7 | 4 | Done |
| CD-02 | All unique pairs per floor, O(n²) | AF | geometry | `find_floor_clashes`, `find_clashes` | 0, 1, 3 rooms; multiple simultaneous clashes | 7 | 4 | Done |
| CD-03 | Structured result (level, IDs, names, overlap w/l/area, intersection coords) | AF, FC | geometry | clash dict | field-by-field assert on reference scenario | 5 | 4 | Done |
| CD-04 | Red semi-transparent hatched intersection, area label, total count | AF, LD | visualisation, ui | `draw_clashes`, clash list, status bar | test_visualisation: clash patch geometry | 5 | 4, 5 | Done |
| CD-05 | Select clash → see rooms; edit to resolve; recalculated | AF, LD | ui | clash list select, `edit_space`, `refresh` | test_ui_smoke: reference scenario 4 m² → move to (6, 2) → gone | 5 | 5 | Done |

## Secondary enhancements

| ID | Requirement | Eval | Module | Functions | Tests | Demo | Phase | Status |
|---|---|---|---|---|---|---|---|---|
| EN-01 | 3D cuboids, 3 m storey height (assumed), rotate/zoom, colours, exploded view | AF, LD | visualisation | `cuboid_faces`, `draw_building_3d` | test_visualisation: 6 faces, corners, z offset | 6 | 6 | Done |
| EN-02 | Statistics: counts, summed area, per floor, per type + %, largest/smallest/average, clash count; double-count note | CF, LD | geometry, visualisation | `summarise_building`, `draw_statistics` | test_geometry: Engineering Centre = §18 numbers | 6 | 4, 6 | Done |
| EN-03 | Export floor plan PNG | LD | ui | `export_png` (`figure.savefig`, any view) | MT | 6 | 6 | Done (MT) |

## Non-functional / quality

| ID | Requirement | Eval | Where | Evidence | Phase | Status |
|---|---|---|---|---|---|---|
| NF-01 | Small documented functions, short useful comments | FC | all | code review, Code_walkthrough | every | Done |
| NF-02 | Logic independent of GUI | FC | building, geometry, storage, visualisation | tests run without a window | 1–4 | Done |
| NF-03 | Specific exceptions only, no bare except | FC, CF | all | grep review | 7 | Done |
| NF-04 | Offline, one external dependency | CF | requirements.txt | clean install test | 7 | Done |
| NF-05 | Real test results recorded | FC, LD | Test_results.md | command output | every | Done |
| NF-06 | Example files: 2 valid, 1 with clashes, 1 invalid | LD | examples/ | test_storage loads each | 2 | Done |
| NF-07 | Usable at 1366 × 768 and when resized | LD | ui | MT | 5 | Done at 1280×800 (min 1000×640); 1366×768 not checked on a real screen |
| NF-08 | Developer can explain every component | LD | docs | walkthroughs, rehearsals | 8 | Docs done; rehearsal is the developer's |
