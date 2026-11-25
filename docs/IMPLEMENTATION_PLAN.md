# SpatialStudio — Implementation Plan

Status: Phase 0 complete when the developer approves this plan and answers the open decisions (§6).

## 1. Discovery findings (2026-11-25)

| Check | Result |
|---|---|
| Existing SpatialStudio repo | None. Fresh project at `~/Desktop/Projects/SpatialStudio` |
| Starter exercises | **None found** on this machine (searched Desktop, Documents, Downloads for spatial/bim/starter/exercise/floor plan). Novelty of the extra feature cannot be confirmed yet → open decision Q1 |
| Python | 3.14.4 (python.org build) |
| Tkinter | Tk 8.6.17, window opens |
| Matplotlib | **Not installed** → install into a project venv with uv |

## 2. Critical review of the proposed architecture

| Area | Verdict | Change |
|---|---|---|
| Tkinter | Right choice: stdlib, native, no build step, easy to explain | Verify on the demo machine early (Q2) |
| Embedded matplotlib | Worth it: one `Figure` reused with `fig.clear()`, free zoom/pan toolbar, 3D rotation works inside Tk | Draw functions take an `Axes`, so they stay testable |
| Terminal fallback | Not worth it: duplicates every workflow, doubles UI testing, earns no extra points | Dropped unless the demo machine cannot run Tk |
| Dicts and lists | Sufficient and easiest to explain; same shape as JSON | Keep; no classes in the model |
| 9 source modules | Too many tiny files | 6 modules (see ARCHITECTURE §2) |
| Clash algorithm | Correct for all listed cases if tolerance is per dimension | EPSILON = 1e-9 m on width and length separately |
| Summed area minus overlaps | Wrong with ≥ 3 mutually overlapping rooms | Report summed area + pairwise overlap total, clearly labelled; no union |
| 3D viewer | Misleading only if presented as a real height | Label "3.0 m storey height (assumed)"; spaces drawn as volumes, not walls |
| Guided creation | Typing every room live is slow | Wizard: name + floor count + spaces per floor, then one prefilled `SpaceForm` per space (next X placed after the previous room, so defaults never clash) |

### Overlooked requirements and traps

1. `json.load` accepts `NaN` and `Infinity` by default, and `float("nan")` succeeds → explicit `math.isfinite` checks; `allow_nan=False` on save.
2. `isinstance(True, int)` is `True` → validation must reject booleans as numbers.
3. Floor-plan aspect: `ax.set_aspect("equal")` plus auto limits from min/max bounds with a margin; empty floor gets a default 10 × 10 m view and an "empty floor" message.
4. Edit must be all-or-nothing: validate the merged values before writing any of them.
5. Failed load must not touch state: `load_building` returns a new dict; UI assigns only on success.
6. Overwrite confirmation is native: `asksaveasfilename` asks before overwriting; plain Save writes to the already-chosen file.
7. Cancelled file dialogs return `""` → treat as "do nothing", not an error.
8. Window close button must go through the unsaved-changes check (`root.protocol("WM_DELETE_WINDOW", ...)`).
9. Label clutter: small rooms show ID only; name is in the properties panel and tooltip-free design keeps it simple.
10. Display scaling on a projector / 1366 × 768 laptop → test the layout at that size before the demo.

## 3. Advanced programming techniques to demonstrate

Ranked by value for the 20-point extra-feature category:

1. **Computational geometry clash engine (primary, recommended for assessment).** Interval intersection on two axes, pairwise iteration with `itertools.combinations`, floating-point tolerance, structured result dicts, O(n²) reasoning. Pure functions with a full edge-case test suite → strong evidence and easy to explain on a whiteboard.
2. **Event-driven GUI programming.** Callbacks, application state, embedding a plotting canvas, single `refresh()` from one source of truth. Supports the 40-point demo category.
3. **3D geometry construction (secondary).** Building cuboid face lists from 2D rectangles and a z-offset, rendered with `Poly3DCollection`. Pure `cuboid_faces()` is unit-tested.
4. Supporting: atomic file write (`tempfile` + `os.replace`), automated `unittest` suite.

Each technique gets a 5–10 line example and an exercise in `docs/CODE_WALKTHROUGH.md` when it is implemented.

## 4. Roadmap and acceptance gates

Each phase ends with: tests run (real output recorded in `TEST_RESULTS.md`), self-review, developer walkthrough (what/why/functions/concepts/data flow/exercises/questions), developer approval.

| Phase | Scope | Acceptance gate |
|---|---|---|
| **1. Foundation** | Project scaffold (venv, requirements, .gitignore, git init); `building.py` complete; `geometry.calculate_area`; `tests/test_building.py` | Engineering Centre can be built in code: 3 floors, 9 spaces, IDs unique, all 5 types accepted; invalid input (empty, text, 0, negative, NaN, inf, bool, bad type) rejected with clear messages; failed edit changes nothing; all tests pass |
| **2. Persistence** | `storage.py`; 4 example files; `tests/test_storage.py` | Round trip equals original; missing file, corrupt JSON, wrong schema, duplicate IDs, NaN in file each give a specific message; old file intact if write fails; `invalid_building.json` rejected |
| **3. Floor plan** | `visualisation.draw_floor_plan`, `space_label`; `tests/test_visualisation.py` (Agg) | Rectangle positions/sizes equal the data; aspect equal; limits contain every room incl. negative coords; legend shows the 5 types; empty floor renders; Engineering Centre floors produce PNGs reviewed by eye |
| **4. Clash detection** | `geometry` overlap + clashes + `summarise_building`; `draw_clashes`; `tests/test_geometry.py` | All 14 edge cases in spec §10.6 pass with exact numbers; reference scenario gives 2 × 2 = 4 m², moving Storage B to (6, 0) gives 0; Engineering Centre gives 0 clashes and the §18 statistics exactly |
| **5. Desktop UI** | `ui.py`, `main.py`; menus, tree, canvas tabs, properties panel, clash list, wizard, status bar, unsaved-changes guard | Manual checklist (MT-01…) passes: create → save → quit → reopen → identical; clash created and resolved in the UI; no traceback for any invalid input; resizes cleanly at 1366 × 768 |
| **6. Enhancements** | 3D tab (exploded / single floor toggle), statistics tab with bar chart, PNG export of plan | Mandatory checklist still passes; 3D boxes match plan positions; statistics match `summarise_building` |
| **7. QA** | Full test run, regression of manual checklist, clean-venv install test, dead-code and readability pass, docs review | Fresh clone + `uv venv && uv pip install -r requirements.txt && python main.py` works; zero failing tests; requirements matrix all "Done" |
| **8. Demo prep** | `DEMO_GUIDE.md` (7-min script + backups), `CODE_WALKTHROUGH.md`, Q&A list, limitations, self-score vs 100-point framework | Developer rehearses the full demo twice without help |

Rough size target: ~1,200–1,500 lines of source, ~400 lines of tests.

## 5. Risk assessment

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Demo machine lacks Tk or matplotlib, or a different Python | Med | High | Confirm machine now (Q2); demo on own laptop if possible; Python ≥ 3.10 compatible code; offline wheel copy of matplotlib |
| Developer cannot explain a part of the code | Med | High (40 pts) | Small functions, walkthrough + exercises after every phase, no clever idioms |
| Novelty of extra feature disputed | Med | High (20 pts) | Confirm starter concepts (Q1); clash engine is algorithmic, not just a library call |
| UI crash during demo | Low–Med | High | Every handler validates input; manual checklist; backup example files |
| Matplotlib resource leak / duplicate windows | Low | Med | One `Figure` owned by the app, `fig.clear()` per redraw, never `plt.show()` in the UI |
| Label clutter on dense floors | Med | Low | ID-only labels on small rooms |
| Scope creep into 3D/analytics before core done | Med | Med | Phase gates; Phase 6 only after Phase 5 passes |
| Floating-point boundary errors | Low | Med | Per-dimension EPSILON, explicit tests with 0.1 + 0.2 |

## 6. Open decisions for the developer

| # | Question | Default if unanswered |
|---|---|---|
| Q1 | Do starter exercises exist? Which concepts did they already cover (input loops, lists/dicts, functions, matplotlib, files)? | Assume they covered basic input, lists/dicts, functions and simple matplotlib; clash engine is the assessed feature |
| Q2 | Demo machine: your own Mac, or a university PC (OS, Python version, can you install packages)? | Own Mac, Python 3.14 venv |
| Q3 | Terminal fallback? | No |
| Q4 | Allow removing floors? (not in spec) | No; Add Floor only |
| Q5 | Save your two pasted spec documents verbatim as `docs/PROJECT_SPECIFICATION.md`? | Yes — paste them into that file yourself or ask me to |

## 7. Phase 1 implementation prompt

> Implement SpatialStudio Phase 1 (Foundation) exactly as defined in `docs/ARCHITECTURE.md` §3–§5 and `docs/IMPLEMENTATION_PLAN.md` §4.
>
> 1. Scaffold `~/Desktop/Projects/SpatialStudio`: `git init`, `.gitignore` (venv, `__pycache__`, `.DS_Store`), `uv venv`, `requirements.txt` with a pinned matplotlib, install it.
> 2. Write `building.py` with: `SPACE_TYPES`, `SCHEMA_VERSION`, `create_building`, `add_floor`, `add_space`, `edit_space`, `remove_space`, `get_floor`, `find_space`, `next_space_id`, `floor_label`, `parse_number`, `validate_space_fields`, `validate_building`. Validation functions return a list of messages; mutating functions raise `ValueError`. Reject NaN, infinity, booleans, non-positive dimensions, unknown types, empty names, duplicate IDs and levels.
> 3. Write `geometry.py` with `calculate_area` and `calculate_perimeter` only.
> 4. Write `tests/test_building.py` (unittest) first, covering: single and multi-floor buildings, different space counts per floor, all 5 types, add/edit/remove, ID uniqueness after delete + add, every invalid input from spec §15, failed edit leaves the space unchanged, and the full Engineering Centre from spec §18 (3 floors, 9 spaces, 100 m² per floor).
> 5. Run `python -m unittest -v`, record the real output in `docs/TEST_RESULTS.md`.
> 6. Short comments only, concise docstrings, no classes, functions < 30 lines.
> 7. Then self-review as an independent senior Python engineer, and give the developer walkthrough: what was built, why, each function's inputs/outputs, Python concepts used, 3 exercises, 5 comprehension questions. Stop and wait for approval before Phase 2.
