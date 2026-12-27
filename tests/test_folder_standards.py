"""Check that the standards browser stays in sync with actual projects."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import tempfile
import unittest
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from project_core import FIELDS, TREE, create_project
from standards_ui import FolderStandardsPage, folder_nodes


class StandardBrowserTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.page = FolderStandardsPage()
        self.page.resize(1080, 760)
        self.page.show()
        self.app.processEvents()

    def tearDown(self):
        self.page.close()
        self.page.deleteLater()
        self.app.processEvents()

    def test_names_match_generated_folders(self):
        def paths(nodes, parent=Path()):
            result = set()
            for node in nodes:
                path = parent / node["name"]
                result.add(path)
                result.update(paths(node["children"], path))
            return result

        data = {field: "Test" for field in FIELDS}
        data.update({"Customer Code": "DEMO", "Project Release Code": "2601"})
        with tempfile.TemporaryDirectory() as directory:
            project = create_project(Path(directory), data)
            actual = {path.relative_to(project) for path in project.rglob("*") if path.is_dir()}
            self.assertEqual(actual, paths(folder_nodes()))

    def test_selection_and_expand_collapse(self):
        page = self.page
        self.assertEqual(page.selected_name.text(), "00. COM")
        self.assertEqual(page.table.rowCount(), len(TREE["00. COM"]))
        page.tree.expandAll()
        self.assertTrue(page._items[("PROJECT_ROOT", "10. SITE", "10.06. Site Management")].isExpanded())
        page.collapse_groups()
        self.assertTrue(page.root_item.isExpanded())
        self.assertFalse(page.root_item.child(0).isExpanded())
        page.open_table_folder(0, 0)
        self.assertEqual(page.selected_name.text(), "00.00. Project Info")
        self.assertFalse(page.table.isVisible())
        page.copy_path()
        self.assertEqual(self.app.clipboard().text(), r"00. COM\00.00. Project Info")

    def test_search_and_clear(self):
        page = self.page
        initial = page.tree.currentItem()
        page.search.setText("daily report")
        self.assertEqual(page.selected_name.text(), "Daily Report")
        self.assertTrue(page.table.isHidden())
        page.search.setText("not-a-folder-123")
        self.assertEqual(page.selected_name.text(), "Không tìm thấy thư mục")
        self.assertFalse(page.copy_button.isEnabled())
        page.search.clear()
        self.assertEqual(page.tree.currentItem(), initial)
        page.search.setText("lap dat")
        self.assertFalse(page._items[("PROJECT_ROOT", "10. SITE")].isHidden())

    def test_table_double_click_navigates(self):
        page = self.page
        rect = page.table.visualItemRect(page.table.item(2, 0))
        QTest.mouseDClick(page.table.viewport(), Qt.MouseButton.LeftButton, pos=rect.center())
        self.app.processEvents()
        self.assertEqual(page.selected_name.text(), "00.02. Meeting Records")


if __name__ == "__main__":
    unittest.main()
