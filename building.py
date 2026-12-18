"""Building data model: create, edit and validate buildings, floors and spaces.

A building is a plain dict with the same shape as the saved JSON file:
building -> "floors" (list) -> "spaces" (list). Coordinates are metres and
(x, y) is the bottom-left corner of each rectangular space.
"""

import math

SCHEMA_VERSION = 1
SPACE_TYPES = ("residential", "office", "education", "toilet", "storage")
SPACE_FIELDS = ("name", "type", "width", "length", "x", "y")
MAX_BUILDING_NAME = 80
MAX_FLOOR_NAME = 40
MAX_SPACE_NAME = 40
MAX_FLOORS = 20
MAX_SPACES_PER_FLOOR = 50
MAX_SIZE = 1_000_000  # metres; keeps sums such as x + width from overflowing


# creating and changing a building


def create_building(name: str) -> dict:
    """Return a new building with no floors."""
    errors = validate_name(name, "Building name", MAX_BUILDING_NAME)
    if errors:
        raise ValueError("\n".join(errors))
    return {"schema_version": SCHEMA_VERSION, "name": name.strip(), "floors": []}


def rename_building(building: dict, name: str) -> None:
    """Change the building's name after checking it is valid."""
    errors = validate_name(name, "Building name", MAX_BUILDING_NAME)
    if errors:
        raise ValueError("\n".join(errors))
    building["name"] = name.strip()


def add_floor(building: dict, name: str | None = None) -> dict:
    """Add a floor one level above the current top floor and return it."""
    if len(building["floors"]) >= MAX_FLOORS:
        raise ValueError(f"A building can have at most {MAX_FLOORS} floors.")
    levels = [floor["level"] for floor in building["floors"]]
    level = max(levels) + 1 if levels else 0

    if name:
        errors = validate_name(name, "Floor name", MAX_FLOOR_NAME)
        if errors:
            raise ValueError("\n".join(errors))
        name = name.strip()
    else:
        name = default_floor_name(level)

    floor = {"level": level, "name": name, "spaces": []}
    building["floors"].append(floor)
    return floor


def add_space(
    building: dict,
    level: int,
    name: str,
    space_type: str,
    width: float,
    length: float,
    x: float,
    y: float,
) -> dict:
    """Validate a new space, give it an ID and add it to the given floor."""
    floor = get_floor(building, level)
    if floor is None:
        raise ValueError(f"Floor {level} does not exist.")
    if len(floor["spaces"]) >= MAX_SPACES_PER_FLOOR:
        raise ValueError(f"A floor can have at most {MAX_SPACES_PER_FLOOR} spaces.")

    space = build_space(next_space_id(floor), name, space_type, width, length, x, y)
    floor["spaces"].append(space)
    return space


def edit_space(building: dict, space_id: str, changes: dict) -> dict:
    """Apply changes such as {"width": 5} to a space.

    All values are checked before anything is written, so a failed edit
    leaves the space exactly as it was.
    """
    _, space = find_space(building, space_id)
    if space is None:
        raise ValueError(f"Space {space_id} does not exist.")

    unknown = [key for key in changes if key not in SPACE_FIELDS]
    if unknown:
        raise ValueError(f"These fields cannot be changed: {', '.join(unknown)}.")

    merged = dict(space)
    merged.update(changes)
    checked = build_space(
        space_id,
        merged["name"],
        merged["type"],
        merged["width"],
        merged["length"],
        merged["x"],
        merged["y"],
    )
    # Update the existing dict so anything holding it sees the new values
    space.update(checked)
    return space


def remove_space(building: dict, space_id: str) -> dict:
    """Remove a space from its floor and return it."""
    floor, space = find_space(building, space_id)
    if floor is None or space is None:
        raise ValueError(f"Space {space_id} does not exist.")
    floor["spaces"].remove(space)
    return space


def build_space(
    space_id: str,
    name: str,
    space_type: str,
    width: float,
    length: float,
    x: float,
    y: float,
) -> dict:
    """Return a new validated space dict, or raise ValueError listing every problem."""
    if isinstance(name, str):
        name = name.strip()
    if isinstance(space_type, str):
        space_type = space_type.strip().lower()

    errors = validate_space_fields(name, space_type, width, length, x, y)
    if errors:
        raise ValueError("\n".join(errors))

    return {
        "id": space_id,
        "name": name,
        "type": space_type,
        "width": float(width),
        "length": float(length),
        "x": float(x),
        "y": float(y),
    }


# looking things up


def get_floor(building: dict, level: int) -> dict | None:
    """Return the floor with this level, or None."""
    for floor in building["floors"]:
        if floor["level"] == level:
            return floor
    return None


def find_space(building: dict, space_id: str) -> tuple[dict | None, dict | None]:
    """Return (floor, space) for a space ID, or (None, None) if not found."""
    for floor in building["floors"]:
        for space in floor["spaces"]:
            if space["id"] == space_id:
                return floor, space
    return None, None


def next_space_id(floor: dict) -> str:
    """Return the next free ID on a floor, e.g. F0-S004 after F0-S003."""
    highest = 0
    for space in floor["spaces"]:
        number = int(space["id"].split("-S")[1])
        highest = max(highest, number)
    return f"F{floor['level']}-S{highest + 1:03d}"


def default_floor_name(level: int) -> str:
    """Name used when a floor has none: level 0 is the ground floor."""
    return "Ground floor" if level == 0 else f"Level {level}"


def floor_label(floor: dict) -> str:
    """Name shown to the user for a floor."""
    return floor.get("name") or default_floor_name(floor["level"])


# validation


def parse_number(text: str, field: str) -> float:
    """Turn user input into a finite float, or raise ValueError naming the field."""
    if not text.strip():
        raise ValueError(f"{field} is required.")
    try:
        value = float(text)
    except ValueError:
        raise ValueError(f"{field} must be a number, e.g. 4.5.") from None
    # float() happily accepts "nan" and "inf"
    if not math.isfinite(value):
        raise ValueError(f"{field} must be a finite number.")
    return value


NUMBER_LABELS = {"width": "Width", "length": "Length", "x": "X", "y": "Y"}


def parse_space_form(texts: dict) -> dict:
    """Turn the text typed into a space form into checked values.

    Raises ValueError listing every problem at once, so the user can fix them together.
    """
    values = {"name": texts["name"].strip(), "type": texts["type"].strip().lower()}
    errors = []
    for field, label in NUMBER_LABELS.items():
        try:
            values[field] = parse_number(texts[field], label)
        except ValueError as error:
            errors.append(str(error))
            values[field] = 1.0  # placeholder so the other checks can still run

    errors += validate_space_fields(
        values["name"],
        values["type"],
        values["width"],
        values["length"],
        values["x"],
        values["y"],
    )
    if errors:
        raise ValueError("\n".join(errors))
    return values


def parse_floor_count(text: str) -> int:
    """Read the number of floors for a new building (1 to MAX_FLOORS)."""
    text = text.strip()
    if not text.isdecimal() or not 1 <= int(text) <= MAX_FLOORS:
        raise ValueError(
            f"Number of floors must be a whole number from 1 to {MAX_FLOORS}."
        )
    return int(text)


def parse_space_counts(text: str, floor_count: int) -> list[int]:
    """Read "4" (same on every floor) or "4, 3, 2" (one per floor) into a list of counts."""
    parts = [part.strip() for part in text.split(",")]
    if len(parts) == 1:
        parts = parts * floor_count
    if len(parts) != floor_count:
        raise ValueError(
            f"Enter one number for all floors, or {floor_count} numbers separated by commas."
        )

    counts = []
    for part in parts:
        if not part.isdecimal() or int(part) > MAX_SPACES_PER_FLOOR:
            raise ValueError(
                f"Spaces per floor must be whole numbers from 0 to {MAX_SPACES_PER_FLOOR}."
            )
        counts.append(int(part))
    return counts


def is_finite_number(value) -> bool:
    """True for a real int or float that is not NaN or infinity."""
    # bool is a subclass of int in Python, so True would otherwise count as 1
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        # A huge whole number in a file (e.g. 400 digits) cannot become a float
        return False


def validate_name(value, label: str, max_length: int) -> list[str]:
    """Check a name is non-empty text within the length limit; return the problems."""
    if not isinstance(value, str) or not value.strip():
        return [f"{label} is required."]
    if len(value.strip()) > max_length:
        return [f"{label} must be at most {max_length} characters."]
    return []


def validate_space_fields(name, space_type, width, length, x, y) -> list[str]:
    """Return a list of problems with these space values (empty list = valid)."""
    errors = validate_name(name, "Space name", MAX_SPACE_NAME)

    if space_type not in SPACE_TYPES:
        errors.append(f"Type must be one of: {', '.join(SPACE_TYPES)}.")

    for label, value in (("Width", width), ("Length", length)):
        if not is_finite_number(value):
            errors.append(f"{label} must be a finite number.")
        elif not 0 < value <= MAX_SIZE:
            errors.append(f"{label} must be greater than 0 and at most {MAX_SIZE:,}.")

    for label, value in (("X", x), ("Y", y)):
        if not is_finite_number(value):
            errors.append(f"{label} must be a finite number.")
        elif abs(value) > MAX_SIZE:
            errors.append(f"{label} must be between -{MAX_SIZE:,} and {MAX_SIZE:,}.")

    return errors


def validate_building(data) -> list[str]:
    """Check data loaded from a file. Returns every problem found (empty list = valid)."""
    if not isinstance(data, dict):
        return ["The file does not contain a building."]

    errors = []
    version = data.get("schema_version")
    if isinstance(version, bool) or version != SCHEMA_VERSION:
        errors.append(
            f"Unsupported schema version {version!r} (expected {SCHEMA_VERSION})."
        )

    errors += validate_name(data.get("name"), "Building name", MAX_BUILDING_NAME)

    floors = data.get("floors")
    if not isinstance(floors, list) or not floors:
        errors.append("The building must have at least one floor.")
        return errors
    if len(floors) > MAX_FLOORS:
        errors.append(f"A building can have at most {MAX_FLOORS} floors.")

    seen_levels = set()
    for position, floor in enumerate(floors):
        errors += validate_floor(floor, position)
        level = floor.get("level") if isinstance(floor, dict) else None
        if isinstance(level, int):
            if level in seen_levels:
                errors.append(f"Duplicate floor level {level}.")
            seen_levels.add(level)

    return errors


def validate_floor(floor, position: int) -> list[str]:
    """Check one floor and its spaces. Duplicate levels are checked by validate_building."""
    where = f"Floor {position + 1}"
    if not isinstance(floor, dict):
        return [f"{where} is not a valid floor."]

    errors = []
    level = floor.get("level")
    if isinstance(level, bool) or not isinstance(level, int):
        errors.append(f"{where}: level must be a whole number.")

    # Floor names are optional; a default like "Level 2" is used when empty
    name = floor.get("name") or ""
    if not isinstance(name, str) or len(name.strip()) > MAX_FLOOR_NAME:
        errors.append(
            f"{where}: name must be text of at most {MAX_FLOOR_NAME} characters."
        )

    spaces = floor.get("spaces")
    if not isinstance(spaces, list):
        errors.append(f"{where}: spaces must be a list.")
        return errors
    if len(spaces) > MAX_SPACES_PER_FLOOR:
        errors.append(f"{where}: at most {MAX_SPACES_PER_FLOOR} spaces per floor.")
        return errors

    seen_ids = set()
    for space in spaces:
        errors += validate_space(space, level, where)
        space_id = space.get("id") if isinstance(space, dict) else None
        if isinstance(space_id, str):
            if space_id in seen_ids:
                errors.append(f"{where}: Duplicate space id {space_id}.")
            seen_ids.add(space_id)

    return errors


def validate_space(space, level, where: str) -> list[str]:
    """Check one stored space, including that its ID matches its floor."""
    if not isinstance(space, dict):
        return [f"{where}: every space must be an object."]

    missing = [field for field in ("id",) + SPACE_FIELDS if field not in space]
    if missing:
        return [f"{where}: a space is missing {', '.join(missing)}."]

    errors = []
    space_id = space["id"]
    prefix = f"F{level}-S"
    # IDs must look like F0-S001 so next_space_id can read the number back
    if not (
        isinstance(space_id, str)
        and space_id.startswith(prefix)
        and space_id[len(prefix) :].isdecimal()
    ):
        errors.append(f"{where}: space id {space_id!r} should look like {prefix}001.")

    problems = validate_space_fields(
        space["name"],
        space["type"],
        space["width"],
        space["length"],
        space["x"],
        space["y"],
    )
    errors += [f"{where}, {space_id}: {problem}" for problem in problems]
    return errors
