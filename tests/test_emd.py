import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import unittest
from io import BytesIO
from openpyxl import Workbook
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
import app,project_core
from theme import apply_theme
from i18n import language,set_language
from emd_core import (HEADERS,preview_bytes,preview_file,normalize_url,save_url,load_url,
    bridge_path,bom_path,history,import_bom,verify_archived,valid_revision)

def fixture(code="TEST.2601",price=175000,quantity=2):
    w=Workbook();s=w.active;s.title="DMVT";w.create_sheet("Data")
    s["C3"]=code+" - Example project"
    for i,h in enumerate(HEADERS,1):s.cell(6,i,h)
    s.append(["1","Control group"])
    s.append(["1.1","PLC","24 V","TEST-PLC","","EA",quantity,"","","Sample","",price,"=L8*G8"])
    s.append(["1.2","Terminal","",None,"","EA",3,"","","Sample","",None,""])
    s.append(["Tổng",None]);out=BytesIO();w.save(out);w.close();return out.getvalue()

def data(code="TEST",release="2601"):
    return {"Customer Code":code,"Project Release Code":release,"Project Name":"Example","Customer Name":"Demo",
       "Factory":"Factory","Plant":"Plant","Line":"Line","Project Manager":"PM","Location":"Demo"}

class EmdCoreTests(unittest.TestCase):
    def test_private_local_connection(self):
        with TemporaryDirectory() as d:
            cfg=Path(d)/"settings.json";cfg.write_text('{"root":"sample","unknown":42}')
            with patch("project_core.CONFIG",cfg):
                self.assertEqual(load_url(),"")
                self.assertEqual(save_url(" https://example.invalid/emd "), "https://example.invalid/emd")
                self.assertEqual(load_url(),"https://example.invalid/emd")
                self.assertEqual(json.loads(cfg.read_text())["unknown"],42)
                for bad in ("http://example.invalid","file:///a","javascript:alert(1)","https://user:pass@example.invalid","https://example.invalid/?token=secret","https://","https://example.invalid\\bad"):
                    with self.assertRaises(ValueError):normalize_url(bad)
                self.assertEqual(save_url(""),"")

    def test_preview_validates_unpriced_and_format(self):
        p=preview_bytes(fixture(),"export.xlsx")
        self.assertEqual((p.project_code,p.groups,len(p.lines),p.priced,p.subtotal,p.missing_codes),
                         ("TEST.2601",1,2,1,Decimal(350000),1))
        with self.assertRaises(ValueError):preview_bytes(b"not an excel file","bad.xlsx")
        with self.assertRaises(ValueError):preview_bytes(fixture(price="=1+2"),"formula.xlsx")
        with self.assertRaises(ValueError):preview_bytes(fixture(quantity=0),"zero.xlsx")
        w=Workbook();out=BytesIO();w.save(out);w.close()
        with self.assertRaises(ValueError):preview_bytes(out.getvalue(),"old.xlsx")
        for invalid in ("","../X","R?1","R."):
            with self.assertRaises(ValueError):valid_revision(invalid)

    def test_archive_both_profiles_and_no_overwrite(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            for i,profile in enumerate((project_core.GUIDE_PROFILE,project_core.LEGACY_PROFILE)):
                code=f"TEST{i}";p=project_core.create_project(root,data(code),profile,False)
                correct=preview_bytes(fixture(code+".2601"),"source.xlsx")
                before={x.relative_to(p).as_posix():x.read_bytes() for x in p.rglob("*") if x.is_file()}
                self.assertEqual(history(p),([],0))
                self.assertFalse(bridge_path(p).exists())
                wrong=preview_bytes(fixture("OTHER.2601"),"wrong.xlsx")
                with self.assertRaisesRegex(ValueError,"project code"):import_bom(p,wrong,"R00")
                self.assertFalse(bridge_path(p).exists())
                rec=import_bom(p,correct,"r00")
                self.assertEqual(rec["revision"],"R00")
                self.assertEqual(verify_archived(rec).read_bytes(),correct.content)
                self.assertTrue(rec["path"].is_relative_to(bom_path(p)))
                self.assertEqual(len(history(p)[0]),1)
                with self.assertRaisesRegex(ValueError,"already archived"):import_bom(p,correct,"R01")
                changed=preview_bytes(fixture(code+".2601",price=225000),"source2.xlsx")
                with self.assertRaisesRegex(ValueError,"revision already exists"):import_bom(p,changed,"R00")
                rec2=import_bom(p,changed,"R01")
                self.assertEqual(len(history(p)[0]),2)
                for name,original in before.items():self.assertEqual((p/name).read_bytes(),original)
                rec2["path"].write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError,"checksum"):verify_archived(rec2)
                rec["path"].unlink()
                found=next(x for x in history(p)[0] if x["revision"]=="R00")
                self.assertFalse(found["available"])
                with self.assertRaisesRegex(ValueError,"missing"):verify_archived(found)

    def test_missing_folder_and_atomic_failure(self):
        with TemporaryDirectory() as d:
            root=Path(d);p=project_core.create_project(root,data(),project_core.GUIDE_PROFILE,False)
            dest=bom_path(p);dest.rmdir()
            with self.assertRaisesRegex(ValueError,"BOM folder"):import_bom(p,preview_bytes(fixture(),"source.xlsx"),"R00")
            self.assertFalse(dest.exists());dest.mkdir()
            with patch("emd_core.Path.rename",side_effect=OSError("failed")):
                with self.assertRaises(OSError):import_bom(p,preview_bytes(fixture(),"source.xlsx"),"R00")
            self.assertEqual(list(bridge_path(p).iterdir()),[])
            self.assertEqual(history(p),([],0))

class EmdUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt=QApplication.instance() or QApplication([]);apply_theme(cls.qt)

    def test_navigation_project_preview_language_and_archive(self):
        previous=language()
        with TemporaryDirectory() as d:
            root=Path(d);cfg=root/"settings.json"
            with patch("app.CONFIG",cfg),patch("project_core.CONFIG",cfg):
                project_core.save_settings(root);project_core.save_language("en")
                p=project_core.create_project(root,data(),project_core.GUIDE_PROFILE,False)
                other=project_core.create_project(root,data("OTHER"),project_core.GUIDE_PROFILE,False)
                source=root/"export.xlsx";source.write_bytes(fixture());original=source.read_bytes()
                w=app.App(False);w.show();self.qt.processEvents()
                try:
                    self.assertEqual(w.pages.count(),8)
                    self.assertIs(w.pages.widget(7),w.notification_page)
                    w.reveal_project(p);w.emd_nav.click();self.qt.processEvents()
                    page=w.emd_page;self.assertIs(w.pages.currentWidget(),page)
                    self.assertEqual(page.selected()[0],p);self.assertFalse(page.open_emd_btn.isEnabled())
                    page.url.setText("https://example.invalid/emd");page.save_connection()
                    with patch("emd_ui.QDesktopServices.openUrl",return_value=True) as launch:
                        page.open_emd();self.assertEqual(launch.call_args.args[0].toString(),"https://example.invalid/emd")
                    page.load_bom(source);self.assertTrue(page.import_btn.isEnabled())
                    page.project_choice.setCurrentIndex(page.project_choice.findData(str(other)));self.assertFalse(page.import_btn.isEnabled())
                    page.project_choice.setCurrentIndex(page.project_choice.findData(str(p)));self.assertTrue(page.import_btn.isEnabled())
                    page.revision.setText("R03")
                    w.language_choice.setCurrentIndex(w.language_choice.findData("vi"));self.qt.processEvents()
                    page=w.emd_page;self.assertIs(w.pages.currentWidget(),page)
                    self.assertEqual(page.selected()[0],p);self.assertEqual(page.revision.text(),"R03")
                    self.assertEqual(page.preview.content,original);self.assertTrue(page.import_btn.isEnabled())
                    page.archive();self.assertEqual(page.tabs.currentIndex(),1);self.assertEqual(page.history_table.rowCount(),1)
                    self.assertEqual(source.read_bytes(),original);self.assertEqual(verify_archived(page.records[0]).read_bytes(),original)
                    self.assertFalse(bridge_path(other).exists())
                    with patch("emd_ui.QDesktopServices.openUrl",return_value=True) as launch:
                        page.open_archive();self.assertEqual(Path(launch.call_args.args[0].toLocalFile()).resolve(),page.records[0]["path"].resolve())
                    w.projects_nav.click();self.assertEqual(w.pages.currentIndex(),0)
                finally:w.close();w.deleteLater();self.qt.processEvents();set_language(previous)
