"""Save and load buildings as human-readable JSON files."""

import json
import os
import tempfile
from pathlib import Path

from building import default_floor_name, validate_building

MAX_ERRORS_SHOWN = 8


def save_building(building: dict, path: str | Path) -> None:
    """Write the building to a JSON file.

    The data goes to a temporary file first, which then replaces the target in
    one step, so a failed save never damages an existing design.
    Raises ValueError for an invalid building and OSError for file problems.
    """
    errors = validate_building(building)
    if errors:
        raise ValueError(format_errors("The building cannot be saved:", errors))

    path = Path(path)
    # allow_nan=False makes json refuse NaN/Infinity instead of writing invalid JSON
    text = json.dumps(building, indent=2, allow_nan=False) + "\n"

    handle, temp_name = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            file.write(text)
        os.replace(temp_name, path)
    except OSError:
        Path(temp_name).unlink(missing_ok=True)
        raise


def load_building(path: str | Path) -> dict:
    """Read and validate a building file and return a clean copy of it.

    Raises OSError if the file cannot be read and ValueError if it is not
    valid JSON or not a valid building. Nothing is returned unless the whole
    file is valid, so the caller's current building is never half-replaced.
    """
    with open(path, encoding="utf-8-sig") as file:  # -sig skips the BOM Notepad adds
        try:
            data = json.load(file)
        except json.JSONDecodeError as error:
            raise ValueError(
                f"The file is not valid JSON (line {error.lineno}, column {error.colno})."
            ) from None
        except RecursionError:
            raise ValueError(
                "The file is nested too deeply to be a building."
            ) from None

    errors = validate_building(data)
    if errors:
        raise ValueError(format_errors("The file is not a valid building:", errors))

    return clean_copy(data)


def clean_copy(data: dict) -> dict:
    """Keep only known fields, store numbers as floats and sort floors by level."""
    floors = []
    for floor in sorted(data["floors"], key=lambda floor: floor["level"]):
        spaces = []
        for space in floor["spaces"]:
            spaces.append(
                {
                    "id": space["id"],
                    "name": space["name"].strip(),
                    "type": space["type"],
                    "width": float(space["width"]),
                    "length": float(space["length"]),
                    "x": float(space["x"]),
                    "y": float(space["y"]),
                }
            )
        floor_name = (floor.get("name") or "").strip() or default_floor_name(
            floor["level"]
        )
        floors.append({"level": floor["level"], "name": floor_name, "spaces": spaces})

    return {
        "schema_version": data["schema_version"],
        "name": data["name"].strip(),
        "floors": floors,
    }


def format_errors(heading: str, errors: list[str]) -> str:
    """Join error messages for a dialog, keeping long lists short."""
    lines = [heading] + ["• " + error for error in errors[:MAX_ERRORS_SHOWN]]
    if len(errors) > MAX_ERRORS_SHOWN:
        lines.append(f"…and {len(errors) - MAX_ERRORS_SHOWN} more problems.")
    return "\n".join(lines)
