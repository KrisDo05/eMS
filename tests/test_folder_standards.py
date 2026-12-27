import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import tempfile
import unittest
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from i18n import set_language
from project_core import FIELDS, GUIDE_PROFILE, LEGACY_PROFILE, create_project
from standards_ui import FolderStandardsPage, folder_nodes

class StandardBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        set_language("vi")
        self.page = FolderStandardsPage()
        self.page.resize(1080, 760)
        self.page.show()
        self.app.processEvents()

    def tearDown(self):
        self.page.close()
        self.page.deleteLater()
        self.app.processEvents()
        set_language("en")

    def test_both_profiles_match_created_folders(self):
        def paths(nodes, prefix=Path()):
            result = set()
            for node in nodes:
                if node.get("virtual"):
                    continue
                path = prefix / node["name"]
                result.add(path)
                result.update(paths(node["children"], path))
            return result
        data = {field:"Test" for field in FIELDS}
        data.update({"Customer Code":"DEMO", "Project Release Code":"2601"})
        for profile in (GUIDE_PROFILE, LEGACY_PROFILE):
            with self.subTest(profile=profile), tempfile.TemporaryDirectory() as directory:
                project=create_project(Path(directory),data,profile,False)
                actual={path.relative_to(project) for path in project.rglob("*") if path.is_dir()}
                self.assertEqual(actual,paths(folder_nodes(profile)))

    def test_simulation_folder_order(self):
        page=self.page
        page.tree.setCurrentItem(page._items[("PROJECT_ROOT","05_SIM")])
        names=[page.table.item(row,0).text() for row in range(page.table.rowCount())]
        self.assertEqual(names,["05.00_Input_Models","05.01_<phần mềm đã chọn>","05.02_Cycle_Time_Validation","05.03_Simulation_Reports"])
        self.assertIn("Robot_Cycle_Time.xlsx",page.table.item(2,1).text())

    def test_profile_change_and_search(self):
        page=self.page
        self.assertEqual(page.selected_name.text(),"00_COM")
        page.search.setText("05.01")
        self.assertFalse(page.copy_button.isEnabled())
        page.search.setText("no-match-abcdefghijkl")
        self.assertIsNone(page.tree.currentItem())
        page.search.clear()
        self.assertEqual(page.selected_name.text(),"00_COM")
        page.profile_picker.setCurrentIndex(1)
        self.assertEqual(page.selected_name.text(),"00. COM")
        self.assertEqual(page.table.rowCount(),5)

    def test_selection_and_copy(self):
        page=self.page
        item=page.table.item(2,0)
        QTest.mouseDClick(page.table.viewport(),Qt.MouseButton.LeftButton,pos=page.table.visualItemRect(item).center())
        self.app.processEvents()
        self.assertEqual(page.selected_name.text(),"00.02_Document_Register")
        page.copy_path()
        self.assertEqual(self.app.clipboard().text(),r"00_COM\00.02_Document_Register")
        page.collapse_groups()
        self.assertEqual(page.selected_name.text(),"00_COM")

    def test_english_profile_labels(self):
        set_language("en")
        other=FolderStandardsPage()
        self.assertEqual(other.selected_title.text(),"General & project management")
        self.assertIn("Folder contents",other.contents_title.text())
        other.close()

if __name__=="__main__":
    unittest.main()
