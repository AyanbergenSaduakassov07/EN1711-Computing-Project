"""Geometry of rectangular spaces: area, perimeter (clash detection added in Phase 4)."""


def calculate_area(space: dict) -> float:
    """Floor area in m²."""
    return space["width"] * space["length"]


def calculate_perimeter(space: dict) -> float:
    """Perimeter in m."""
    return 2 * (space["width"] + space["length"])
