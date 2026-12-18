<div align="center">

# 🏢 EN1711 Computing Project

### Building Spatial Structure · Floor Plans · Clash Detection

![Cardiff University](https://img.shields.io/badge/Cardiff_University-School_of_Engineering-D4351C?style=for-the-badge)
![Module](https://img.shields.io/badge/Module-EN1711-111827?style=for-the-badge)
![Level](https://img.shields.io/badge/Level_4-2026%2F27-7C3AED?style=for-the-badge)

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)
![Tkinter](https://img.shields.io/badge/GUI-Tkinter-0EA5E9?style=flat-square)
![Matplotlib](https://img.shields.io/badge/Plots-Matplotlib-F97316?style=flat-square)
![JSON](https://img.shields.io/badge/Storage-JSON-10B981?style=flat-square&logo=json&logoColor=white)
![Tests](https://img.shields.io/badge/tests-113_passing-22C55E?style=flat-square)
![Lint](https://img.shields.io/badge/lint-ruff_clean-A855F7?style=flat-square)

<img src="docs/images/plan.png" alt="Floor plan with clashes drawn in red" width="720">

**Build a building. Draw every floor. Find the rooms that collide.**

*Coursework for EN1711 Engineering Maths and Computation, Cardiff School of Engineering. A student project set by the university, not production software.*

</div>

---

## ✨ At a glance

| | |
|---|---|
| 🏗️ **Build** | Wizard for floors and spaces: width, length, type and x, y position |
| 🗺️ **Draw** | Equal-scale 2D floor plan for any floor, colour-coded by type |
| 💥 **Clash detection** | Finds overlapping rooms, shades them red, lists the area, suggests a fix |
| 🧊 **3D view** | The whole building stacked floor by floor |
| 📊 **Statistics** | Area by type and by floor |
| 💾 **Save and load** | JSON files, validated on open, written safely |
| 🧪 **Tested** | 113 automated tests, including one that drives the real window |

<div align="center">
<img src="docs/images/3d.png" alt="3D view" width="48%">
<img src="docs/images/stats.png" alt="Statistics view" width="48%">
</div>

## 📋 The brief

A BIM model of a building is, at its simplest, a collection of spaces spread over floors. The program has to let a user:

- create a building with a number of floors and a number of spaces on each floor
- give every space a width, length, type (residential, office, education, toilet or storage) and x, y position
- save and load building designs
- draw a floor plan of each floor
- reach all of this from a menu, with commented code split into functions
- plus **one extra feature** that uses Python not covered in the module

## 💥 Extra feature: clash detection

Two spaces on the same floor clash when they overlap. The program:

1. compares every pair of spaces on a floor once (`itertools.combinations`)
2. finds the overlap rectangle from the largest left/bottom and smallest right/top edge
3. draws the overlap in red with its area, and lists it under **Clashes**
4. suggests the smallest move that clears it, skipping directions blocked by another room

Rooms that only share a wall do not count as a clash, and a tiny tolerance (`1e-9`) stops floating point noise from creating false ones.

Python used beyond the module: a Tkinter window built as a class, `itertools.combinations`, `lambda`, list and dict comprehensions, and the `unittest` module.

```mermaid
flowchart LR
    A[Open or create building] --> B[Edit a space]
    B --> C{Valid?}
    C -- no --> D[Error message, nothing changes]
    C -- yes --> E[Update building dict]
    E --> F[Find clashes]
    F --> G[Redraw plan, list, status]
    G --> B
```

## 🚀 Run it

Needs Python 3.10 or newer with Tk (included in the python.org installers).

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

.venv/bin/python main.py                                   # empty window
.venv/bin/python main.py examples/engineering_centre.json  # open a file straight away
```

## 🕹️ How to use it

1. **File → New Building.** Enter a name, the number of floors and the number of spaces. Type one number for the same count on every floor, or a list such as `4, 3, 2`. A form then appears for each space.
2. Pick a floor or a space in the tree on the left. Click a room on the plan to select it.
3. Change its values in the panel on the right and press **Apply**.
4. Red hatched areas are clashes. Select one in the **Clashes** list and press **Resolve Selected Clash**. The suggested position is filled in, and you press Apply to accept it.
5. Use the buttons above the plot to switch between the 2D plan, the 3D view and the statistics.
6. **File → Save** writes a `.json` file. **File → Open** reads one back. A faulty file is rejected with a list of problems, and the building you had open stays as it was.

All sizes are in metres. The (x, y) position is the bottom-left corner of a space.

### Example files

| File | What it shows |
|---|---|
| `engineering_centre.json` | 3 floors, 9 spaces, 300 m², no clashes |
| `residential_building.json` | 3 floors, 8 spaces, negative coordinates |
| `building_with_clashes.json` | 2 clashes, plus a toilet that only touches a classroom (not a clash) |
| `invalid_building.json` | Rejected on open, with the list of problems |

## 🧱 How the code is organised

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

More in [`docs/`](docs): [Code walkthrough](docs/Code_walkthrough.md) · [Flowchart](docs/Flowchart.md) · [Architecture](docs/Architecture.md) · [Decisions](docs/Decisions.md) · [Requirements matrix](docs/Requirements_matrix.md) · [Demo guide](docs/Demo_guide.md)

## 🧪 Tests

```bash
.venv/bin/python -m unittest -v
```

113 tests cover the data model, geometry and clashes, saving and loading, the drawing code, and a smoke test that drives the real window while it is hidden. Results are in [`docs/Test_results.md`](docs/Test_results.md).

## ⚠️ Limitations

- Spaces are axis-aligned rectangles. There is no rotation, no L-shaped rooms, and no walls, doors or openings.
- The storey height is fixed at 3 m, an assumption used only in the 3D view.
- Total area adds up the room areas, so an overlapping region is counted twice while a clash exists. The statistics view says so.
- There is no undo. Save often.
- A suggested clash fix skips directions blocked by another room, but if every direction is blocked it still suggests the shortest move. Unapplied form edits are lost when you select another space.

---

<div align="center">

Cardiff University · School of Engineering · EN1711 Engineering Maths and Computation

*Cardiff University and its marks belong to their owners. This repository is an independent student project and is not an official university publication.*

</div>
