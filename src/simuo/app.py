"""Entry point for the SimuO application.

This module decides whether the user starts a new scene or imports an existing
one, then launches the main window.
"""

import argparse
import os
import sys
from pathlib import Path

# The camera uses pointer warping, which requires X11 (or XWayland).
# Respect an explicitly selected Qt backend.
if sys.platform.startswith("linux") and os.environ.get("DISPLAY"):
    os.environ.setdefault("QT_QPA_PLATFORM", "xcb")

import customtkinter as ctk
from simuo.ui.startup import showStartMenu
from simuo.ui.scene_window import App
from simuo.resources.paths import resource_path


def startup_menu():
    """Run the modal Tk startup chooser and destroy its hidden root after selection or
    closure.

    Returns:
        tuple: (action, filepath), with None values when no action/path was chosen.
    """
    root = ctk.CTk()

    root.withdraw()

    startup = {
        "action": None,
        "filepath": None
    }

    def new_project():
        """Record the startup choice to create an empty scene in the enclosing result
        dictionary.

        Returns:
            None. Mutates captured startup state.
        """
        startup["action"] = "new"

    def import_project(filepath):
        """Record the chosen scene path and import action in the enclosing startup state.

        Args:
            filepath (str or Path): Selected scene or part file path.

        Returns:
            None. Mutates captured startup state.
        """
        startup["action"] = "import"
        startup["filepath"] = filepath

    def new_part():
        """Record the startup choice to create a new editable part.

        Returns:
            None. Mutates captured startup state.
        """
        startup["action"] = "new_part"

    def open_part(filepath):
        """Record the chosen part path and open-part action in the enclosing startup state.

        Args:
            filepath (str or Path): Selected scene or part file path.

        Returns:
            None. Mutates captured startup state.
        """
        startup["action"] = "open_part"
        startup["filepath"] = filepath

    logo_path = resource_path("Images", "simuo_logo.png")

    menu = showStartMenu(
        parent=root,
        logo_path=logo_path,
        on_new=new_project,
        on_import=import_project,
        on_new_part=new_part,
        on_open_part=open_part,
    )

    # Wait until the startup menu closes.
    root.wait_window(menu)

    root.destroy()

    return (
        startup["action"],
        startup["filepath"]
    )


def main():
    """Parse command-line options, choose the scene/part editor or startup menu, and start
    the selected application.

    Returns:
        int or None: Editor event-loop exit code, or None if the startup chooser was
        closed without a selection.
    """
    parser = argparse.ArgumentParser(description="SimuO scene and part editors")
    parser.add_argument("project", nargs="?", help=".simuO scene or .simuOPart to open")
    parser.add_argument("--new", action="store_true", help="open a new scene directly")
    parser.add_argument("--part-editor", action="store_true", help="open the part sketch editor (optionally supply a .simuOPart)")
    parser.add_argument("--check-physics", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.check_physics:
        return check_physics()
    if args.part_editor:
        action,filepath = "open_part" if args.project else "new_part",args.project
    elif args.project and Path(args.project).suffix.lower()==".simuopart":
        action,filepath = "open_part",args.project
    elif args.project:
        action, filepath = "import", args.project
    elif args.new:
        action, filepath = "new", None
    else:
        action, filepath = startup_menu()

    if action is None:
        return

    if action in ("new_part","open_part"):
        from simuo.ui.parts.part_editor import run_part_editor
        return run_part_editor(filepath)

    if action == "new":
        print("Creating new SimuO build")

        app = App()

    elif action == "import":
        print("Opening project:", filepath)

        app = App(projectPath=filepath)
    return app.run()


def check_physics():
    """Exercise the bundled part loader and native solver without opening a window."""
    from simuo.physics.physics_world import PhysicsWorld
    from simuo.project.scene import Scene, SceneObject

    scene = Scene()
    part = SceneObject(meshPath=resource_path("Assets", "aluminum_cube.simuOPart"))
    part.body_type = "dynamic"
    part.velocity = [0, 0, 0]
    scene.addObject(part)
    world = PhysicsWorld(scene, floor=False)
    try:
        world.step()
        velocity = world.scene.objects[0].velocity[1]
        if abs(velocity - world.gravity * world.dt) <= 1e-6:
            print("Physics check passed")
            return 0
        print(f"Physics check failed: unexpected vertical velocity {velocity}", file=sys.stderr)
        return 1
    finally:
        world.close()
