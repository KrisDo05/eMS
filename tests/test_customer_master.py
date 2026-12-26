import tempfile
import unittest
from pathlib import Path
from openpyxl import load_workbook
from customer_master import MasterDB,project_record,export_workbook,SHEETS
from customer_core import CustomerDatabase
from project_core import create_project,GUIDE_PROFILE,info_path,project_metadata
from test_project_v2 import DATA

class GlobalMasterTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.db=MasterDB(self.root/"master.sqlite3",self.root/"old.sqlite3")
    def tearDown(self): self.tmp.cleanup()
    def test_hierarchy_codes_scope_and_snapshot(self):
        c=self.db.add(None,0,"F062","Customer")
        a=self.db.add(c,1,"U","Factory A")
        b=self.db.add(c,1,"MSI","Factory B")
        pa=self.db.add(a,2,"F1","Plant A")
        self.db.add(b,2,"F1","Plant B")
        line=self.db.add(pa,3,"L1","Line 1")
        cell=self.db.add(line,4,"C1","Cell 1")
        station=self.db.add(cell,5,"S1","Station 1","Location")
        record=project_record(self.db.nodes(),station)
        self.assertEqual(record["Location Reference"],"F062/U/F1/L1/C1/S1")
        self.assertEqual(record["Customer Code"],"F062")
        self.assertEqual(record["Factory"],"Factory A")
        with self.assertRaises(ValueError): self.db.add(a,2,"f1","Duplicate")
        with self.assertRaises(ValueError): self.db.add(c,3,"INVALID","Bad level")
    def test_migration_keeps_old_exact_bytes(self):
        old=CustomerDatabase(self.db.old); old.add_many([DATA,{**DATA,"Line":"Line 2"}])
        original=old.path.read_bytes()
        self.assertEqual(len(self.db.nodes()),5)
        self.assertEqual(old.path.read_bytes(),original)
        self.assertEqual(len(self.db.nodes()),5)
    def test_partial_legacy_and_collisions(self):
        records=[{**DATA,"Factory":"A B","Plant":"","Line":"Line 1"},{**DATA,"Factory":"A_B","Plant":"P","Line":"Line 2"}]
        self.db.import_legacy(records); nodes=self.db.nodes()
        self.assertEqual(len([n for n in nodes if n["level"]==1]),2)
        self.assertTrue(any(n["name"]=="(Unspecified)" for n in nodes))
    def test_delete_restrict_and_edit(self):
        c=self.db.add(None,0,"C","Customer"); f=self.db.add(c,1,"A","Factory")
        root=self.db.nodes()[0]
        with self.assertRaises(ValueError): self.db.delete(c,root)
        self.db.edit(c,root,"C","Renamed")
        self.assertEqual(project_record(self.db.nodes(),f)["Customer Name"],"Renamed")
        with self.assertRaises(ValueError): self.db.delete(c,root)
    def test_workbook_roundtrip_and_contacts(self):
        c=self.db.add(None,0,"C","Customer",contact="Contact",email="a@example.test")
        f=self.db.add(c,1,"U","Factory","Location"); self.db.add(f,2,"PCL","Plant")
        path=self.root/"master.xlsx"; export_workbook(path,self.db.nodes())
        wb=load_workbook(path,read_only=True); self.assertEqual(len(wb.sheetnames),8); wb.close()
        other=MasterDB(self.root/"other.sqlite3"); self.assertEqual(other.import_workbook(path),(3,0))
        self.assertEqual(other.import_workbook(path),(0,3))
        self.assertEqual(other.nodes()[0]["contact"],"Contact")
        with self.assertRaises(FileExistsError): export_workbook(path,[])
    def test_invalid_parent_import_atomic(self):
        from openpyxl import load_workbook
        c=self.db.add(None,0,"C","Customer"); f=self.db.add(c,1,"F","Factory"); self.db.add(f,2,"P","Plant")
        path=self.root/"master.xlsx"; export_workbook(path,self.db.nodes())
        wb=load_workbook(path); wb[SHEETS[2]]["A2"]="BAD"; wb.save(path); wb.close()
        other=MasterDB(self.root/"other.sqlite3")
        with self.assertRaises(ValueError): other.import_workbook(path)
        self.assertEqual(other.nodes(),[])
    def test_project_snapshot_keeps_original_code(self):
        c=self.db.add(None,0,"MASTER","Customer"); f=self.db.add(c,1,"U","Factory")
        record=project_record(self.db.nodes(),f)
        path=create_project(self.root,{**DATA,**record,"Customer Code":DATA["Customer Code"],"Plant":"P","Line":"L","Location":"Here"},GUIDE_PROFILE,False)
        meta=project_metadata(path); self.assertEqual(meta["Project Code"],"DEMO-01_A.2601")
        self.assertEqual(meta["Location Reference"],"MASTER/U")
        wb=load_workbook(next(info_path(path).glob("*.xlsx")))
        self.assertIn(("Factory Code","U"),list(wb.active.values)); wb.close()
    def test_import_conflict_rolls_back(self):
        self.db.add(None,0,"F062","Customer")
        other=MasterDB(self.root/"other.sqlite3"); other.add(None,0,"A","New"); other.add(None,0,"F062","Different")
        path=self.root/"import.xlsx"; export_workbook(path,other.nodes())
        with self.assertRaises(ValueError): self.db.import_workbook(path)
        self.assertEqual(len(self.db.nodes()),1)
