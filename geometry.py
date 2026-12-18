"""Geometry of rectangular spaces: areas, overlaps, clash detection and building statistics.

Every space is an axis-aligned rectangle whose (x, y) is its bottom-left corner:
left = x, right = x + width, bottom = y, top = y + length.
"""

from itertools import combinations

from building import SPACE_TYPES

# Overlaps thinner than this (in metres) are treated as touching, not clashing.
# It absorbs floating-point noise such as 0.1 + 0.2 = 0.30000000000000004.
EPSILON = 1e-9


def calculate_area(space: dict) -> float:
    """Floor area in m²."""
    return space["width"] * space["length"]


def calculate_perimeter(space: dict) -> float:
    """Perimeter in m."""
    return 2 * (space["width"] + space["length"])


def get_bounds(space: dict) -> tuple[float, float, float, float]:
    """Return (left, bottom, right, top) of a space."""
    return (
        space["x"],
        space["y"],
        space["x"] + space["width"],
        space["y"] + space["length"],
    )


def calculate_overlap(a: dict, b: dict) -> dict | None:
    """Return the rectangle shared by two spaces, or None if they do not overlap."""
    a_left, a_bottom, a_right, a_top = get_bounds(a)
    b_left, b_bottom, b_right, b_top = get_bounds(b)

    # The shared region starts at the larger left edge and ends at the smaller right edge
    left = max(a_left, b_left)
    right = min(a_right, b_right)
    bottom = max(a_bottom, b_bottom)
    top = min(a_top, b_top)

    width = right - left
    length = top - bottom

    # Rooms that only touch at an edge or corner give 0 here, separate rooms give < 0
    if width <= EPSILON or length <= EPSILON:
        return None

    return {
        "x": left,
        "y": bottom,
        "width": width,
        "length": length,
        "area": width * length,
    }


def find_floor_clashes(floor: dict) -> list[dict]:
    """Compare every pair of spaces on one floor and return each overlap found."""
    clashes = []
    # combinations gives each pair once: n spaces -> n(n-1)/2 pairs
    for a, b in combinations(floor["spaces"], 2):
        overlap = calculate_overlap(a, b)
        if overlap is not None:
            clash = {
                "level": floor["level"],
                "space_a": a["id"],
                "space_b": b["id"],
                "name_a": a["name"],
                "name_b": b["name"],
            }
            clash.update(overlap)
            clashes.append(clash)
    return clashes


def find_clashes(building: dict) -> list[dict]:
    """Clashes on every floor. Spaces on different floors are never compared."""
    clashes = []
    for floor in building["floors"]:
        clashes.extend(find_floor_clashes(floor))
    return clashes


def clashing_space_ids(clashes: list[dict]) -> set[str]:
    """IDs of all spaces involved in at least one clash."""
    ids = set()
    for clash in clashes:
        ids.add(clash["space_a"])
        ids.add(clash["space_b"])
    return ids


def summarise_building(building: dict) -> dict:
    """Area statistics for the whole building.

    Areas are summed room areas. Where rooms clash, the same floor region is
    counted more than once, so overlap_area is reported alongside.
    """
    spaces = []
    area_by_level = {}
    for floor in building["floors"]:
        spaces.extend(floor["spaces"])
        area_by_level[floor["level"]] = sum(
            calculate_area(space) for space in floor["spaces"]
        )

    area_by_type = {space_type: 0.0 for space_type in SPACE_TYPES}
    for space in spaces:
        area_by_type[space["type"]] += calculate_area(space)

    total_area = sum(area_by_type.values())
    percent_by_type = {}
    for space_type, area in area_by_type.items():
        percent_by_type[space_type] = area / total_area * 100 if total_area > 0 else 0.0

    clashes = find_clashes(building)
    return {
        "floor_count": len(building["floors"]),
        "space_count": len(spaces),
        "total_area": total_area,
        "area_by_level": area_by_level,
        "area_by_type": area_by_type,
        "percent_by_type": percent_by_type,
        "largest": max(spaces, key=calculate_area) if spaces else None,
        "smallest": min(spaces, key=calculate_area) if spaces else None,
        "average_area": total_area / len(spaces) if spaces else 0.0,
        "clash_count": len(clashes),
        "overlap_area": sum(clash["area"] for clash in clashes),
    }


def suggest_resolution(a: dict, b: dict, others: list[dict] | None = None) -> dict:
    """Smallest move of space b (left, right, down or up) that ends its clash with a.

    Returns the new {"x", "y"} for b. For Office A (0,0 6x4) and Storage B (4,2 4x3)
    this is {"x": 6, "y": 2}: 2 m to the right. Moves that would land b on one of
    the other spaces on the floor are skipped, if a free move exists.
    """
    a_left, a_bottom, a_right, a_top = get_bounds(a)
    b_left, b_bottom, b_right, b_top = get_bounds(b)
    moves = [
        (a_right - b_left, {"x": a_right, "y": b["y"]}),  # right
        (b_right - a_left, {"x": a_left - b["width"], "y": b["y"]}),  # left
        (a_top - b_bottom, {"x": b["x"], "y": a_top}),  # up
        (b_top - a_bottom, {"x": b["x"], "y": a_bottom - b["length"]}),  # down
    ]
    # sorted is stable, so right still wins a tie
    moves.sort(key=lambda move: move[0])
    for _, position in moves:
        moved = {**b, **position}
        if not any(calculate_overlap(moved, other) for other in others or []):
            return position
    return moves[0][1]  # every direction is blocked, so fall back to the shortest
