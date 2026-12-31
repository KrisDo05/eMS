"""Plant-scoped metadata and native, read-only PDF preview."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import QSize, Qt, QPoint
from PySide6.QtGui import QPdfWriter, QPainter
from PySide6.QtPdf import QPdfDocument
from PySide6.QtPdfWidgets import QPdfView
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from customer_master import MasterDB, export_workbook
from customer_ui import CustomerDialog
from plant_layout import PlantLayouts, resolve_reference, normalize_reference
from plant_layout_ui import PlantLayoutDialog
from theme import apply_theme
from i18n import language,set_language


class PlantLayoutTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.db=MasterDB(self.root/"master.sqlite")
        self.customer=self.db.add(None,0,"F062","Unilever")
        self.factory=self.db.add(self.customer,1,"U","Cu Chi")
        self.plant=self.db.add(self.factory,2,"HCL","Home Care Liquid")
        self.other=self.db.add(self.factory,2,"PCL","Personal Care Liquid")
        self.layout=PlantLayouts(self.db)
        self.file=self.root/"Layout R01.pdf";self.file.write_bytes(b"source")
        self.cad=self.root/"Layout R02.dwg";self.cad.write_bytes(b"CAD source")

    def node(self,id):
        return next(x for x in self.db.nodes() if x["id"]==id)

    def test_scope_version_relink_and_removal(self):
        first=self.layout.add(self.plant,"Overall","R01",self.file,self.root)
        second=self.layout.add(self.plant,"Overall","R02",self.cad,self.root)
        self.layout.add(self.other,"Different Plant","R01",self.file,self.root)
        a,b=self.layout.list(self.plant)
        self.assertEqual((a["id"],a["path_type"],a["is_current"],b["id"],b["is_current"]),(first,"relative",1,second,0))
        self.assertEqual(resolve_reference(a,self.root),self.file)
        self.assertIsNone(resolve_reference(a))
        self.assertEqual(resolve_reference(a,self.root/"new-root"),self.root/"new-root"/self.file.name)
        self.layout.set_current(b)
        self.assertEqual(self.layout.list(self.plant)[0]["id"],second)
        with self.assertRaises(ValueError):self.layout.remove(a)
        with self.assertRaises(ValueError):self.layout.add(self.plant,"Duplicate","",self.cad,self.root)
        with self.assertRaises(ValueError):self.layout.add(self.factory,"Wrong level","",self.file)
        with self.assertRaises(ValueError):self.db.delete(self.plant,self.node(self.plant))
        self.db.edit(self.plant,self.node(self.plant),"HCL2","Renamed Plant")
        self.assertEqual(len(self.layout.list(self.plant)),2)
        new=self.root/"Layout R03.pdf";new.write_bytes(b"new source")
        self.layout.edit(self.layout.list(self.plant)[0],"Relinked","R03",new)
        current=self.layout.list(self.plant)[0]
        self.assertEqual(current["path_type"],"absolute")
        self.assertEqual(resolve_reference(current),new.resolve())
        for record in self.layout.list(self.plant):self.layout.remove(record)
        self.db.delete(self.plant,self.node(self.plant))
        self.assertEqual(self.file.read_bytes(),b"source")
        self.assertEqual(self.cad.read_bytes(),b"CAD source")
        self.assertEqual(new.read_bytes(),b"new source")
        self.assertEqual(len(self.layout.list(self.other)),1)

    def test_workbook_roundtrip_and_atomic_failure(self):
        self.layout.add(self.plant,"Overall","R01",self.file,self.root)
        self.layout.add(self.plant,"CAD","R02",self.cad,self.root)
        xlsx=self.root/"master.xlsx"
        export_workbook(xlsx,self.db.nodes(),[],self.layout.list())
        other=MasterDB(self.root/"import.sqlite")
        self.assertEqual(other.import_workbook(xlsx),(6,0))
        self.assertEqual(other.import_workbook(xlsx),(0,6))
        self.assertEqual([(x["name"],x["path"],x["is_current"]) for x in PlantLayouts(other).list()],[(x["name"],x["path"],x["is_current"]) for x in self.layout.list()])
        from openpyxl import load_workbook
        wb=load_workbook(xlsx);ws=wb["09_Plant_Layouts"]
        ws.append(["F062/U/HCL","Bad","R03","relative","../outside.pdf","No"])
        bad=self.root/"bad.xlsx";wb.save(bad);wb.close()
        empty=MasterDB(self.root/"bad.sqlite")
        with self.assertRaises(ValueError):empty.import_workbook(bad)
        self.assertEqual(empty.nodes(),[])
        self.assertEqual(PlantLayouts(empty).list(),[])

    def test_migration_and_reclassification_protects_linked_plant(self):
        from hierarchy_core import reclassify_factories
        wrong=self.db.add(self.customer,1,"WRONG","Misclassified factory")
        nested=self.db.add(wrong,2,"NESTED","Nested Plant")
        before=self.db.nodes()
        # An older database has no plant_layouts table. On first access schema creation is additive.
        with self.db.connection() as conn:conn.execute("DROP TABLE plant_layouts")
        self.assertEqual(self.db.nodes(),before)
        self.assertEqual(self.layout.list(),[])
        self.layout.add(nested,"Floor plan","R01",self.file,self.root)
        with self.assertRaisesRegex(ValueError,"Remove Plant layout links"):
            reclassify_factories(self.db,before,self.factory,[wrong])
        self.assertEqual(self.db.nodes(),before)
        self.assertEqual(len(self.layout.list(nested)),1)

    def test_reference_validation(self):
        for ref in ("../drawing.pdf","C:/drawing.pdf","/drawing.pdf","drawing.exe"):
            with self.assertRaises(ValueError):normalize_reference("relative",ref)
        with self.assertRaises(ValueError):normalize_reference("absolute","drawing.pdf")


class PlantLayoutUiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt=QApplication.instance() or QApplication([])
        apply_theme(cls.qt)

    def test_preview_navigation_pan_relink_and_cad(self):
        previous=language();set_language("en");self.addCleanup(set_language,previous)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);db=MasterDB(root/"db.sqlite")
            c=db.add(None,0,"F062","Unilever")
            f=db.add(c,1,"U","Cu Chi")
            plant=db.add(f,2,"HCL","Home Care")
            path=root/"drawing.pdf"
            writer=QPdfWriter(str(path));painter=QPainter(writer)
            painter.drawText(300,300,"Page one");writer.newPage();painter.drawText(300,300,"Page two");painter.end();del painter,writer
            before=path.read_bytes()
            store=PlantLayouts(db);pid=store.add(plant,"Floor plan","R00",path,root)
            cad=root/"drawing.dxf";cad.write_bytes(b"CAD")
            cid=store.add(plant,"CAD","R01",cad,root)
            w=CustomerDialog(None,root,database=db);w.show();self.qt.processEvents()
            try:
                self.assertTrue(w.layout_button.isHidden())
                w.select_node(plant);self.assertFalse(w.layout_button.isHidden())
                w.view_button.click();self.assertFalse(w.layout_button.isHidden())
                dlg=PlantLayoutDialog(w,db,next(x for x in db.nodes() if x["id"]==plant),"F062/U/HCL",root)
                dlg.show();self.qt.processEvents()
                try:
                    self.assertEqual(dlg.document.status(),QPdfDocument.Status.Ready)
                    self.assertEqual(dlg.document.pageCount(),2)
                    self.assertFalse(dlg.document.render(0,QSize(160,160)).isNull())
                    self.assertIs(dlg.stack.currentWidget(),dlg.pdf)
                    dlg.page.setValue(2);self.assertEqual(dlg.pdf.pageNavigator().currentPage(),1)
                    dlg.fit_width();self.assertEqual(dlg.pdf.zoomMode(),QPdfView.ZoomMode.FitToWidth)
                    dlg.pdf.setZoomMode(QPdfView.ZoomMode.Custom);dlg.pdf.setZoomFactor(3.)
                    dlg.pdf.zoom_by(1.25);self.qt.processEvents()
                    self.assertGreater(dlg.pdf.zoomFactor(),3.)
                    bar=dlg.pdf.horizontalScrollBar();bar.setValue(0);self.qt.processEvents()
                    if bar.maximum()>50:
                        QTest.mousePress(dlg.pdf.viewport(),Qt.MouseButton.LeftButton,pos=QPoint(220,150))
                        QTest.mouseMove(dlg.pdf.viewport(),QPoint(100,150))
                        QTest.mouseRelease(dlg.pdf.viewport(),Qt.MouseButton.LeftButton,pos=QPoint(100,150))
                        self.assertGreater(bar.value(),0)
                    dlg.fit();self.assertEqual(dlg.pdf.zoomMode(),QPdfView.ZoomMode.FitInView)
                    with patch("plant_layout_ui.QDesktopServices.openUrl",return_value=True) as launch:
                        dlg.open_external();self.assertEqual(Path(launch.call_args.args[0].toLocalFile()).resolve(),path.resolve())
                    dlg.refresh(cid);self.assertIsNot(dlg.stack.currentWidget(),dlg.pdf)
                    self.assertTrue(dlg.external_btn.isEnabled());self.assertIn("CAD",dlg.empty_title.text())
                    with patch("plant_layout_ui.QDesktopServices.openUrl",return_value=True) as launch:
                        dlg.open_external();self.assertEqual(Path(launch.call_args.args[0].toLocalFile()).resolve(),cad.resolve())
                    dlg.refresh(pid);self.assertEqual(dlg.document.pageCount(),2)
                    self.assertEqual(path.read_bytes(),before)
                    with patch("plant_layout_ui.MAX_PREVIEW_BYTES",1):
                        dlg.refresh(pid);self.assertIn("preview limit",dlg.empty_title.text())
                        self.assertTrue(dlg.external_btn.isEnabled())
                    dlg.refresh(pid);self.assertEqual(dlg.document.pageCount(),2)
                    path.rename(root/"moved.pdf");dlg.refresh(pid)
                    self.assertFalse(dlg.external_btn.isEnabled());self.assertIn("not available",dlg.empty_title.text())
                    store.edit(dlg.active,"Floor plan","R00",root/"moved.pdf",root)
                    dlg.refresh(pid);self.assertEqual(dlg.document.pageCount(),2)
                finally:dlg.close();dlg.deleteLater();self.qt.processEvents()
            finally:w.close();w.deleteLater();self.qt.processEvents()
