import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import tempfile
import json
import unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from i18n import set_language
from software_core import TARGETS,TEAMS,Template,Selection,default_templates
from software_ui import SoftwareDialog,SoftwareLibraryPage,ROLE
from software_catalog import tool_kind
from project_core import create_project,GUIDE_PROFILE
from test_project_v2 import DATA

class SoftwareAreasTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        set_language("vi")
        self.catalog=default_templates()
        self.mock=patch("software_ui.load_library",side_effect=lambda:list(self.catalog))
        self.mock.start();self.windows=[]
    def tearDown(self):
        for w in self.windows:w.close();w.deleteLater()
        self.app.processEvents();self.mock.stop();set_language("en")
    def make(self,cls,*args,**kwargs):
        w=cls(*args,**kwargs);self.windows.append(w);return w
    def visible(self,w):
        if isinstance(w,SoftwareLibraryPage):return w.visible_templates()
        return [t for i,t in enumerate(w.templates) if not w.table.isRowHidden(i)]
    def row(self,w,target,name):
        return next(i for i,t in enumerate(w.templates) if t.target==target and t.software==name)
    def choose(self,w,target,name):
        w.sections.choose(target)
        i=self.row(w,target,name)
        w.table.item(i,0).setCheckState(Qt.CheckState.Checked)
        return w.templates[i]

    def test_catalog_shows_only_active_area(self):
        w=self.make(SoftwareLibraryPage)
        self.assertEqual(w.sections.team_tabs.count(),len(TEAMS))
        self.assertEqual(w.sections.target(),"SIM")
        for target in TARGETS:
            with self.subTest(target=target):
                w.sections.choose(target)
                self.assertEqual(w.sections.target(),target)
                self.assertEqual({t.target for t in self.visible(w)},{target})
                self.assertEqual(w.current().target,target)
        w.sections.choose("PROG / Robot")
        self.assertEqual(w.sections.area_tabs.count(),6)
        self.assertEqual(len(self.visible(w)),sum(t.target=="PROG / Robot" for t in self.catalog))
        w.search.setText("ABB")
        self.assertEqual([t.software for t in self.visible(w)],["ABB RobotStudio"])
        w.search.setText("nonexistent-123")
        self.assertIsNone(w.current());self.assertFalse(w.edit_button.isEnabled())
        w.search.clear();self.assertTrue(w.edit_button.isEnabled())

    def test_tool_types_and_accent_insensitive_search(self):
        w=self.make(SoftwareLibraryPage)
        w.sections.choose("PROG / PLC")
        index=w.sections.kind_combo.findData("Motion / drive")
        self.assertGreater(index,0);w.sections.kind_combo.setCurrentIndex(index)
        self.assertTrue(self.visible(w))
        self.assertEqual({tool_kind(t) for t in self.visible(w)},{"Motion / drive"})
        w.search.setText("bien tan")
        self.assertTrue(self.visible(w))
        w.search.setText("Mitsubishi MR")
        self.assertTrue(any(t.software=="Mitsubishi MR Configurator2" for t in self.visible(w)))
        w.search.clear();w.sections.choose("PROG / Vision")
        self.assertIsNone(w.sections.kind())
        w.sections.choose("PROG / PLC");self.assertEqual(w.sections.kind(),"Motion / drive")

    def test_picker_type_filter_keeps_hidden_checked_software(self):
        w=self.make(SoftwareDialog,None)
        w.sections.choose("PROG / PLC")
        kind=w.sections.kind_combo.findData("Motion / drive")
        w.sections.kind_combo.setCurrentIndex(kind)
        t=self.choose(w,"PROG / PLC","Siemens SINAMICS Startdrive")
        w.sections.kind_combo.setCurrentIndex(w.sections.kind_combo.findData("Safety configuration"))
        self.assertNotIn(t,self.visible(w))
        other=self.choose(w,"PROG / PLC","SICK Safety Designer")
        self.assertEqual(set(w.selection()),{Selection(t),Selection(other)})
        self.assertTrue(w.apply_button.isEnabled())

    def test_cards_reflow_and_keep_selected_template(self):
        w=self.make(SoftwareLibraryPage)
        w.resize(1180,710);w.show();self.app.processEvents()
        self.assertEqual(w.cards.count(),len(self.visible(w)))
        i=next(i for i in range(w.cards.count()) if w.cards.item(i).text()=="KUKA OfficeLite")
        w.cards.setCurrentRow(i)
        self.assertEqual(w.current().software,"KUKA OfficeLite")
        self.assertEqual(w.tree.topLevelItem(0).text(0),w.current().relative.name)
        self.assertTrue(w.edit_button.isEnabled())
        w.resize(820,710);self.app.processEvents()
        self.assertEqual(w.current().software,"KUKA OfficeLite")
        w.reload()
        self.assertEqual(w.current().software,"KUKA OfficeLite")
        w.search.setText("office")
        self.assertEqual(w.cards.count(),1)
        self.assertEqual(w.current().software,"KUKA OfficeLite")

    def test_library_new_template_picks_its_area(self):
        w=self.make(SoftwareLibraryPage)
        new=Template("Custom HMI","PROG / HMI","Custom_HMI",("Project",))
        w.sections.choose("MEC / 3D")
        w.search.setText("Inventor")
        with patch("software_ui.save_library") as save:
            w.commit(w.templates+[new],new.key)
            save.assert_called_once()
        self.assertEqual(w.sections.target(),new.target)
        self.assertEqual(w.current(),new.validate())
        self.assertEqual(w.search.text(),"")

    def test_picker_keeps_checks_and_grouped_preview_without_versions(self):
        w=self.make(SoftwareDialog,None)
        a=self.choose(w,"PROG / PLC","Siemens TIA Portal")
        b=self.choose(w,"PROG / HMI","Siemens WinCC")
        c=self.choose(w,"PROG / Robot","ABB RobotStudio")
        self.assertEqual(w.sections.area_tabs.count(),6)
        self.assertEqual({t.target for t in self.visible(w)},{"PROG / Robot"})
        self.assertEqual(w.selection(),[Selection(a),Selection(b),Selection(c)])
        w.search.setText("missing")
        self.assertEqual(self.visible(w),[])
        self.assertTrue(w.apply_button.isEnabled())
        w.search.clear()
        w.sections.choose("ELE / Design")
        self.assertEqual(len(w.selection()),3)
        w.sections.choose("PROG / HMI")
        self.assertEqual(w.table.columnCount(),2)
        self.assertEqual(w.preview.columnCount(),1)
        self.assertIn(f"(1/{sum(t.target=='PROG / HMI' for t in self.catalog)})",w.sections.area_tabs.tabText(w.sections.area_tabs.currentIndex()))
        self.assertIn(f"(3/{sum(t.team=='PROG' for t in self.catalog)})",w.sections.team_tabs.tabText(w.sections.team_tabs.currentIndex()))
        team=w.preview.topLevelItem(0)
        self.assertTrue(team.text(0).startswith("PROG"))
        self.assertEqual(team.childCount(),3)
        self.assertEqual([team.child(i).text(0).split(" · ")[0] for i in range(3)],["PLC","HMI","Robot"])
        leaf=team.child(1).child(0)
        self.assertEqual(leaf.child(0).text(0),"Software_Info.json")
        self.assertIn("Chưa xác định",leaf.toolTip(0))
        self.assertFalse(leaf.isExpanded())
        leaf.setExpanded(True)
        w.update_preview()
        self.assertTrue(w.preview.topLevelItem(0).child(1).child(0).isExpanded())

    def test_no_version_is_required_to_apply_or_create(self):
        w=self.make(SoftwareDialog,None)
        t=self.choose(w,"PROG / PLC","Siemens TIA Portal")
        self.assertTrue(w.apply_button.isEnabled())
        w.apply()
        self.assertEqual(w.entries,[Selection(t)])
        with tempfile.TemporaryDirectory() as d:
            p=create_project(Path(d),DATA,GUIDE_PROFILE,False,software_environments=w.entries)
            raw=json.loads((p/t.relative/"Software_Info.json").read_text(encoding="utf-8"))
            self.assertEqual(raw["version"],"")
            self.assertEqual(raw["version_status"],"unspecified")

    def test_existing_selected_version_preserved_without_column(self):
        t=next(t for t in self.catalog if t.target=="PROG / HMI" and t.software=="Siemens WinCC")
        w=self.make(SoftwareDialog,None,[Selection(t,"V19")])
        self.assertEqual(w.selection(),[Selection(t,"V19")])
        other=self.choose(w,"PROG / SCADA","Siemens WinCC")
        self.assertEqual(w.selection(),[Selection(t,"V19"),Selection(other,"V19")])

    def test_project_manager_update_version_optional(self):
        t=next(t for t in self.catalog if t.target=="PROG / PLC")
        with tempfile.TemporaryDirectory() as d:
            p=create_project(Path(d),DATA,GUIDE_PROFILE,False,software_environments=[Selection(t)])
            w=self.make(SoftwareDialog,None,project=p)
            leaf=w.existing.topLevelItem(0).child(0).child(0)
            self.assertEqual(leaf.text(1),"Chưa xác định")
            w.existing.setCurrentItem(leaf)
            self.assertTrue(w.version_button.isEnabled())
            with patch("software_ui.QInputDialog.getText",return_value=("2025",True)),patch("software_ui.QMessageBox.information"):
                w.edit_version()
            leaf=w.existing.topLevelItem(0).child(0).child(0)
            self.assertEqual(leaf.text(1),"2025")
            w.existing.setCurrentItem(leaf)
            with patch("software_ui.QInputDialog.getText",return_value=("",False)):
                w.edit_version()
            self.assertEqual(json.loads((p/t.relative/"Software_Info.json").read_text(encoding="utf-8"))["version"],"2025")
            w.existing.setCurrentItem(leaf)
            with patch("software_ui.QInputDialog.getText",return_value=("",True)),patch("software_ui.QMessageBox.information"):
                w.edit_version()
            self.assertEqual(w.existing.topLevelItem(0).child(0).child(0).text(1),"Chưa xác định")

    def test_existing_project_grouping_uses_real_paths(self):
        with tempfile.TemporaryDirectory() as d:
            choices=[Selection(next(t for t in self.catalog if t.target==target),"2025")
                     for target in ("PROG / PLC","PROG / HMI","ELE / Design")]
            p=create_project(Path(d),DATA,GUIDE_PROFILE,False,software_environments=choices)
            w=self.make(SoftwareDialog,None,project=p)
            self.assertEqual(w.existing.topLevelItemCount(),2)
            prog=w.existing.topLevelItem(1)
            self.assertEqual(prog.childCount(),2)
            leaf=prog.child(0).child(0)
            self.assertTrue(Path(leaf.data(0,ROLE)).is_dir())
            self.assertIsNone(prog.data(0,ROLE))
            w.open_existing(prog) # heading is not a filesystem link
            w.close()
