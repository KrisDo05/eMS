import tempfile,unittest,sqlite3
from pathlib import Path
from customer_master import MasterDB,project_record
from hierarchy_core import plan_reclassify,reclassify_factories

class HierarchyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.db=MasterDB(Path(self.tmp.name)/"master.sqlite3")
        self.customer=self.db.add(None,0,"F062","Example Customer")
        self.target=self.db.add(self.customer,1,"U","Example Factory")
        self.hcl=self.db.add(self.customer,1,"HCL","Home Care Liquid",contact="Contact",email="user@example.com")
        self.pcl=self.db.add(self.customer,1,"PCL","Personal Care Liquid")
        self.line=self.db.add(self.hcl,2,"L01","Existing child")
    def tearDown(self): self.tmp.cleanup()
    def test_move_preserves_ids_and_contact_and_backup(self):
        before=self.db.nodes()
        count,backup=reclassify_factories(self.db,before,self.target,[self.hcl,self.pcl])
        self.assertEqual(count,3); self.assertTrue(backup.is_file())
        after=self.db.nodes()
        self.assertEqual(project_record(after,self.hcl)["Location Reference"],"F062/U/HCL")
        self.assertEqual(project_record(after,self.line)["Location Reference"],"F062/U/HCL/L01")
        self.assertEqual(next(n for n in after if n["id"]==self.hcl)["email"],"user@example.com")
        self.assertEqual(MasterDB(backup).nodes(),before)
    def test_conflicting_target_no_changes(self):
        self.db.add(self.target,2,"PCL","Different")
        before=self.db.nodes()
        with self.assertRaisesRegex(ValueError,"same code"): reclassify_factories(self.db,before,self.target,[self.hcl,self.pcl])
        self.assertEqual(before,self.db.nodes())
    def test_cross_customer_rejected(self):
        c=self.db.add(None,0,"C2","Other"); target=self.db.add(c,1,"X","Other factory")
        before=self.db.nodes()
        with self.assertRaisesRegex(ValueError,"same customer"): reclassify_factories(self.db,before,target,[self.hcl])
        self.assertEqual(before,self.db.nodes())
    def test_stale_rejected(self):
        before=self.db.nodes(); self.db.add(self.customer,1,"A","Other")
        current=self.db.nodes()
        with self.assertRaisesRegex(ValueError,"Refresh"): reclassify_factories(self.db,before,self.target,[self.hcl])
        self.assertEqual(current,self.db.nodes())
    def test_excess_depth_rejected(self):
        a=self.db.add(self.line,3,"A","A"); b=self.db.add(a,4,"B","B"); self.db.add(b,5,"C","C")
        before=self.db.nodes()
        with self.assertRaisesRegex(ValueError,"Station"): reclassify_factories(self.db,before,self.target,[self.hcl])
        self.assertEqual(before,self.db.nodes())
    def test_target_must_not_be_source(self):
        with self.assertRaises(ValueError): plan_reclassify(self.db.nodes(),self.target,[self.target])
