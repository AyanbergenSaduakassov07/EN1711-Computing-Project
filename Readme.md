# EN1711 Computing Project: Building Spatial Structure

Coursework for **EN1711 Engineering Maths and Computation**, Cardiff School of Engineering, Cardiff University (Level 4, 2026/27). This is a student project set by the university, not production software.

## What the brief asked for

A BIM model of a building is, at its simplest, a collection of spaces spread over floors. The program has to let a user:

- create a building with a number of floors and a number of spaces on each floor
- give every space a width, length, type (residential, office, education, toilet or storage) and x, y position
- save and load building designs
- draw a floor plan of each floor
- reach all of this from a menu, with commented code split into functions
- plus **one extra feature** that uses Python we have not covered in the module

## What I built

A desktop program (Python, Tkinter and Matplotlib) that covers every point above.

**Extra feature: clash detection.** Two spaces on the same floor clash when they overlap. The program finds every clash, draws the overlap in red on the plan, lists it with its area, and suggests the smallest move that fixes it. Rooms that only share a wall do not count as a clash.

Python used for the extra feature that goes beyond the module: a Tkinter window built as a class, `itertools.combinations` to compare each pair of spaces once, `lambda` functions, list and dict comprehensions, and the `unittest` module.

Also included: a 3D view, a statistics view (area by type and by floor) and PNG export.

## How to run it

Needs Python 3.10 or newer with Tk (included in the python.org installers).

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

.venv/bin/python main.py                                   # empty window
.venv/bin/python main.py examples/engineering_centre.json  # open a file straight away
```

## How to use it

1. **File → New Building.** Enter a name, the number of floors and the number of spaces. Type one number for the same count on every floor, or a list such as `4, 3, 2`. A form then appears for each space.
2. Pick a floor or a space in the tree on the left. Click a room on the plan to select it.
3. Change its values in the panel on the right and press **Apply**.
4. Red hatched areas are clashes. Select one in the **Clashes** list and press **Resolve Selected Clash**. The suggested position is filled in, and you press Apply to accept it.
5. Use the buttons above the plot to switch between the 2D plan, the 3D view and the statistics.
6. **File → Save** writes a `.json` file. **File → Open** reads one back. A faulty file is rejected with a list of problems, and the building you had open stays as it was.

All sizes are in metres. The (x, y) position is the bottom-left corner of a space.

Example files in `examples/`:

| File | What it shows |
|---|---|
| `engineering_centre.json` | 3 floors, 9 spaces, 300 m², no clashes |
| `residential_building.json` | 3 floors, 8 spaces, negative coordinates |
| `building_with_clashes.json` | 2 clashes, plus a toilet that only touches a classroom (not a clash) |
| `invalid_building.json` | Rejected on open, with the list of problems |

## How the code is organised

| File | Job |
|---|---|
| `main.py` | starts the program |
| `ui.py` | the main window, menus and everything the user clicks |
| `dialogs.py` | the new-building and space forms |
| `building.py` | the data: create, edit and check floors and spaces |
| `geometry.py` | area, overlap, clash detection, suggested fix, statistics |
| `storage.py` | saving and loading JSON |
| `visualisation.py` | drawing the plan, 3D view and statistics |
| `tests/` | automated tests |

A building is stored as plain dictionaries and lists: building, then floors, then spaces. This is the same shape as the saved file, so saving is one `json.dumps` call and nothing needs converting. Every edit goes through `building.py`, which checks the values first, and then `refresh()` in `ui.py` redraws the whole window from that one building. The screen therefore always matches the data.

Short explanations of each part are in `docs/`: `Code_walkthrough.md` goes through the functions, `Flowchart.md` shows the program flow, `Architecture.md` explains the layout, `Decisions.md` gives the reasons for the main choices, `Requirements_matrix.md` links each requirement to its code and tests, and `Demo_guide.md` is my demo script.

## Tests

```bash
.venv/bin/python -m unittest -v
```

113 tests cover the data model, geometry and clashes, saving and loading, the drawing code, and a smoke test that drives the real window while it is hidden. Results are in `docs/Test_results.md`.

## Limitations

- Spaces are axis-aligned rectangles. There is no rotation, no L-shaped rooms, and no walls, doors or openings.
- The storey height is fixed at 3 m, an assumption used only in the 3D view.
- Total area adds up the room areas, so an overlapping region is counted twice while a clash exists. The statistics view says so.
- There is no undo. Save often.
- A suggested clash fix skips directions blocked by another room, but if every direction is blocked it still suggests the shortest move. Unapplied form edits are lost when you select another space.
