# EN1711 Computing Project — Demo Guide (≈ 7 minutes)

Before the demo:
- run `.venv/bin/python -m unittest`, which should print 107 tests OK
- close other windows
- keep a terminal open in the project folder
- keep `examples/` untouched, and save demo work to a new file name

The shortcuts below use Cmd on macOS and Ctrl on Windows/Linux.

## Stage 1 — Intro (30 s)

> "This program models a building as floors of rectangular spaces. It saves and loads JSON, draws true-scale plans, and finds clashes, which are spaces that overlap on the same floor. It's plain Python with Tkinter and Matplotlib."

Start with `.venv/bin/python main.py`. Point out the empty state and the greyed-out menus.

## Stage 2 — Create a building (1.5 min) — FR-01, FR-02, FR-08

1. File → New Building. Enter name "Demo Hall", 2 floors, and spaces `2, 1`.
2. First form: type `abc` as the width and press OK. A red message appears and the form stays open. Fix it to 6.
3. Fill in the other spaces, keeping the suggested positions (each new space is placed right of the last).
4. Show the tree, the plan and the status bar (floors, spaces, m², clashes). The title ends in `*` because the work is unsaved.

## Stage 3 — The plan (1 min) — FR-06

1. Open `examples/engineering_centre.json`. Choose **Don't save** when asked; this shows the unsaved-changes guard.
2. Pick Level 1 and Level 2 in the tree. Point out the equal aspect, the axes in metres, the colours by type and the legend.
3. Click a space; its properties fill in on the right. Zoom with the toolbar, then press Home.
4. Status bar: 3 floors, 9 spaces, 300 m², 0 clashes, matching the reference.

## Stage 4 — Files (1 min) — FR-04, FR-05

1. File → Save As → `demo_copy.json`. The `*` disappears from the title.
2. File → Open `examples/invalid_building.json`. The error lists the problems: empty name, negative width, unknown type "garage", NaN, duplicate ID. **The Engineering Centre is still open.**

## Stage 5 — Clashes (1.5 min) — CD-01…05, FR-09

1. Open `examples/building_with_clashes.json`. The ground floor shows Office A and Storage B with a red hatched **4.00 m²** overlap, and both are red in the tree.
2. Point at Toilet C. On Level 1, the toilet touches the classroom along an edge: "touching is not a clash."
3. Select the Office A ↔ Storage B row in the Clashes list. Storage B is selected.
4. Press **Resolve Selected Clash**. X becomes 6 and Y stays 2. Press **Apply**. The overlap disappears and the count drops from 2 to 1.
5. Analysis → Run Clash Detection shows the report (Analysis → View Clash Results jumps back to it later) for the remaining classroom/cupboard clash.

## Stage 6 — 3D, statistics, export (1 min) — EN-01…03

1. Click 3D Building and rotate it with the mouse. Tick Exploded 3D, then click a floor in the tree and tick Selected Floor Only (3D). Mention the 3 m storey height is an assumption.
2. Click Statistics: area by type and by floor. While a clash exists, the note says overlaps are counted twice.
3. File → Export View as PNG.

## Stage 7 — Technical (30 s + questions)

- Data is plain dicts in the same shape as the JSON. `building.py` validates every change before applying it.
- Clash rule: overlap width and overlap length must both be > 1e-9 m. `itertools.combinations` checks every pair on a floor once.
- After every change, `refresh()` redraws everything from the one building dict.
- 107 automated tests, including one that drives the real window while it is hidden.

## Backup plan

| Problem | Do this |
|---|---|
| Wizard typing goes wrong | Cancel (keeps what's entered) or open `examples/engineering_centre.json` |
| Clash already resolved / file edited | Reopen `examples/building_with_clashes.json` and choose Don't save |
| App freezes or crashes | `.venv/bin/python main.py examples/building_with_clashes.json` |
| Tk missing on demo PC | `brew install python-tk` (mac) or the python.org installer; show the test run meanwhile |
| Projector too small | Drag the side panes narrower; the plan rescales |

## Likely questions

- **Why dicts and not classes?** They have the same shape as the file, so no conversion code is needed. Classes are used only where Tk needs them (D-01).
- **Is O(n²) too slow?** 50 rooms make 1,225 pairs, which takes microseconds. At thousands of rooms you would use a sweep line or an R-tree (D-06).
- **Why not auto-fix clashes?** The suggestion avoids other rooms, but if all four directions are blocked it cannot do better. The user sees the numbers and decides (D-17).
- **What if the computer crashes while saving?** The file is written to a temp file and then swapped in with `os.replace`, so the old file survives (D-10).
- **Why is touching not a clash?** Rooms share walls. Only a positive overlap in both directions counts, and the tolerance absorbs float noise like 0.1 + 0.2.
- **What would you add next?** Undo, non-rectangular rooms, per-floor height, and drag-to-move.

## Self-score (honest estimate)

| Category | Max | Estimate | Why |
|---|---:|---:|---|
| Core functionality | 30 | 27–30 | All FR-01…FR-09 work and are tested. The manual checklist is still to be run on the demo machine. |
| Functions & comments | 10 | 8–10 | Small functions, short comments, no long docstrings. `ui.py` is the longest file (~790 lines). |
| Live demo | 40 | depends on rehearsal | Rehearse this script twice and be ready to explain `calculate_overlap` and `refresh()` from memory. |
| Additional feature | 20 | 17–20 | Clash detection with an overlay, a clash list, a suggested fix and re-check, plus 3D, statistics and PNG export. |
