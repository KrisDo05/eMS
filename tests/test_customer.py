import tempfile
import unittest
from pathlib import Path
from openpyxl import Workbook
from customer_core import CustomerDatabase,import_records,export_csv
from project_core import create_project,GUIDE_PROFILE,scan_projects
from test_project_v2 import DATA

class CustomerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); self.db=CustomerDatabase(self.root/"customers.sqlite3")
    def tearDown(self): self.tmp.cleanup()
    def test_add_multiple_sites_and_persist(self):
        self.assertEqual(self.db.add_many([DATA,{**DATA,"Line":"Line 2"}]),(2,0))
        self.assertEqual(self.db.add_many([DATA]),(0,1))
        self.assertEqual(len(CustomerDatabase(self.db.path).records()),2)
    def test_conflict_rolls_back_all(self):
        self.db.add_many([DATA])
        with self.assertRaises(ValueError): self.db.add_many([{**DATA,"Line":"New"},{**DATA,"Customer Name":"Different"}])
        self.assertEqual(len(self.db.records()),1)
        with self.assertRaises(ValueError): self.db.add_many([{**DATA,"Location":"Different"}])
    def test_edit_delete_stale(self):
        self.db.add_many([DATA]); id,record=self.db.records()[0]
        self.db.edit(id,{**record,"Location":"New"},record)
        with self.assertRaises(ValueError): self.db.delete(id,record)
        current=self.db.records()[0][1]; self.db.delete(id,current)
        self.assertEqual(self.db.records(),[])
    def test_csv_round_trip(self):
        dest=self.root/"data.csv"
        export_csv(dest,[DATA])
        self.assertEqual(self.db.add_many(import_records(dest)),(1,0))
        with self.assertRaises(FileExistsError): export_csv(dest,[])
    def test_excel_vietnamese_headers(self):
        path=self.root/"input.xlsx"; wb=Workbook(); wb.active.append(["Mã khách hàng","Tên khách hàng","Nhà máy","Phân xưởng","Dây chuyền","Địa điểm"])
        wb.active.append(["F062","Khách hàng","HCL","Plant 1","Line 3","Đồng Nai"]); wb.save(path); wb.close()
        self.assertEqual(self.db.add_many(import_records(path)),(1,0))
        self.assertEqual(self.db.records()[0][1]["Customer Code"],"F062")
    def test_sqlite_merge_read_only(self):
        origin=CustomerDatabase(self.root/"origin.sqlite3")
        origin.add_many([DATA]); before=origin.path.read_bytes()
        self.assertEqual(self.db.add_many(import_records(origin.path)),(1,0))
        self.assertEqual(origin.path.read_bytes(),before)
    def test_project_import_is_read_only(self):
        project=create_project(self.root,DATA,GUIDE_PROFILE,False)
        before={p.relative_to(project):p.read_bytes() for p in project.rglob("*") if p.is_file()}
        projects,_=scan_projects(self.root); self.db.add_many([d for _,d in projects])
        self.assertEqual(before,{p.relative_to(project):p.read_bytes() for p in project.rglob("*") if p.is_file()})
    def test_invalid_code_and_header(self):
        with self.assertRaises(ValueError): self.db.add_many([{**DATA,"Customer Code":"../bad"}])
        p=self.root/"bad.csv"; p.write_text("Name,Other\nDemo,1",encoding="utf-8")
        with self.assertRaises(ValueError): import_records(p)
