import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QApplication,QFrame
import app,project_core
from theme import BG,BRAND,apply_theme,brand_icon

class IndustrialThemeTest(unittest.TestCase):
    def test_navigation_and_original_palette(self):
        qt=QApplication.instance() or QApplication([])
        apply_theme(qt)
        self.assertEqual(qt.palette().color(QPalette.ColorRole.Window).name().upper(),BG)
        self.assertEqual(BRAND,"#E67E22")
        self.assertFalse(brand_icon().isNull())
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            with patch("project_core.CONFIG",root/"settings.json"),patch("app.CONFIG",root/"settings.json"):
                project_core.save_settings(root)
                project_core.save_language("en")
                w=app.App(False);w.resize(1020,680);w.show();qt.processEvents()
                try:
                    self.assertIsNotNone(w.findChild(QFrame,"appHeader"))
                    self.assertIsNotNone(w.findChild(QFrame,"moduleBar"))
                    self.assertEqual(w.pages.currentIndex(),3)
                    self.assertTrue(w.overview_nav.isChecked())
                    for button,index in ((w.projects_nav,0),(w.standards_nav,1),(w.software_nav,2),(w.settings_nav,4),(w.overview_nav,3)):
                        button.click();qt.processEvents()
                        self.assertEqual(w.pages.currentIndex(),index)
                        self.assertTrue(button.isChecked())
                finally:
                    w.close();w.deleteLater();qt.processEvents()
