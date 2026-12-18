"""Start SpatialStudio. Usage: python main.py [building.json]"""

import sys
import tkinter as tk

from ui import SpatialStudioApp


def main() -> None:
    """Open the window, load a file if one was given on the command line, and run."""
    root = tk.Tk()
    app = SpatialStudioApp(root)
    if len(sys.argv) > 1:
        app.load_path(sys.argv[1])
    root.mainloop()


if __name__ == "__main__":
    main()
