import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PySide6.QtWidgets import QApplication, QDialog
from project_core import FIELDS, GUIDE_PROFILE, create_project, site_management_path
from i18n import set_language
from site_collaboration import STORE, save_record, read_collaboration
from site_collaboration_ui import SiteCollaborationDialog, RecordDialog


class WorkspaceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_open_edit_convert_filter_and_reload(self):
        with tempfile.TemporaryDirectory() as directory:
            data = {**dict.fromkeys(FIELDS,"Demo"),"Customer Code":"DEMO","Project Release Code":"2601"}
            project = create_project(Path(directory),data,GUIDE_PROFILE,False)
            set_language("vi")
            workspace = SiteCollaborationDialog(None,project)
            try:
                workspace.show()
                self.app.processEvents()
                self.assertEqual(workspace.tabs.count(),3)
                self.assertEqual(workspace.tabs.tabText(2),"Phản hồi hiện trường")
                self.assertFalse((site_management_path(project)/STORE).exists())
                form=RecordDialog(workspace,project,"PL",workspace.data,workspace.fingerprint)
                form.fields["reporter"].setText("Onsite")
                form.fields["station"].setText("Cell 1")
                form.fields["title"].setText("Test")
                form.fields["description"].setPlainText("Observation")
                form.save()
                self.assertEqual(form.result(),QDialog.DialogCode.Accepted)
                self.assertEqual(form.record["id"],"PL-001")
                workspace.reload()
                page=workspace.pages["PL"]
                self.assertEqual(page["table"].rowCount(),1)
                page["table"].selectRow(0)
                self.assertTrue(page["convert"].isEnabled())
                with patch.object(workspace,"edit") as edit:
                    workspace.convert()
                self.assertEqual(edit.call_args.kwargs["initial"]["punch_id"],"PL-001")
                page["search"].setText("not-found")
                self.assertEqual(page["table"].rowCount(),0)
                self.assertFalse(page["edit"].isEnabled())
                page["search"].clear()
                self.assertEqual(page["table"].rowCount(),1)
                self.assertEqual(workspace.metric_values["PL","open"].text(),"1")
            finally:
                workspace.close()
                set_language("en")
