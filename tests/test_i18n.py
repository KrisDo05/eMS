import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from i18n import language, set_language, tr, VI
from project_core import load_language, save_language, save_settings
from site_reports import REPORT_FIELDS

class LocalizationTest(unittest.TestCase):
    def tearDown(self):
        set_language("en")

    def test_switch_and_formatting(self):
        set_language("en")
        self.assertEqual(tr("Create project"),"Create project")
        set_language("vi")
        self.assertEqual(tr("Create project"),"Tạo dự án")
        self.assertEqual(tr("Destination: {path}",path="D:/Project Info"),"Đích đến: D:/Project Info")
        self.assertEqual(tr("00_COM"),"00_COM")
        self.assertEqual(tr("unmapped operating system error"),"unmapped operating system error")
        set_language("en")
        self.assertEqual(tr("Create project"),"Create project")
        with self.assertRaises(ValueError): set_language("xx")

    def test_all_report_captions_translated(self):
        set_language("vi")
        for _,caption in REPORT_FIELDS:
            self.assertIn(caption,VI)
            self.assertNotEqual(tr(caption),caption)

    def test_language_persists_and_preserves_settings(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"settings.json"
            with patch("project_core.CONFIG",path):
                self.assertEqual(load_language(),"en")
                path.write_text(json.dumps({"root":"D:/Project","unknown":42}),encoding="utf-8")
                save_language("vi")
                self.assertEqual(load_language(),"vi")
                self.assertEqual(json.loads(path.read_text()),{"root":"D:/Project","unknown":42,"language":"vi"})
                save_settings("E:/Projects")
                self.assertEqual(load_language(),"vi")
                self.assertEqual(json.loads(path.read_text())["root"],"E:/Projects")
                with self.assertRaises(ValueError): save_language("xx")
                save_language("en")
                self.assertEqual(load_language(),"en")

    def test_invalid_config_not_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"settings.json"
            path.write_text("invalid",encoding="utf-8")
            with patch("project_core.CONFIG",path):
                self.assertEqual(load_language(),"en")
                with self.assertRaises(ValueError): save_language("vi")
                self.assertEqual(path.read_text(),"invalid")
