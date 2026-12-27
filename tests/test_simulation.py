import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from project_core import create_project,GUIDE_PROFILE,LEGACY_PROFILE,profile_tree
from simulation_core import CATALOG,Environment,versions,add_environments,list_environments,normalize
from test_project_v2 import DATA

class SimulationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
    def tearDown(self): self.temp.cleanup()
    def create(self,simulations=(),profile=GUIDE_PROFILE):
        return create_project(self.root,DATA,profile,False,simulations)

    def test_all_19_profiles_and_paths(self):
        self.assertEqual(len(CATALOG),19)
        envs=[Environment(n,"2025") for n in CATALOG]
        p=self.create(envs); sim=p/"05_SIM"
        self.assertEqual(set(x.name for x in sim.iterdir()),{"05.00_Input_Models","05.02_Cycle_Time_Validation","05.03_Simulation_Reports",*(e.folder for e in envs)})
        self.assertEqual(len(list_environments(p)),19)
        for env in envs:
            folder=sim.joinpath(*env.parts)
            self.assertEqual(set(x.name for x in folder.iterdir()),set(env.sections))
            self.assertTrue((folder/"00_Project_Info"/"environment.json").is_file())
            self.assertGreater(len(versions(env.software)),100)
        self.assertIn("05_RAPID",Environment("ABB RobotStudio").sections)

    def test_no_selection_and_no_fixed_robot_simulation(self):
        p=self.create()
        self.assertEqual([c for c in profile_tree(GUIDE_PROFILE)["05_SIM"]],["05.00_Input_Models","05.02_Cycle_Time_Validation","05.03_Simulation_Reports"])
        self.assertFalse((p/"05_SIM/05.02_Robot_Simulation").exists())
        self.assertEqual(list_environments(p),[])

    def test_multiple_versions_and_old_data_preserved(self):
        p=self.create()
        old=p/"05_SIM/05.02_Robot_Simulation"; old.mkdir()
        marker=old/"native.rs"; marker.write_bytes(b"old project")
        prior=p/"05_SIM/05.01_Process_Simulation"; prior.mkdir()
        info=prior/"old.txt"; info.write_bytes(b"keep")
        env=Environment("ABB RobotStudio","2025.3")
        new=add_environments(p,[env])[0]
        native=new/"01_Station"/"native.rs"; native.write_bytes(b"new project")
        next_env=Environment("ABB RobotStudio","2026")
        add_environments(p,[next_env])
        with self.assertRaises(ValueError): add_environments(p,[env,Environment("FlexSim","2026")])
        self.assertFalse((p/"05_SIM/05.01_FlexSim").exists())
        self.assertEqual(marker.read_bytes(),b"old project")
        self.assertEqual(info.read_bytes(),b"keep")
        self.assertEqual(native.read_bytes(),b"new project")
        self.assertEqual({e for e,_ in list_environments(p)},{env,next_env})


    def test_prior_guide_numbering_remains_untouched(self):
        # Model an existing v2.4.3 project with real documents at its old paths.
        p=self.create()
        sim=p/"05_SIM"
        (sim/"05.03_Simulation_Reports").rename(sim/"05.04_Simulation_Reports")
        (sim/"05.02_Cycle_Time_Validation").rename(sim/"05.03_Cycle_Time_Validation")
        report=sim/"05.04_Simulation_Reports"/"Report.txt"
        cycle=sim/"05.03_Cycle_Time_Validation"/"CT.txt"
        report.write_bytes(b"previous report"); cycle.write_bytes(b"previous CT")
        env=Environment("ABB RobotStudio","2025.3")
        add_environments(p,[env])
        self.assertEqual(report.read_bytes(),b"previous report")
        self.assertEqual(cycle.read_bytes(),b"previous CT")
        self.assertFalse((sim/"05.02_Cycle_Time_Validation").exists())
        self.assertFalse((sim/"05.03_Simulation_Reports").exists())
        self.assertEqual([e for e,_ in list_environments(p)],[env])

    def test_custom_and_invalid(self):
        p=self.create([Environment("My Simulator","V1.2 SP3")])
        self.assertTrue((p/"05_SIM/05.01_My_Simulator/Version_V1.2_SP3/03_Simulation_Project").is_dir())
        for env in [Environment("../escape"),Environment("FlexSim","../escape"),Environment("FlexSim",""),Environment("ABB_RobotStudio","2026"),Environment("Process Simulation","2026")]:
            with self.assertRaises(ValueError): add_environments(p,[env])
        with self.assertRaises(ValueError): normalize([Environment("FlexSim","Test"),Environment("FlexSim","test")])

    def test_legacy_unchanged(self):
        p=self.create(profile=LEGACY_PROFILE)
        with self.assertRaises(ValueError): add_environments(p,[Environment("FlexSim")])
        self.assertFalse((p/"05_SIM").exists())

    def test_existing_unmanaged_folder_not_overwritten(self):
        p=self.create()
        env=Environment("FlexSim","2026")
        folder=p/"05_SIM"/env.folder/env.version_folder; folder.mkdir(parents=True)
        with self.assertRaises(ValueError): add_environments(p,[env])
        self.assertEqual(list(folder.iterdir()),[])

    def test_staging_failure_leaves_no_environment(self):
        p=self.create()
        with patch("simulation_core.json.dumps",side_effect=OSError("disk full")):
            with self.assertRaises(OSError): add_environments(p,[Environment("FlexSim")])
        self.assertFalse((p/"05_SIM/05.01_FlexSim").exists())
        self.assertFalse((p/"05_SIM/.ems-simulation.lock").exists())

    def test_read_only_discovery(self):
        p=self.create([Environment("RF::Suite","2026")])
        before={str(x.relative_to(p)):x.read_bytes() for x in p.rglob("*") if x.is_file()}
        self.assertEqual(len(list_environments(p)),1)
        self.assertEqual(before,{str(x.relative_to(p)):x.read_bytes() for x in p.rglob("*") if x.is_file()})

if __name__=="__main__": unittest.main()

