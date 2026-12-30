import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from customer_master import MasterDB
from customer_ui import CustomerDialog
from theme import apply_theme
from i18n import set_language,language
import app
import project_core

class CustomerWorkspaceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt=QApplication.instance() or QApplication([])
        apply_theme(cls.qt)

    def test_explorer_table_search_and_child_navigation(self):
        previous=language();set_language("en")
        with tempfile.TemporaryDirectory() as directory:
            db=MasterDB(Path(directory)/"master.db")
            c=db.add(None,0,"F062","A very long customer name that must remain visible in the detail panel","HCM")
            f=db.add(c,1,"U","Unilever Factory")
            p=db.add(f,2,"HCL","Home Care Liquid")
            line=db.add(p,3,"LEEPACK1","LeePack 1",contact="Engineer")
            other=db.add(None,0,"F075","Masan")
            original=db.nodes()
            w=CustomerDialog(None,database=db);w.show();self.qt.processEvents()
            try:
                self.assertTrue(w.tree.isColumnHidden(2))
                self.assertFalse(w.items[c].isExpanded())
                self.assertEqual(w.detail_name.text(),original[0]["name"])
                self.assertEqual(w.child_table.item(0,0).text(),"U")
                w.open_child(0,0);self.assertEqual(w.detail_name.text(),"Unilever Factory")
                w.open_child(0,0);self.assertEqual(w.detail_ref.text(),"F062/U/HCL")
                w.open_child(0,0);self.assertEqual(w.contact_fields["contact"].text(),"Engineer")
                w.view_button.click()
                self.assertFalse(w.tree.isColumnHidden(2))
                self.assertTrue(w.detail_scroll.isHidden())
                self.assertEqual(w.items[line].text(2),"F062")
                w.view_button.click()
                self.assertFalse(w.detail_scroll.isHidden())
                w.search.setText("LEEPACK1")
                self.assertEqual(set(w.items),{c,f,p,line})
                w.search.setText("Masan")
                self.assertEqual(set(w.items),{other})
                w.search.setText("not a match")
                self.assertEqual(w.tree.topLevelItemCount(),0)
                self.assertFalse(w.edit_button.isEnabled())
                w.search.clear();self.assertEqual(len(w.items),5)
                self.assertEqual(db.nodes(),original)
            finally:w.close();w.deleteLater();self.qt.processEvents();set_language(previous)

    def test_indexed_project_counts(self):
        with tempfile.TemporaryDirectory() as directory:
            db=MasterDB(Path(directory)/"master.db")
            c=db.add(None,0,"F062","Unilever")
            f=db.add(c,1,"U","Factory")
            p=db.add(f,2,"HCL","Home Care")
            w=CustomerDialog(None,database=db)
            w.projects=[{"Location Reference":"F062/U/HCL/LINE"},{"Customer Code":"f062","Customer Name":"Unilever","Factory":"Factory","Plant":"Home Care"}]
            w.index_records();w.fill()
            self.assertEqual(w.counts,{c:2,f:2,p:2})
            w.close();w.deleteLater()

    def test_main_window_customer_page(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);config=root/"settings.json"
            with patch("project_core.CONFIG",config),patch("app.CONFIG",config):
                project_core.save_settings(root);project_core.save_language("vi")
                w=app.App(False);w.show();self.qt.processEvents()
                try:
                    w.customers_nav.click();self.qt.processEvents()
                    self.assertIs(w.pages.currentWidget(),w.customer_page)
                    self.assertTrue(w.customers_nav.isChecked())
                    self.assertFalse(w.customer_page.isWindow())
                    w.language_choice.setCurrentIndex(w.language_choice.findData("en"));self.qt.processEvents()
                    self.assertIs(w.pages.currentWidget(),w.customer_page)
                    self.assertTrue(w.customers_nav.isChecked())
                    w.projects_nav.click();self.assertEqual(w.pages.currentIndex(),0)
                finally:w.close();w.deleteLater();self.qt.processEvents()
