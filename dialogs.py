"""Pop-up forms: the new-building wizard start and the add/edit space form.

Both use tkinter.simpledialog.Dialog, which gives OK/Cancel buttons, Enter/Escape
keys and a modal window. validate() keeps the dialog open and shows the problems
in red until the input is correct; result stays None if the user cancels.
"""

import tkinter as tk
from tkinter import simpledialog, ttk

from building import (
    MAX_BUILDING_NAME,
    SPACE_TYPES,
    floor_label,
    parse_floor_count,
    parse_space_counts,
    parse_space_form,
    validate_name,
)

ERROR_COLOUR = "#B00020"


def add_row(master, row: int, label: str, widget) -> None:
    """Place a label and its input widget on the same row."""
    ttk.Label(master, text=label).grid(row=row, column=0, sticky="w", padx=4, pady=3)
    widget.grid(row=row, column=1, sticky="ew", padx=4, pady=3)


def error_label(master, variable, row: int) -> None:
    """Add a red label to display form errors."""
    tk.Label(
        master, textvariable=variable, fg=ERROR_COLOUR, justify="left", wraplength=320
    ).grid(row=row, column=0, columnspan=2, sticky="w", padx=4)


class NewBuildingDialog(simpledialog.Dialog):
    """Ask for the building name, number of floors and spaces per floor.

    result = (name, [spaces on floor 0, spaces on floor 1, ...])
    """

    def body(self, master):
        """Build the fields for the building name, floor count, and space counts."""
        self.name_var = tk.StringVar(value="New Building")
        self.floors_var = tk.StringVar(value="3")
        self.spaces_var = tk.StringVar(value="3")
        self.error_var = tk.StringVar()

        name_entry = ttk.Entry(master, textvariable=self.name_var, width=32)
        add_row(master, 0, "Building name:", name_entry)
        add_row(
            master,
            1,
            "Number of floors:",
            ttk.Entry(master, textvariable=self.floors_var),
        )
        add_row(
            master,
            2,
            "Spaces per floor:",
            ttk.Entry(master, textvariable=self.spaces_var),
        )
        ttk.Label(
            master,
            text='One number for every floor, or one per floor, e.g. "4, 3, 2".',
            foreground="grey",
        ).grid(row=3, column=0, columnspan=2, sticky="w", padx=4)
        error_label(master, self.error_var, 4)
        name_entry.select_range(0, "end")
        return name_entry

    def validate(self):
        """Check the building name and counts and show any errors."""
        errors = validate_name(self.name_var.get(), "Building name", MAX_BUILDING_NAME)
        counts = None
        try:
            floor_count = parse_floor_count(self.floors_var.get())
            counts = parse_space_counts(self.spaces_var.get(), floor_count)
        except ValueError as error:
            errors.append(str(error))

        if errors:
            self.error_var.set("\n".join(errors))
            return False
        self.values = (self.name_var.get().strip(), counts)
        return True

    def apply(self):
        """Store the checked name and space counts as the dialog result."""
        self.result = self.values


class SpaceForm(simpledialog.Dialog):
    """Enter or change one space. Pass floors to also let the user pick the floor.

    result = {"name", "type", "width", "length", "x", "y"} plus "level" when floors is given.
    """

    def __init__(self, parent, title: str, initial: dict, floors=None, level=None):
        """Set the starting values and floor choices before opening the form."""
        # simpledialog.Dialog builds the window inside __init__, so set fields first
        self.initial = initial
        self.floors = floors or []
        self.level = level
        super().__init__(parent, title)

    def body(self, master):
        """Build the fields for a space and add a floor picker when needed."""
        self.vars = {
            field: tk.StringVar(value=str(value))
            for field, value in self.initial.items()
        }
        self.floor_var = tk.StringVar()
        self.error_var = tk.StringVar()
        row = 0

        if self.floors:
            # The level in front keeps labels unique even if two floors share a name
            labels = [
                f"{floor['level']}: {floor_label(floor)}" for floor in self.floors
            ]
            levels = [floor["level"] for floor in self.floors]
            position = levels.index(self.level) if self.level in levels else 0
            self.floor_var.set(labels[position])
            self.floor_box = ttk.Combobox(
                master, textvariable=self.floor_var, values=labels, state="readonly"
            )
            add_row(master, row, "Floor:", self.floor_box)
            row += 1

        name_entry = ttk.Entry(master, textvariable=self.vars["name"], width=28)
        add_row(master, row, "Name:", name_entry)
        type_box = ttk.Combobox(
            master, textvariable=self.vars["type"], values=SPACE_TYPES, state="readonly"
        )
        add_row(master, row + 1, "Type:", type_box)
        for offset, (field, label) in enumerate(
            [
                ("width", "Width (m):"),
                ("length", "Length (m):"),
                ("x", "X (m):"),
                ("y", "Y (m):"),
            ]
        ):
            add_row(
                master,
                row + 2 + offset,
                label,
                ttk.Entry(master, textvariable=self.vars[field]),
            )
        ttk.Label(
            master,
            text="(x, y) is the bottom-left corner of the space.",
            foreground="grey",
        ).grid(row=row + 6, column=0, columnspan=2, sticky="w", padx=4)
        error_label(master, self.error_var, row + 7)

        name_entry.select_range(0, "end")
        return name_entry

    def validate(self):
        """Check the space fields and record the chosen floor if one is shown."""
        try:
            values = parse_space_form(
                {field: var.get() for field, var in self.vars.items()}
            )
        except ValueError as error:
            self.error_var.set(str(error))
            return False

        if self.floors:
            values["level"] = self.floors[self.floor_box.current()]["level"]
        self.values = values
        return True

    def apply(self):
        """Store the checked space details as the dialog result."""
        self.result = self.values
