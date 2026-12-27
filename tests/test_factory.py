import tempfile
import unittest
from pathlib import Path
from openpyxl import load_workbook
from customer_master import MasterDB
from factory_core import save_children,export_factory,import_factory,KEYS

class FactoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.db=MasterDB(self.root/"master.sqlite3")
        c=self.db.add(None,0,"C","Customer"); self.a=self.db.add(c,1,"U","Factory U"); self.b=self.db.add(c,1,"MSI","Factory MSI")
    def tearDown(self): self.tmp.cleanup()
    def node(self,id): return next(n for n in self.db.nodes() if n["id"]==id)
    def children(self,id): return [n for n in self.db.nodes() if n["parent"]==id]
    def row(self,code,name): return (None,dict(code=code,name=name))
    def test_batch_scoped_and_edit(self):
        self.assertEqual(save_children(self.db,self.node(self.a),[],[self.row("PCL","Personal"),self.row("HCL","Home")]),(2,0))
        self.assertEqual(save_children(self.db,self.node(self.b),[],[self.row("PCL","Other")]),(1,0))
        old=self.children(self.a); rows=[(n["id"],{**n,"name":"Updated" if n["code"]=="PCL" else n["name"]}) for n in old]
        self.assertEqual(save_children(self.db,self.node(self.a),old,rows),(0,1))
        self.assertEqual(self.children(self.b)[0]["name"],"Other")
    def test_duplicate_and_stale_rollback(self):
        with self.assertRaises(ValueError): save_children(self.db,self.node(self.a),[],[self.row("P","One"),self.row("p","Two")])
        self.assertEqual(self.children(self.a),[])
        self.db.add(self.a,2,"P","Plant")
        with self.assertRaises(ValueError): save_children(self.db,self.node(self.a),[],[self.row("Q","New")])
        self.assertEqual(len(self.children(self.a)),1)
    def test_no_delete_existing(self):
        self.db.add(self.a,2,"P","Plant")
        with self.assertRaises(ValueError): save_children(self.db,self.node(self.a),self.children(self.a),[])
        self.assertEqual(len(self.children(self.a)),1)
    def test_excel_roundtrip_factory_only(self):
        p=self.db.add(self.a,2,"PCL","Plant")
        l=self.db.add(p,3,"L1","Line",contact="Main")
        self.db.add(l,4,"C1","Cell")
        self.db.add(self.b,2,"F5","Other")
        file=self.root/"factory.xlsx"; export_factory(file,self.db.nodes(),self.a)
        wb=load_workbook(file); self.assertEqual(wb.sheetnames,["Factory_Info","Plants","Lines","Cells","Stations","Contacts"])
        self.assertEqual([c.value for c in wb["Plants"][1]],["Plant Code","Plant Name","Location"])
        self.assertEqual(wb["Plants"]["A2"].value,"PCL"); self.assertEqual(wb["Plants"].max_row,2)
        self.assertEqual(wb["Contacts"]["A2"].value,"PCL/L1")
        wb.close()
        other=MasterDB(self.root/"other.sqlite3"); c=other.add(None,0,"C","Customer"); a=other.add(c,1,"U","Factory U")
        self.assertEqual(import_factory(other,file,a),(3,0))
        self.assertEqual(import_factory(other,file,a),(0,3))
        self.assertEqual(next(n for n in other.nodes() if n["code"]=="L1")["contact"],"Main")
    def test_template_add_and_wrong_factory(self):
        file=self.root/"template.xlsx"; export_factory(file,self.db.nodes(),self.a,True)
        wb=load_workbook(file); wb["Plants"]["A2"]="HCL"; wb["Plants"]["B2"]="Home"; wb.save(file); wb.close()
        with self.assertRaises(ValueError): import_factory(self.db,file,self.b)
        self.assertEqual(self.children(self.a),[])
        self.assertEqual(import_factory(self.db,file,self.a),(1,0))
    def test_invalid_child_import_rolls_back(self):
        file=self.root/"template.xlsx"; export_factory(file,self.db.nodes(),self.a,True)
        wb=load_workbook(file); wb["Plants"]["A2"]="P"; wb["Plants"]["B2"]="Plant"; wb["Lines"]["A2"]="WRONG"; wb["Lines"]["B2"]="L"; wb["Lines"]["C2"]="Line"; wb.save(file); wb.close()
        with self.assertRaises(ValueError): import_factory(self.db,file,self.a)
        self.assertEqual(self.children(self.a),[])
