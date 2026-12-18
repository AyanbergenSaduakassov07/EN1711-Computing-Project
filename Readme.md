# SpatialStudio

A desktop tool for laying out a building as floors of rectangular spaces, checking them for clashes and viewing the result in 2D, in 3D and as statistics. Written in Python with Tkinter and Matplotlib.

> **Student project.** This is my coursework for EN1711 (Computing) at Cardiff University. The brief was to build a program for a building's spatial structure: floors, spaces, sizes, types and positions, with saving, loading, floor plans and a menu system. The extra feature I chose is **clash detection**, which finds spaces that overlap on a floor and suggests a fix. It is a learning project, not production BIM software.

## Features

- **New building wizard:** name, number of floors, spaces per floor (the same on every floor or different per floor), then a form for each space.
- **Spaces:** each has a name, a type (residential, office, education, toilet, storage), width, length and x, y in metres. IDs such as `F0-S001` are assigned automatically.
- **Editing:** add floors; add, edit, move, resize and delete spaces. Every view updates straight away.
- **Files:** JSON save and load. Files are checked before they are accepted, and a bad file never replaces the open building.
- **2D floor plan:** true sizes, colours by type, labels, legend, axes in metres, zoom and pan. Click a space to select it.
- **Clash detection:** overlapping spaces on the same floor are shown as red hatched areas with their size. Select a clash and press *Resolve Selected Clash* to get a suggested position, then Apply it.
- **Other views:** 3D view (3 m storey height, assumed) with an exploded option. Statistics: area by type and by floor, largest, smallest and average space.
- **Export:** saves the current view as a PNG.

## Install

Needs Python 3.10 or newer with Tk (included in the python.org installers and in Homebrew's `python-tk`).

```bash
# with uv
uv venv && uv pip install -r requirements.txt

# or with pip
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

## Run

```bash
.venv/bin/python main.py                                   # empty window
.venv/bin/python main.py examples/engineering_centre.json  # open a file straight away
```

Example files in `examples/`:

| File | What it shows |
|---|---|
| `engineering_centre.json` | Reference building: 3 floors, 9 spaces, 300 m², no clashes |
| `residential_building.json` | 3 floors, 8 spaces, negative coordinates |
| `building_with_clashes.json` | 2 clashes (8 m² overlap) plus a toilet that only touches a classroom, which is not a clash |
| `invalid_building.json` | Rejected on open, with the list of problems |

## Tests

```bash
.venv/bin/python -m unittest -v
```

104 tests: building model, geometry and clashes, storage, drawing (Agg backend), plus a smoke test that drives the real window while it is hidden. Results are in `docs/Test_results.md`.

## Project layout

| File | Job |
|---|---|
| `building.py` | data model: create, edit, validate (plain dicts) |
| `geometry.py` | area, overlap, clash detection, suggested fix, statistics |
| `storage.py` | JSON save (atomic) and load (validated) |
| `visualisation.py` | draws the plan, clashes, 3D and statistics |
| `dialogs.py` | new-building and space forms |
| `ui.py` | main window |
| `main.py` | starts the app |

More detail in `docs/`: Architecture, Decisions, Flowchart, Requirements_matrix, Code_walkthrough and Demo_guide.

## Limitations

- Spaces are axis-aligned rectangles only. No rotation, L-shapes, walls, doors or openings.
- Storey height is a fixed 3 m assumption, and there is no per-floor height.
- Total area is the sum of the room areas, so overlapping regions are counted twice when clashes exist (the statistics view says so).
- No undo. Use Save often, or reopen the file.
- A suggested clash fix can push a space into a third space. It is a suggestion and the user checks it before pressing Apply.
