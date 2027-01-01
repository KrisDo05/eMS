import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import date
from analytics_core import Task,Schedule,Snapshot,read_schedule,save_schedule,record_progress,progress_summary,site_matrix,curves,schedule_path,punch_summary
from project_core import create_project,GUIDE_PROFILE,LEGACY_PROFILE
from test_project_v2 import DATA

def fixture():
    return Schedule((Task("a","Design","Electrical","Cell 1","Engineer","2027-01-01","2027-01-10",40),
                     Task("b","I/O","I/O Check","Cell 1","Engineer","2027-01-06","2027-01-15",60)))

class AnalyticsCoreTests(unittest.TestCase):
    def test_weighted_comparison_and_observed_only(self):
        s=fixture();untracked=progress_summary(s,date(2027,1,10))
        self.assertIsNone(untracked["actual"]);self.assertAlmostEqual(untracked["plan"],70)
        self.assertEqual(curves(s)[1],[])
        s=record_progress(s,"2027-01-10",{"a":100,"b":30},date(2027,1,10))
        r=progress_summary(s,date(2027,1,31));self.assertEqual(r["asof"],date(2027,1,10))
        self.assertAlmostEqual(r["actual"],58);self.assertAlmostEqual(r["gap"],-12)
        self.assertEqual([t.id for t in r["due"]],["b"])
        self.assertEqual(curves(s)[1],[(date(2027,1,10),58.0)])
        cols,rows=site_matrix(s);self.assertEqual(rows,[("Cell 1",[None,30.0,None,None,None])])
    def test_date_and_snapshot_validation(self):
        s=fixture()
        for vals in ({"a":1},{"a":50,"b":101},{"a":True,"b":0}):
            with self.assertRaises(ValueError):record_progress(s,"2027-01-10",vals,date(2027,1,10))
        with self.assertRaises(ValueError):record_progress(s,"2027-01-11",{"a":50,"b":30},date(2027,1,10))
        s=record_progress(s,"2027-01-10",{"a":50,"b":30},date(2027,1,10))
        with self.assertRaises(ValueError):record_progress(s,"2027-01-09",{"a":50,"b":30},date(2027,1,10))
        s=record_progress(s,"2027-01-10",{"a":55,"b":40},date(2027,1,10))
        self.assertEqual(len(s.history),1);self.assertEqual(s.history[0].progress["a"],55)
        s=record_progress(s,"2027-01-11",{"a":60,"b":45},date(2027,1,11))
        self.assertEqual(len(s.history),2)
    def test_safe_write_both_profiles(self):
        for profile in (GUIDE_PROFILE,LEGACY_PROFILE):
            with self.subTest(profile=profile), TemporaryDirectory() as d:
                p=create_project(Path(d),DATA,profile,False);before={f:f.read_bytes() for f in p.rglob("*") if f.is_file()}
                self.assertEqual(read_schedule(p),(Schedule(),None))
                self.assertIsNone(punch_summary(p))
                s=fixture();rev=save_schedule(p,s,None)
                self.assertEqual(read_schedule(p),(s,rev))
                self.assertEqual({f:f.read_bytes() for f in before},before)
                s=record_progress(s,"2027-01-10",{"a":100,"b":20},date(2027,1,10));new=save_schedule(p,s,rev)
                with self.assertRaises(ValueError):save_schedule(p,fixture(),new)
                with self.assertRaises(ValueError):save_schedule(p,s,rev)
                s2=record_progress(s,"2027-01-11",{"a":100,"b":50},date(2027,1,11))
                new=save_schedule(p,s2,new)
                with self.assertRaises(ValueError):save_schedule(p,Schedule(s2.tasks,(Snapshot("2027-01-10",{"a":99,"b":40}),s2.history[1])),new)
                self.assertEqual(read_schedule(p)[0],s2)
                schedule_path(p).write_text("invalid",encoding="utf-8")
                with self.assertRaises(ValueError):save_schedule(p,s2,None)
                self.assertEqual(schedule_path(p).read_text(),"invalid")
    def test_invalid_baseline(self):
        with self.assertRaises(ValueError):Task("a","x","Not known","","","2027-01-01","2027-01-02",1).validate()
        with self.assertRaises(ValueError):Task("a","x","Solution","","","2027-01-02","2027-01-01",1).validate()
        with self.assertRaises(ValueError):Task("a","x","Solution","","","2027-01-01","2027-01-02",0).validate()
    def test_existing_punch_register_real_counts(self):
        from site_collaboration import _empty,_path
        import json
        with TemporaryDirectory() as d:
            p=create_project(Path(d),DATA,GUIDE_PROFILE,False)
            path=_path(p);path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(json.dumps(_empty()),encoding="utf-8")
            count,rows=punch_summary(p);self.assertEqual(count["total"],0);self.assertEqual(rows,[])
