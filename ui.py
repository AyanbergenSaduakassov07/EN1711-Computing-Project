"""The main window: menus, building tree, plot area, properties and clash list.

All building data lives in self.building (a plain dict). Every change goes through
building.py, then refresh() redraws everything from that dict, so the screen can
never drift away from the data.
"""

import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

import building as bld
from dialogs import ERROR_COLOUR, NewBuildingDialog, SpaceForm
from geometry import (
    calculate_area,
    clashing_space_ids,
    find_clashes,
    get_bounds,
    suggest_resolution,
    summarise_building,
)
from storage import load_building, save_building
from visualisation import draw_building_3d, draw_floor_plan, draw_statistics

IS_MAC = sys.platform == "darwin"
MOD = "Command" if IS_MAC else "Control"
MOD_LABEL = "Cmd" if IS_MAC else "Ctrl"
VIEWS = [("2D Floor Plan", "plan"), ("3D Building", "3d"), ("Statistics", "stats")]
JSON_TYPES = [("building", "*.json"), ("All files", "*.*")]
DEFAULT_SPACE_SIZE = 4.0
FORM_FIELDS = [
    ("name", "Name"),
    ("type", "Type"),
    ("width", "Width (m)"),
    ("length", "Length (m)"),
    ("x", "X (m)"),
    ("y", "Y (m)"),
]


def form_text(value) -> str:
    """Format a form value as text and drop trailing zeros from floats."""
    # 6.0 shows as "6", 2.5 stays "2.5"
    return f"{value:.15g}" if isinstance(value, float) else str(value)


class BuildingApp:
    """Manage the main window, building data, and views."""

    def __init__(self, root: tk.Tk):
        """Set up the main window with no building open."""
        self.root = root
        self.building = None
        self.file_path = None
        self.unsaved = False
        self.selected_level = None
        self.selected_space_id = None
        self.selected_clash = None
        self.clashes = []
        self.message = ""

        self.view = tk.StringVar(value="plan")
        self.exploded = tk.BooleanVar(value=False)
        self.one_floor_3d = tk.BooleanVar(value=False)
        self.status = tk.StringVar()
        self.form_vars = {field: tk.StringVar() for field, _ in FORM_FIELDS}
        self.form_error = tk.StringVar()

        root.geometry("1280x800")
        root.minsize(1000, 640)
        self.build_menus()
        self.build_layout()
        self.bind_keys()
        root.protocol("WM_DELETE_WINDOW", self.quit_app)
        if IS_MAC:
            root.createcommand("tk::mac::Quit", self.quit_app)
        self.refresh()

    # building the window

    def build_menus(self):
        """Build the menu bar for file, building, view, analysis, and help actions."""
        self.needs_building = []  # (menu, label) items disabled until a building exists
        menubar = tk.Menu(self.root)
        # Each item: (label, command, shortcut key, needs a building). None is a separator.
        file_items = [
            ("New Building…", self.new_building, "N", False),
            ("Open…", self.open_file, "O", False),
            None,
            ("Save", self.save, "S", True),
            ("Save As…", self.save_as, "Shift+S", True),
            ("Export View as PNG…", self.export_png, "E", True),
            None,
            ("Exit", self.quit_app, "Q", False),
        ]
        building_items = [
            ("Building Properties…", self.rename_building, None, True),
            ("Add Floor", self.add_floor, None, True),
            ("Add Space…", self.add_space, "D", True),
            ("Edit Selected Space…", self.edit_space_dialog, None, True),
            ("Remove Selected Space", self.delete_space, None, True),
        ]
        analysis_items = [
            ("Run Clash Detection", self.run_clash_check, "K", True),
            ("View Clash Results", self.view_clash_results, None, True),
            ("Resolve Selected Clash", self.resolve_clash, None, True),
        ]
        help_items = [
            ("How to Use", self.show_help, None, False),
            ("About This Program", self.show_about, None, False),
        ]
        for label, menu in [
            ("File", self.make_menu(menubar, file_items)),
            ("Building", self.make_menu(menubar, building_items)),
            ("View", self.build_view_menu(menubar)),
            ("Analysis", self.make_menu(menubar, analysis_items)),
            ("Help", self.make_menu(menubar, help_items)),
        ]:
            menubar.add_cascade(label=label, menu=menu)
        self.root.config(menu=menubar)

    def make_menu(self, menubar, items: list) -> tk.Menu:
        """Build a menu and track which commands need an open building."""
        menu = tk.Menu(menubar, tearoff=False)
        for item in items:
            if item is None:
                menu.add_separator()
                continue
            label, command, key, needs_building = item
            accelerator = f"{MOD_LABEL}+{key}" if key else None
            menu.add_command(label=label, command=command, accelerator=accelerator)
            if needs_building:
                self.needs_building.append((menu, label))
        return menu

    def build_view_menu(self, menubar) -> tk.Menu:
        """Build the View menu with plot choices and 3D options."""
        menu = tk.Menu(menubar, tearoff=False)
        for label, value in VIEWS:
            menu.add_radiobutton(
                label=label, value=value, variable=self.view, command=self.redraw
            )
        menu.add_separator()
        for label, variable in self.view_options():
            menu.add_checkbutton(label=label, variable=variable, command=self.redraw)
        return menu

    def view_options(self) -> list:
        """Return the labels and settings for the two 3D checkboxes."""
        return [
            ("Exploded 3D", self.exploded),
            ("Selected Floor Only (3D)", self.one_floor_3d),
        ]

    def build_layout(self):
        """Lay out the status bar and the three main panels."""
        ttk.Label(
            self.root,
            textvariable=self.status,
            anchor="w",
            relief="sunken",
            padding=(6, 2),
        ).pack(side="bottom", fill="x")
        panes = ttk.PanedWindow(self.root, orient="horizontal")
        panes.pack(fill="both", expand=True)
        panes.add(self.build_tree_panel(panes), weight=0)
        panes.add(self.build_plot_panel(panes), weight=1)
        panes.add(self.build_side_panel(panes), weight=0)

    def build_tree_panel(self, parent):
        """Build the tree panel for selecting floors and spaces."""
        frame = ttk.Frame(parent, padding=4)
        ttk.Label(frame, text="Building", font=("TkDefaultFont", 12, "bold")).pack(
            anchor="w"
        )
        self.tree = ttk.Treeview(frame, show="tree", selectmode="browse")
        self.tree.column("#0", width=220)
        self.tree.tag_configure("clash", foreground=ERROR_COLOUR)
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)
        return frame

    def build_plot_panel(self, parent):
        """Build the plot panel with view controls and a navigation toolbar."""
        frame = ttk.Frame(parent, padding=4)
        bar = ttk.Frame(frame)
        bar.pack(fill="x")
        for label, value in VIEWS:
            ttk.Radiobutton(
                bar, text=label, value=value, variable=self.view, command=self.redraw
            ).pack(side="left", padx=4)
        for label, variable in self.view_options():
            ttk.Checkbutton(
                bar, text=label, variable=variable, command=self.redraw
            ).pack(side="left", padx=(12, 0))

        self.figure = Figure(figsize=(7, 5), layout="constrained")
        self.canvas = FigureCanvasTkAgg(self.figure, master=frame)
        toolbar_frame = ttk.Frame(frame)
        toolbar_frame.pack(side="bottom", fill="x")
        self.toolbar = NavigationToolbar2Tk(
            self.canvas, toolbar_frame, pack_toolbar=False
        )
        self.toolbar.pack(side="left")
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        self.canvas.mpl_connect("button_press_event", self.on_plan_click)
        return frame

    def build_side_panel(self, parent):
        """Put the space properties and clash list in the side panel."""
        frame = ttk.Frame(parent, padding=4)
        self.build_properties(frame)
        self.build_clash_panel(frame)
        return frame

    def build_properties(self, frame):
        """Build the form for editing or deleting the selected space."""
        props = ttk.LabelFrame(frame, text="Selected space", padding=6)
        props.pack(fill="x")
        self.space_id_label = ttk.Label(props, text="")
        self.space_id_label.grid(row=0, column=0, columnspan=2, sticky="w")
        self.form_widgets = {}
        for row, (field, label) in enumerate(FORM_FIELDS, start=1):
            ttk.Label(props, text=label).grid(row=row, column=0, sticky="w", pady=2)
            if field == "type":
                widget = ttk.Combobox(
                    props,
                    textvariable=self.form_vars[field],
                    values=bld.SPACE_TYPES,
                    width=16,
                )
            else:
                widget = ttk.Entry(props, textvariable=self.form_vars[field], width=18)
            widget.grid(row=row, column=1, sticky="ew", pady=2)
            widget.bind("<Return>", lambda event: self.apply_changes())
            self.form_widgets[field] = widget
        tk.Label(
            props,
            textvariable=self.form_error,
            fg=ERROR_COLOUR,
            justify="left",
            wraplength=230,
        ).grid(row=7, column=0, columnspan=2, sticky="w")
        buttons = ttk.Frame(props)
        buttons.grid(row=8, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        self.apply_button = ttk.Button(
            buttons, text="Apply", command=self.apply_changes
        )
        self.apply_button.pack(side="left")
        self.delete_button = ttk.Button(
            buttons, text="Delete", command=self.delete_space
        )
        self.delete_button.pack(side="left", padx=6)

    def build_clash_panel(self, frame):
        """Build the clash list and its Resolve button."""
        clash_frame = ttk.LabelFrame(frame, text="Clashes", padding=6)
        clash_frame.pack(fill="both", expand=True, pady=(8, 0))
        self.clash_list = ttk.Treeview(
            clash_frame, columns=("floor", "spaces", "area"), show="headings", height=8
        )
        for column, heading, width in [
            ("floor", "Floor", 80),
            ("spaces", "Spaces", 150),
            ("area", "m²", 50),
        ]:
            self.clash_list.heading(column, text=heading)
            self.clash_list.column(column, width=width, stretch=column == "spaces")
        self.clash_list.pack(fill="both", expand=True)
        self.clash_list.bind("<<TreeviewSelect>>", self.on_clash_select)
        ttk.Button(
            clash_frame, text="Resolve Selected Clash", command=self.resolve_clash
        ).pack(fill="x", pady=(4, 0))

    def bind_keys(self):
        """Bind keyboard shortcuts for file actions, editing, and clash checks."""
        keys = {
            "n": self.new_building,
            "o": self.open_file,
            "s": self.save,
            "S": self.save_as,  # Shift makes the key upper case
            "e": self.export_png,
            "d": self.add_space,
            "k": self.run_clash_check,
        }
        if not IS_MAC:
            # On macOS Cmd+Q already goes to tk::mac::Quit; binding it too would quit twice
            keys["q"] = self.quit_app
        for key, command in keys.items():
            self.root.bind_all(
                f"<{MOD}-{key}>",
                lambda event, command=command: self.run_shortcut(command),
            )
        self.root.bind_all("<Delete>", self.on_delete_key)
        self.root.bind_all("<BackSpace>", self.on_delete_key)

    def run_shortcut(self, command):
        """Run a shortcut if its command is available."""
        # Shortcuts for building actions do nothing until a building exists
        if self.building is not None or command in (
            self.new_building,
            self.open_file,
            self.quit_app,
        ):
            command()
        return "break"

    # keeping the screen in step with the data

    def refresh(self):
        """Recompute clashes and redraw every part of the window from self.building."""
        self.clashes = find_clashes(self.building) if self.building else []
        self.check_selection()
        self.refresh_tree()
        self.refresh_form()
        self.refresh_clash_list()
        self.redraw()
        self.refresh_status()

    def check_selection(self):
        """Drop selections that point at floors or spaces that no longer exist."""
        if self.building is None:
            self.selected_level = self.selected_space_id = self.selected_clash = None
            return
        floor, _ = bld.find_space(self.building, self.selected_space_id)
        if floor is None:
            self.selected_space_id = None
        else:
            self.selected_level = floor["level"]
        if bld.get_floor(self.building, self.selected_level) is None:
            self.selected_level = self.building["floors"][0]["level"]
        if self.selected_clash is not None and self.selected_clash >= len(self.clashes):
            self.selected_clash = None

    def refresh_tree(self):
        """Rebuild the floor and space tree and mark spaces involved in clashes."""
        self.tree.delete(*self.tree.get_children())
        if self.building is None:
            return
        in_clash = clashing_space_ids(self.clashes)
        for floor in self.building["floors"]:
            floor_id = f"floor:{floor['level']}"
            text = f"{bld.floor_label(floor)}  ({len(floor['spaces'])} spaces)"
            self.tree.insert("", "end", iid=floor_id, text=text, open=True)
            for space in floor["spaces"]:
                tags = ("clash",) if space["id"] in in_clash else ()
                label = f"{space['id']}  {space['name']}  ({space['type']})"
                self.tree.insert(
                    floor_id, "end", iid=space["id"], text=label, tags=tags
                )
        selected = self.selected_space_id or f"floor:{self.selected_level}"
        self.tree.selection_set(selected)
        self.tree.see(selected)

    def refresh_form(self):
        """Fill the form from the selected space or disable it if none is selected."""
        space = None
        if self.building and self.selected_space_id:
            _, space = bld.find_space(self.building, self.selected_space_id)

        for field, _ in FORM_FIELDS:
            self.form_vars[field].set("" if space is None else form_text(space[field]))
        state = "normal" if space else "disabled"
        for field, widget in self.form_widgets.items():
            widget.configure(state="readonly" if field == "type" and space else state)
        self.apply_button.configure(state=state)
        self.delete_button.configure(state=state)
        if space:
            self.space_id_label.configure(
                text=f"{space['id']} — {calculate_area(space):g} m²"
            )
        else:
            self.space_id_label.configure(
                text="Click a space on the plan or in the tree."
            )
        self.form_error.set("")

    def refresh_clash_list(self):
        """List each clash with its floor, space names, and overlap area."""
        self.clash_list.delete(*self.clash_list.get_children())
        for index, clash in enumerate(self.clashes):
            floor = bld.get_floor(self.building, clash["level"])
            pair = f"{clash['name_a']} ↔ {clash['name_b']}"
            self.clash_list.insert(
                "",
                "end",
                iid=str(index),
                values=(bld.floor_label(floor), pair, f"{clash['area']:.2f}"),
            )
        if self.selected_clash is not None:
            self.clash_list.selection_set(str(self.selected_clash))

    def redraw(self):
        """Redraw the plot for the selected view."""
        self.figure.clear()
        if self.building is None:
            ax = self.figure.add_subplot()
            ax.axis("off")
            ax.text(
                0.5,
                0.5,
                f"No building open.\n\nFile → New Building ({MOD_LABEL}+N)\nor File → Open ({MOD_LABEL}+O)",
                ha="center",
                va="center",
                fontsize=13,
                color="grey",
            )
        elif self.view.get() == "3d":
            draw_building_3d(
                self.figure.add_subplot(projection="3d"),
                self.building,
                self.exploded.get(),
                self.selected_level if self.one_floor_3d.get() else None,
            )
        elif self.view.get() == "stats":
            draw_statistics(
                self.figure, self.building, summarise_building(self.building)
            )
        else:
            draw_floor_plan(
                self.figure.add_subplot(),
                self.building,
                self.selected_level,
                clashes=self.clashes,
                selected_id=self.selected_space_id,
            )
        self.canvas.draw_idle()
        self.toolbar.update()  # forget zoom history from the previous drawing

    def refresh_status(self):
        """Update the status bar, window title, and menu availability."""
        title = "EN1711 Computing Project"
        if self.building is None:
            self.status.set("No building open.")
        else:
            spaces = sum(len(floor["spaces"]) for floor in self.building["floors"])
            area = sum(
                calculate_area(s)
                for floor in self.building["floors"]
                for s in floor["spaces"]
            )
            text = (
                f"{self.building['name']}  |  {len(self.building['floors'])} floors  |  "
                f"{spaces} spaces  |  {area:.2f} m²  |  clashes: {len(self.clashes)}"
            )
            self.status.set(f"{text}  —  {self.message}" if self.message else text)
            name = self.file_path.name if self.file_path else "not saved yet"
            title = f"EN1711 Computing Project — {self.building['name']} ({name}){' *' if self.unsaved else ''}"
        self.root.title(title)
        state = "normal" if self.building else "disabled"
        for menu, label in self.needs_building:
            menu.entryconfigure(label, state=state)

    def changed(self, message: str):
        """Call after every edit: marks unsaved work and redraws."""
        self.unsaved = True
        self.message = message
        # The clash list is rebuilt, so an old row number would point at a different clash
        self.selected_clash = None
        self.refresh()

    # selecting things

    def on_tree_select(self, event=None):
        """Select the floor or space picked in the building tree."""
        selection = self.tree.selection()
        if not selection:
            return
        item = selection[0]
        if item.startswith("floor:"):
            choice = (int(item.split(":")[1]), None)
        else:
            floor, _ = bld.find_space(self.building, item)
            choice = (floor["level"], item)
        # refresh() re-selects the same item, which fires this event again
        if choice == (self.selected_level, self.selected_space_id):
            return
        self.selected_level, self.selected_space_id = choice
        self.selected_clash = None
        if choice[1] is not None:
            self.view.set("plan")
        self.refresh()

    def on_plan_click(self, event):
        """Select the smallest space under the click on the floor plan."""
        # Ignore clicks used for zooming or panning with the toolbar
        if (
            self.building is None
            or self.view.get() != "plan"
            or event.inaxes is None
            or self.toolbar.mode
        ):
            return
        floor = bld.get_floor(self.building, self.selected_level)
        hits = []
        for space in floor["spaces"]:
            left, bottom, right, top = get_bounds(space)
            if left <= event.xdata <= right and bottom <= event.ydata <= top:
                hits.append(space)
        # The smallest room wins, so a cupboard inside a classroom can still be picked
        hit = min(hits, key=calculate_area) if hits else None
        self.selected_space_id = hit["id"] if hit else None
        self.selected_clash = None
        self.refresh()

    def on_clash_select(self, event=None):
        """Show the selected clash on the floor plan."""
        selection = self.clash_list.selection()
        if not selection or int(selection[0]) == self.selected_clash:
            return
        self.selected_clash = int(selection[0])
        clash = self.clashes[self.selected_clash]
        self.selected_level = clash["level"]
        self.selected_space_id = clash["space_b"]
        self.view.set("plan")
        self.message = f"Clash: {clash['name_a']} and {clash['name_b']} overlap by {clash['area']:.2f} m²."
        self.refresh()

    def on_delete_key(self, event):
        """Handle Delete or Backspace outside text fields in the main window."""
        # Backspace inside a text box must still delete text, not the space
        # and keys pressed inside a pop-up dialog belong to that dialog
        if isinstance(event.widget, (tk.Entry, ttk.Entry, ttk.Combobox, tk.Text)):
            return None
        # Tk passes a plain string for internal widgets such as menu copies
        if not hasattr(event.widget, "winfo_toplevel"):
            return None
        if str(event.widget.winfo_toplevel()) != str(self.root):
            return None
        if self.selected_space_id:
            self.delete_space()
        return "break"

    # editing

    def apply_changes(self):
        """Check the side panel values and apply them to the selected space."""
        if not self.selected_space_id:
            return
        texts = {field: var.get() for field, var in self.form_vars.items()}
        try:
            values = bld.parse_space_form(texts)
            self.update_space(self.selected_space_id, values)
        except ValueError as error:
            self.form_error.set(str(error))

    def edit_space_dialog(self):
        """Edit the selected space in a pop-up form; the side panel does the same job."""
        if not self.selected_space_id:
            messagebox.showinfo(
                "Edit space",
                "Select a space in the tree or on the plan first.",
                parent=self.root,
            )
            return
        _, space = bld.find_space(self.building, self.selected_space_id)
        initial = {field: form_text(space[field]) for field, _ in FORM_FIELDS}
        form = SpaceForm(self.root, f"Edit {space['id']}", initial)
        if form.result is None:
            return
        try:
            self.update_space(space["id"], form.result)
        except ValueError as error:
            messagebox.showerror("Edit space", str(error), parent=self.root)

    def update_space(self, space_id: str, values: dict):
        """Raises ValueError and changes nothing if the values are invalid."""
        bld.edit_space(self.building, space_id, values)
        self.changed(f"Updated {space_id}.")

    def delete_space(self):
        """Remove the selected space after asking for confirmation."""
        if not self.selected_space_id:
            return
        _, space = bld.find_space(self.building, self.selected_space_id)
        if not messagebox.askyesno(
            "Delete space", f"Delete {space['id']} ({space['name']})?", parent=self.root
        ):
            return
        bld.remove_space(self.building, space["id"])
        self.selected_space_id = None
        self.changed(f"Deleted {space['id']} {space['name']}.")

    def add_floor(self):
        """Add a floor and show it on the plan."""
        try:
            floor = bld.add_floor(self.building)
        except ValueError as error:
            messagebox.showerror("Add floor", str(error), parent=self.root)
            return
        self.selected_level = floor["level"]
        self.selected_space_id = None
        self.view.set("plan")
        self.changed(f"Added {bld.floor_label(floor)}.")

    def add_space(self):
        """Ask for the space details and add it to the chosen floor."""
        form = SpaceForm(
            self.root,
            "Add Space",
            self.default_space(self.selected_level, "New space"),
            floors=self.building["floors"],
            level=self.selected_level,
        )
        if form.result is None:
            return
        values = form.result
        try:
            space = self.insert_space(values["level"], values)
        except ValueError as error:
            messagebox.showerror("Add space", str(error), parent=self.root)
            return
        self.selected_space_id = space["id"]
        self.changed(f"Added {space['id']} {space['name']}.")

    def insert_space(self, level: int, values: dict) -> dict:
        """Add a space to the given floor and return it."""
        return bld.add_space(
            self.building,
            level,
            values["name"],
            values["type"],
            values["width"],
            values["length"],
            values["x"],
            values["y"],
        )

    def default_space(self, level: int, name: str) -> dict:
        """Form defaults: a 4 x 4 m office just right of the floor's existing spaces."""
        floor = bld.get_floor(self.building, level)
        x = max((get_bounds(space)[2] for space in floor["spaces"]), default=0.0)
        size = f"{DEFAULT_SPACE_SIZE:g}"
        return {
            "name": name,
            "type": "office",
            "width": size,
            "length": size,
            "x": form_text(x),
            "y": "0",
        }

    def rename_building(self):
        """Ask for a new building name and apply it if valid."""
        name = simpledialog.askstring(
            "Rename building",
            "Building name:",
            initialvalue=self.building["name"],
            parent=self.root,
        )
        if name is None:
            return
        try:
            bld.rename_building(self.building, name)
        except ValueError as error:
            messagebox.showerror("Rename building", str(error), parent=self.root)
            return
        self.changed("Building renamed.")

    def resolve_clash(self):
        """Fill the position fields with a suggested move for the selected clash."""
        if self.selected_clash is None:
            messagebox.showinfo(
                "Resolve clash",
                "Select a clash in the Clashes list first.",
                parent=self.root,
            )
            return
        clash = self.clashes[self.selected_clash]
        floor, space_a = bld.find_space(self.building, clash["space_a"])
        _, space_b = bld.find_space(self.building, clash["space_b"])
        others = [
            s for s in floor["spaces"] if s["id"] not in (space_a["id"], space_b["id"])
        ]
        new_position = suggest_resolution(space_a, space_b, others)

        # Fill in the suggested position but let the user check it and press Apply
        self.form_vars["x"].set(form_text(new_position["x"]))
        self.form_vars["y"].set(form_text(new_position["y"]))
        self.form_widgets["x"].focus_set()
        self.message = (
            f"Suggested: move {space_b['name']} to x={form_text(new_position['x'])}, y={form_text(new_position['y'])}. "
            "Edit if needed, then press Apply."
        )
        self.refresh_status()

    # new building wizard

    def new_building(self):
        """Start the wizard to create a building, its floors, and its spaces."""
        if not self.confirm_discard():
            return
        dialog = NewBuildingDialog(self.root, "New Building")
        if dialog.result is None:
            return
        name, space_counts = dialog.result
        self.building = bld.create_building(name)
        for _ in space_counts:
            bld.add_floor(self.building)
        self.file_path = None
        self.selected_level = 0
        self.selected_space_id = self.selected_clash = None
        self.view.set("plan")
        self.changed("Building created.")
        self.run_space_wizard(space_counts)

    def run_space_wizard(self, space_counts: list[int]):
        """Ask for each space floor by floor. Cancel stops early and keeps what was entered."""
        for level, count in enumerate(space_counts):
            floor = bld.get_floor(self.building, level)
            for number in range(1, count + 1):
                title = f"{bld.floor_label(floor)} — space {number} of {count}"
                form = SpaceForm(
                    self.root, title, self.default_space(level, f"Space {number}")
                )
                if form.result is None:
                    self.changed(
                        "Wizard stopped. Add the rest with Building → Add Space."
                    )
                    return
                self.insert_space(level, form.result)
                self.selected_level = level
                self.changed(f"Added {form.result['name']}.")
        self.changed("Building complete. Save it with File → Save.")

    # files

    def open_file(self, path=None):
        """Open a building from the given path or ask the user to pick a file."""
        if not self.confirm_discard():
            return
        path = path or filedialog.askopenfilename(
            title="Open building", filetypes=JSON_TYPES, parent=self.root
        )
        if path:
            self.load_path(path)

    def load_path(self, path) -> bool:
        """Open a file. On any problem the current building stays as it was."""
        try:
            building = load_building(path)
        except (OSError, ValueError) as error:
            messagebox.showerror(
                "Could not open file", f"{path}\n\n{error}", parent=self.root
            )
            return False
        self.building = building
        self.file_path = Path(path)
        self.unsaved = False
        self.selected_level = building["floors"][0]["level"]
        self.selected_space_id = self.selected_clash = None
        self.view.set("plan")
        self.message = f"Opened {self.file_path.name}."
        self.refresh()
        return True

    def save(self) -> bool:
        """Save to the current file or ask for a path on the first save."""
        if self.file_path is None:
            return self.save_as()
        return self.save_to(self.file_path)

    def save_as(self) -> bool:
        """Ask where to save the building and write it there."""
        path = filedialog.asksaveasfilename(
            title="Save building as",
            defaultextension=".json",
            filetypes=JSON_TYPES,
            initialfile=f"{self.building['name']}.json",
            parent=self.root,
        )
        return bool(path) and self.save_to(Path(path))

    def save_to(self, path: Path) -> bool:
        """Write the building to the given path and mark it saved on success."""
        try:
            save_building(self.building, path)
        except (OSError, ValueError) as error:
            messagebox.showerror(
                "Could not save", f"{path}\n\n{error}", parent=self.root
            )
            return False
        self.file_path = path
        self.unsaved = False
        self.message = f"Saved {path.name}."
        self.refresh_status()
        return True

    def export_png(self):
        """Ask where to export the current plot as a PNG."""
        path = filedialog.asksaveasfilename(
            title="Export view as PNG",
            defaultextension=".png",
            filetypes=[("PNG image", "*.png")],
            initialfile=f"{self.building['name']} {self.view.get()}.png",
            parent=self.root,
        )
        if not path:
            return
        try:
            self.figure.savefig(path, dpi=200)
        except (OSError, ValueError) as error:
            messagebox.showerror("Could not export", str(error), parent=self.root)
            return
        self.message = f"Exported {Path(path).name}."
        self.refresh_status()

    def confirm_discard(self) -> bool:
        """True if it is safe to replace or close the current building."""
        if self.building is None or not self.unsaved:
            return True
        answer = messagebox.askyesnocancel(
            "Unsaved changes",
            f"Save changes to {self.building['name']} first?",
            parent=self.root,
        )
        if answer is None:
            return False
        return self.save() if answer else True

    def quit_app(self):
        """Close the window after checking for unsaved changes."""
        if self.confirm_discard():
            self.root.destroy()

    # analysis and help

    def run_clash_check(self):
        """Show the clash count, total overlap, and details for each clash."""
        if not self.clashes:
            messagebox.showinfo(
                "Clash check",
                "No clashes found. Every space is clear.",
                parent=self.root,
            )
            return
        lines = []
        for clash in self.clashes:
            floor = bld.get_floor(self.building, clash["level"])
            lines.append(
                f"{bld.floor_label(floor)}: {clash['name_a']} ({clash['space_a']}) ↔ "
                f"{clash['name_b']} ({clash['space_b']}) — {clash['width']:.2f} × {clash['length']:.2f} m "
                f"= {clash['area']:.2f} m²"
            )
        total = sum(clash["area"] for clash in self.clashes)
        messagebox.showwarning(
            "Clash check",
            f"{len(self.clashes)} clash(es), {total:.2f} m² in total (each clashing pair counted once).\n\n"
            + "\n".join(lines),
            parent=self.root,
        )
        self.view_clash_results()

    def view_clash_results(self):
        """Select the first clash in the Clashes list and show it on the plan."""
        if not self.clashes:
            messagebox.showinfo(
                "Clash results",
                "No clashes found. Every space is clear.",
                parent=self.root,
            )
            return
        self.selected_clash = None  # so on_clash_select treats it as a new choice
        self.clash_list.selection_set("0")
        self.clash_list.focus_set()
        self.on_clash_select()

    def show_help(self):
        """Show basic instructions for using this program."""
        messagebox.showinfo(
            "How to Use This Program",
            "1. File → New Building, or open a file from the examples folder.\n"
            "2. Pick a floor in the tree on the left; click a space to select it.\n"
            "3. Edit the selected space on the right and press Apply.\n"
            "4. Red hatched areas are clashes. Pick one in the Clashes list and press "
            "Resolve Selected Clash for a suggested move.\n"
            "5. Switch to 3D or Statistics above the plot. In 3D, tick Selected Floor "
            "Only to see one floor.\n\n"
            "All sizes are in metres. (x, y) is a space's bottom-left corner.",
            parent=self.root,
        )

    def show_about(self):
        """Show what this program does and which tools it uses."""
        messagebox.showinfo(
            "About This Program",
            "EN1711 Computing Project: BIM spatial structure and clash detection.\n"
            "Python, Tkinter and Matplotlib.",
            parent=self.root,
        )
