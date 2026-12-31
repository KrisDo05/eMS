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
        self.assertEqual(BRAND,"#12887F")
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

    def test_theme_switch_persistence_and_compact_navigation(self):
        from theme import appearance,themed_color
        from i18n import language
        qt=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);config=root/"settings.json"
            with patch("project_core.CONFIG",config),patch("app.CONFIG",config):
                project_core.save_settings(root);project_core.save_language("vi")
                w=app.App(False);w.show();qt.processEvents()
                try:
                    w.projects_nav.click()
                    w.search.setText("example")
                    w.theme_choice.setCurrentIndex(w.theme_choice.findData("dark"))
                    qt.processEvents()
                    self.assertEqual(appearance(),"dark")
                    self.assertEqual(project_core.load_appearance(),"dark")
                    self.assertEqual(w.pages.currentIndex(),0)
                    self.assertEqual(w.search.text(),"example")
                    self.assertEqual(w.root,root)
                    self.assertEqual(language(),"vi")
                    self.assertEqual(qt.palette().color(QPalette.ColorRole.Window).name().upper(),themed_color("#F2F0ED"))
                    w.resize(1020,680);qt.processEvents()
                    self.assertEqual(w.rail.width(),66)
                    self.assertTrue(w.customers_nav.toolTip())
                    w.customers_nav.click();qt.processEvents()
                    self.assertEqual(w.pages.currentIndex(),5)
                    w.theme_choice.setCurrentIndex(w.theme_choice.findData("light"));qt.processEvents()
                    self.assertEqual(w.pages.currentIndex(),5)
                    self.assertEqual(project_core.load_appearance(),"light")
                    w.resize(1440,850);qt.processEvents()
                    self.assertEqual(w.rail.width(),216)
                    self.assertTrue(w.customers_nav.text())
                finally:
                    w.close();w.deleteLater();qt.processEvents();apply_theme(qt)
