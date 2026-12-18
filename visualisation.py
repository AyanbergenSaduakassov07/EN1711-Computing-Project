"""Matplotlib drawings: 2D floor plan with clash overlay, 3D building and statistics charts.

Every function draws onto an Axes or Figure it is given, so the same code works
inside the Tkinter window and in tests (no pyplot, no global state).
"""

from matplotlib.patches import Patch, Rectangle
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from building import SPACE_TYPES, floor_label, get_floor
from geometry import calculate_area, get_bounds

TYPE_COLOURS = {
    "residential": "#7FB77E",
    "office": "#6C9BD2",
    "education": "#E8B04B",
    "toilet": "#8A97A8",
    "storage": "#A58BCB",
}
CLASH_COLOUR = "#D64545"
EDGE_COLOUR = "#2B2F36"
SELECTED_COLOUR = "#111111"

# Assumed storey height for the 3D view; the specification gives no heights
STOREY_HEIGHT = 3.0
EMPTY_PLAN_SIZE = 10.0


def plan_limits(spaces: list[dict]) -> tuple[float, float, float, float]:
    """Axis limits (x_min, x_max, y_min, y_max) that fit every space with a margin."""
    if not spaces:
        return 0.0, EMPTY_PLAN_SIZE, 0.0, EMPTY_PLAN_SIZE
    bounds = [get_bounds(space) for space in spaces]
    left = min(b[0] for b in bounds)
    bottom = min(b[1] for b in bounds)
    right = max(b[2] for b in bounds)
    top = max(b[3] for b in bounds)
    margin = max(1.0, 0.08 * max(right - left, top - bottom))
    return left - margin, right + margin, bottom - margin, top + margin


def space_label(space: dict, span: float) -> str:
    """Full label for big rooms, just the ID for small ones so text does not spill out."""
    if min(space["width"], space["length"]) >= 0.12 * span:
        return f"{space['name']}\n{space['id']}\n{calculate_area(space):g} m²"
    return space["id"]


def draw_floor_plan(
    ax, building: dict, level: int, clashes=(), selected_id: str | None = None
) -> None:
    """Draw one floor: coloured rooms, labels, clash overlay, legend and metre axes."""
    floor = get_floor(building, level)
    spaces = floor["spaces"] if floor else []
    x_min, x_max, y_min, y_max = plan_limits(spaces)
    span = max(x_max - x_min, y_max - y_min)
    for space in spaces:
        draw_space(ax, space, span, space["id"] == selected_id)

    level_clashes = [clash for clash in clashes if clash["level"] == level]
    draw_clashes(ax, level_clashes)

    if not spaces:
        ax.text(
            EMPTY_PLAN_SIZE / 2,
            EMPTY_PLAN_SIZE / 2,
            "No spaces on this floor yet.\nUse Building → Add Space.",
            ha="center",
            va="center",
            color="grey",
        )

    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)
    # Equal aspect so a 4 x 4 m room really looks square
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("X (m)")
    ax.set_ylabel("Y (m)")
    ax.grid(True, linestyle=":", linewidth=0.6)
    ax.set_axisbelow(True)
    floor_name = floor_label(floor) if floor else f"Level {level}"
    ax.set_title(f"{building['name']} — {floor_name}", parse_math=False)
    draw_plan_legend(ax, show_clash=bool(level_clashes))


def draw_space(ax, space: dict, span: float, selected: bool) -> None:
    """One room as a coloured rectangle with its label in the middle."""
    ax.add_patch(
        Rectangle(
            (space["x"], space["y"]),
            space["width"],
            space["length"],
            facecolor=TYPE_COLOURS[space["type"]],
            edgecolor=SELECTED_COLOUR if selected else EDGE_COLOUR,
            linewidth=3 if selected else 1,
            alpha=0.85,
            gid=space["id"],  # tags the rectangle with its space ID (used by the tests)
        )
    )
    ax.text(
        space["x"] + space["width"] / 2,
        space["y"] + space["length"] / 2,
        space_label(space, span),
        ha="center",
        va="center",
        fontsize=8,
        clip_on=True,
        parse_math=False,  # a "$" in a room name must not be read as maths
    )


def draw_plan_legend(ax, show_clash: bool) -> None:
    """Add the colour key for space types, plus a clash entry when there are clashes."""
    handles = [
        Patch(facecolor=TYPE_COLOURS[t], edgecolor=EDGE_COLOUR, label=t.capitalize())
        for t in SPACE_TYPES
    ]
    if show_clash:
        handles.append(
            Patch(facecolor=CLASH_COLOUR, alpha=0.4, hatch="///", label="Clash")
        )
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.01, 1), fontsize=8)


def draw_clashes(ax, clashes: list[dict]) -> None:
    """Red hatched rectangle over every overlap, labelled with its area."""
    for clash in clashes:
        ax.add_patch(
            Rectangle(
                (clash["x"], clash["y"]),
                clash["width"],
                clash["length"],
                facecolor=CLASH_COLOUR,
                edgecolor=CLASH_COLOUR,
                alpha=0.35,
                hatch="///",
                linewidth=2,
                gid=f"clash:{clash['space_a']}:{clash['space_b']}",
            )
        )
        ax.text(
            clash["x"] + clash["width"] / 2,
            # Near the bottom of the overlap, so it does not sit on the room labels
            clash["y"] + 0.05 * clash["length"],
            f"{clash['area']:.2f} m²",
            ha="center",
            va="bottom",
            fontsize=8,
            fontweight="bold",
            color=CLASH_COLOUR,
            bbox={
                "facecolor": "white",
                "edgecolor": CLASH_COLOUR,
                "alpha": 0.85,
                "pad": 1.5,
            },
            zorder=5,
        )


def cuboid_faces(space: dict, z: float, height: float) -> list[list[tuple]]:
    """The six faces of a room as a box, for Poly3DCollection."""
    x0, y0, x1, y1 = get_bounds(space)
    z1 = z + height
    corners = [
        (x0, y0, z),
        (x1, y0, z),
        (x1, y1, z),
        (x0, y1, z),
        (x0, y0, z1),
        (x1, y0, z1),
        (x1, y1, z1),
        (x0, y1, z1),
    ]
    # Corner indices for bottom, top and the four walls
    face_indices = [
        (0, 1, 2, 3),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]
    return [[corners[i] for i in face] for face in face_indices]


def draw_building_3d(
    ax, building: dict, exploded: bool = False, only_level: int | None = None
) -> None:
    """Stack every floor as coloured boxes. Exploded view adds a gap between floors.

    only_level shows just that floor, still at its real height in the building.
    """
    gap = STOREY_HEIGHT if exploded else 0.0
    # Limits come from the whole building, so one floor alone keeps the same scale
    all_spaces = [space for floor in building["floors"] for space in floor["spaces"]]
    x_min, x_max, y_min, y_max = plan_limits(all_spaces)
    for index, floor in enumerate(building["floors"]):
        if only_level is not None and floor["level"] != only_level:
            continue
        z = index * (STOREY_HEIGHT + gap)
        # Floor name at the corner of each storey
        ax.text(x_min, y_min, z + STOREY_HEIGHT / 2, floor_label(floor), fontsize=8)
        for space in floor["spaces"]:
            ax.add_collection3d(
                Poly3DCollection(
                    cuboid_faces(space, z, STOREY_HEIGHT),
                    facecolor=TYPE_COLOURS[space["type"]],
                    edgecolor=EDGE_COLOUR,
                    linewidth=0.5,
                    alpha=0.6,
                )
            )

    floor_count = max(len(building["floors"]), 1)
    z_max = floor_count * STOREY_HEIGHT + (floor_count - 1) * gap
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)
    ax.set_zlim(0, z_max)
    # Real proportions: metres look the same along every axis
    ax.set_box_aspect((x_max - x_min, y_max - y_min, z_max))
    ax.set_xlabel("X (m)")
    ax.set_ylabel("Y (m)")
    ax.set_zlabel("Z (m)")
    ax.set_title(
        f"{building['name']} — 3D view (storey height {STOREY_HEIGHT:g} m, assumed)",
        parse_math=False,
    )
    handles = [
        Patch(facecolor=TYPE_COLOURS[t], label=t.capitalize()) for t in SPACE_TYPES
    ]
    ax.legend(handles=handles, loc="upper left", fontsize=8)


def draw_statistics(fig, building: dict, summary: dict) -> None:
    """Text summary plus bar charts of area by type and by floor."""
    text_ax = fig.add_subplot(1, 3, 1)
    type_ax = fig.add_subplot(1, 3, 2)
    floor_ax = fig.add_subplot(1, 3, 3)

    text_ax.axis("off")
    text_ax.text(
        0,
        1,
        summary_text(building, summary),
        va="top",
        family="monospace",
        fontsize=9,
    )

    types = list(SPACE_TYPES)
    draw_area_bars(
        type_ax,
        [t.capitalize() for t in types],
        [summary["area_by_type"][t] for t in types],
        [TYPE_COLOURS[t] for t in types],
        "Area by space type",
    )
    floors = building["floors"]
    draw_area_bars(
        floor_ax,
        [floor_label(floor) for floor in floors],
        [summary["area_by_level"][floor["level"]] for floor in floors],
        "#6C9BD2",
        "Area by floor",
    )


def draw_area_bars(
    ax, labels: list[str], areas: list[float], colours, title: str
) -> None:
    """Horizontal bars: long names stay readable and the first item sits on top."""
    bars = ax.barh(labels, areas, color=colours, edgecolor=EDGE_COLOUR)
    ax.bar_label(bars, fmt="%g", fontsize=8, padding=2)
    ax.invert_yaxis()
    ax.set_title(title)
    ax.set_xlabel("Area (m²)")
    ax.margins(x=0.15)  # room for the value labels


def summary_text(building: dict, summary: dict) -> str:
    """Build the text block of totals shown next to the statistics charts."""
    lines = [
        building["name"],
        "",
        f"Floors:        {summary['floor_count']}",
        f"Spaces:        {summary['space_count']}",
        f"Total area:    {summary['total_area']:.2f} m²",
        f"Average space: {summary['average_area']:.2f} m²",
    ]
    if summary["largest"]:
        largest, smallest = summary["largest"], summary["smallest"]
        lines.append(f"Largest:  {largest['name']} ({calculate_area(largest):g} m²)")
        lines.append(f"Smallest: {smallest['name']} ({calculate_area(smallest):g} m²)")

    lines += ["", "Share by type:"]
    for space_type in SPACE_TYPES:
        lines.append(
            f"  {space_type:<12}{summary['percent_by_type'][space_type]:5.1f} %"
        )

    lines += ["", f"Clashes: {summary['clash_count']}"]
    if summary["clash_count"]:
        lines.append(f"Overlap (sum of clash pairs): {summary['overlap_area']:.2f} m²")
        lines.append("(overlapping area is counted")
        lines.append(" in both rooms' totals)")
    return "\n".join(lines)
