"""Debug dock visibility actions in the scene and part editors."""
import unittest

from PySide6.QtWidgets import QApplication, QPlainTextEdit

from simuo.ui.parts.part_editor import PartEditor
from tests.support import create_scene_window


class DebugMenuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_part_editor_view_menu_toggles_debug_dock(self):
        editor = PartEditor()
        editor.dirty = False
        self.addCleanup(editor.close)
        editor.show()
        self.app.processEvents()

        view_menu = next(
            action.menu()
            for action in editor.menuBar().actions()
            if action.text() == "View"
        )
        debug_action = next(action for action in view_menu.actions() if action.text() == "Debug")

        self.assertIsInstance(editor.debugDock.widget(), QPlainTextEdit)
        self.assertTrue(editor.debugDock.widget().isReadOnly())
        self.assertFalse(editor.debugDock.isHidden())

        debug_action.trigger()
        self.assertTrue(editor.debugDock.isHidden())
        self.assertFalse(debug_action.isChecked())

        debug_action.trigger()
        self.assertFalse(editor.debugDock.isHidden())
        self.assertTrue(debug_action.isChecked())

    def test_scene_editor_window_menu_toggles_debug_dock(self):
        editor = create_scene_window()
        self.addCleanup(editor.close)

        debug_action = next(
            action for action in editor.windowMenu.actions() if action.text() == "Debug"
        )

        self.assertTrue(editor.debugDock.isHidden())
        debug_action.trigger()
        self.assertFalse(editor.debugDock.isHidden())
        self.assertTrue(debug_action.isChecked())

        debug_action.trigger()
        self.assertTrue(editor.debugDock.isHidden())
        self.assertFalse(debug_action.isChecked())


if __name__ == "__main__":
    unittest.main()
