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
from folder_guidance import guidance_for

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
        self.assertFalse(page.guide_tabs.isTabVisible(1))
        self.assertEqual(page.guide_values["purpose"].text(), "")
        page.search.clear()
        self.assertEqual(page.selected_name.text(),"00_COM")
        page.profile_picker.setCurrentIndex(1)
        self.assertEqual(page.selected_name.text(),"00. COM")
        self.assertEqual(page.table.rowCount(),5)

    def test_selection_and_copy(self):
        page=self.page
        page.guide_tabs.setCurrentIndex(1)
        self.app.processEvents()
        item=page.table.item(2,0)
        QTest.mouseDClick(page.table.viewport(),Qt.MouseButton.LeftButton,pos=page.table.visualItemRect(item).center())
        self.app.processEvents()
        self.assertEqual(page.selected_name.text(),"00.02_Document_Register")
        page.copy_path()
        self.assertEqual(self.app.clipboard().text(),r"00_COM\00.02_Document_Register")
        page.collapse_groups()
        self.assertEqual(page.selected_name.text(),"00_COM")

    def test_all_folders_have_explicit_bilingual_guidance(self):
        for index in range(self.page.profile_picker.count()):
            self.page.profile_picker.setCurrentIndex(index)
            for path in self.page._nodes:
                for lang in ("vi", "en"):
                    with self.subTest(path=path, lang=lang):
                        guide = guidance_for(path, lang)
                        self.assertTrue(all(getattr(guide, key) for key in ("title", "purpose", "documents", "when", "outcome", "example")))
                        self.assertGreater(len(guide.purpose), 30)
                        self.assertNotEqual(guide.purpose, guide.documents)

    def test_master_layout_guidance_and_navigation(self):
        page = self.page
        group = ("PROJECT_ROOT", "06_LAYOUT")
        page.tree.setCurrentItem(page._items[group + ("06.02_3D",)])
        self.app.processEvents()
        self.assertEqual(page.guide_tabs.currentIndex(), 0)
        self.assertFalse(page.guide_tabs.isTabVisible(1))
        self.assertIn("assembly", page.guide_values["purpose"].text())
        self.assertIn("STEP", page.guide_values["documents"].text())
        self.assertIn("design freeze", page.guide_values["when"].text())
        self.assertIn("07_MEC", page.guide_values["outcome"].text())
        self.assertIn(".iam", page.guide_values["example"].text())
        page.tree.setCurrentItem(page._items[group])
        self.assertTrue(page.guide_tabs.isTabVisible(1))
        self.assertEqual(page.table.rowCount(), 4)
        self.assertEqual([page.table.item(row, 0).text() for row in range(4)],
                         ["06.00_Input", "06.01_2D", "06.02_3D", "06.03_Release"])
        self.assertEqual(page.guide_tabs.currentIndex(), 0)
        self.assertIn("06.03_Release", guidance_for(group + ("06.01_2D",), "vi").outcome)
        self.assertIn("X/Y", guidance_for(group + ("06.01_2D",), "vi").documents)
        self.assertIn("X/Y/Z", guidance_for(group + ("06.02_3D",), "vi").documents)
        self.assertIn("as-built", guidance_for(group + ("06.03_Release",), "vi").documents)

    def test_compact_mechanical_guidance_and_bom(self):
        page = self.page
        group = ("PROJECT_ROOT", "07_MEC")
        names = ["07.00_Input", "07.01_Concept", "07.02_Calculation", "07.03_3D",
                 "07.04_2D", "07.05_Fluid_Power", "07.06_BOM", "07.07_Release"]
        page.tree.setCurrentItem(page._items[group])
        self.assertEqual([page.table.item(row, 0).text() for row in range(page.table.rowCount())], names)
        for name in names:
            page.tree.setCurrentItem(page._items[group + (name,)])
            self.assertEqual(page.guide_tabs.currentIndex(), 0)
            self.assertEqual(page.guide_tabs.isTabVisible(1), name in ("07.05_Fluid_Power","07.07_Release"))
        self.assertIn("as-built", page.guide_values["documents"].text())
        page.tree.setCurrentItem(page._items[group + ("07.03_3D",)])
        self.assertIn("gripper", page.guide_values["documents"].text())
        self.assertIn("07.07_Release", page.guide_values["outcome"].text())
        page.tree.setCurrentItem(page._items[group + ("07.04_2D",)])
        self.assertIn("DXF", page.guide_values["documents"].text())
        self.assertIn("07.03_3D", page.guide_values["outcome"].text())
        page.tree.setCurrentItem(page._items[group + ("07.06_BOM",)])
        self.assertIn("Mechanical_BOM.xlsx", page.guide_values["templates"].text())
        for lang in ("vi", "en"):
            self.assertIn("07.02_Calculation", guidance_for(group + ("07.01_Concept",), lang).outcome)
            self.assertIn("07.06_BOM", guidance_for(group + ("07.04_2D",), lang).outcome)
        self.assertNotIn("07.07_Release", guidance_for(("PROJECT_ROOT","05. MECH"), "en").outcome)

    def test_fluid_display_optional_and_calculation_link(self):
        from folder_standard import FLUID_PARENT,FLUID_SYSTEMS
        page=self.page
        parent=("PROJECT_ROOT","07_MEC",FLUID_PARENT)
        page.tree.setCurrentItem(page._items[parent])
        self.assertEqual([page.table.item(row,0).text() for row in range(page.table.rowCount())],list(FLUID_SYSTEMS))
        self.assertEqual(page.guide_tabs.tabText(1),"Tùy chọn (3)")
        for system in FLUID_SYSTEMS:
            path=parent+(system,)
            page.tree.setCurrentItem(page._items[path])
            self.assertFalse(page.copy_button.isEnabled())
            self.assertIn("chỉ tạo",page.selected_description.text())
            self.assertIn("07.02_Calculation", page.guide_values["outcome"].text())
            self.assertIn("07.02_Calculation", guidance_for(path,"en").outcome)

    def test_compact_electrical_guidance_and_preview(self):
        from test_electrical import ELE,FORMS
        page=self.page
        group=("PROJECT_ROOT","08_ELE")
        page.tree.setCurrentItem(page._items[group])
        self.assertEqual([page.table.item(row,0).text() for row in range(page.table.rowCount())],ELE)
        for i,name in enumerate(ELE):
            for form in FORMS.get(name,()):
                self.assertIn(form,page.table.item(i,1).text())
        for name in ELE:
            page.tree.setCurrentItem(page._items[group+(name,)])
            self.assertTrue(page.guide_values["documents"].text())
            self.assertEqual(page.guide_tabs.isTabVisible(1),name=="08.08_Release")
        for lang in ("vi","en"):
            self.assertIn("08.08_Release",guidance_for(group+("08.03_Design",),lang).outcome)
            self.assertIn("Software_Info.json",guidance_for(group+("08.03_Design",),lang).outcome)
            self.assertIn("08.02_Calculation",guidance_for(group+("08.06_Cable",),lang).outcome)
            self.assertIn("08.04_IO_Network",guidance_for(("PROJECT_ROOT","09_PROG","09.00_System_Sequence_And_Interface"),lang).outcome)
        self.assertNotIn("08.04_IO_Network",guidance_for(("PROJECT_ROOT","07. SW","07.00. Input"),"en").outcome)

    def test_shared_release_stages(self):
        from folder_standard import RELEASE_FOLDERS, RELEASE_STAGES
        page=self.page
        for discipline,folder in RELEASE_FOLDERS.items():
            path=("PROJECT_ROOT",discipline,folder)
            page.tree.setCurrentItem(page._items[path])
            self.assertEqual([page.table.item(row,0).text() for row in range(page.table.rowCount())],list(RELEASE_STAGES))
            self.assertTrue(page.guide_tabs.isTabVisible(1))
            self.assertIn("R00/R01",page.guide_values["outcome"].text())
            self.assertIn("Draft",page.guide_values["outcome"].text())
            for stage in RELEASE_STAGES:
                page.tree.setCurrentItem(page._items[path+(stage,)])
                self.assertFalse(page.guide_tabs.isTabVisible(1))
                self.assertTrue(page.guide_values["documents"].text())
        self.assertIn("download",guidance_for(("PROJECT_ROOT","09_PROG","09.08_Release","04_Build"),"en").outcome)

    def test_english_profile_labels(self):
        set_language("en")
        other=FolderStandardsPage()
        self.assertEqual(other.selected_title.text(),"General & project management")
        self.assertEqual(other.guide_tabs.tabText(0), "Usage guide")
        self.assertIn("scope", other.guide_values["purpose"].text())
        other.close()

if __name__=="__main__":
    unittest.main()
