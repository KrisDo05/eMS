import hashlib
import shutil
import unittest
from unittest.mock import patch
from update_core import download_release, latest_release, asset_url, version, installer_environment, INSTALL_SCRIPT

class UpdateCoreTest(unittest.TestCase):
    def test_restart_environment(self):
        with patch.dict("os.environ",{"PYINSTALLER_RESET_ENVIRONMENT":"0","TEST_EMS_PRESERVE":"yes","PSModulePath":"wrong-shell-modules"}):
            env=installer_environment()
            self.assertEqual(env["PYINSTALLER_RESET_ENVIRONMENT"],"1")
            self.assertEqual(env["TEST_EMS_PRESERVE"],"yes")
            self.assertNotIn("PSModulePath",env)
            import os
            self.assertEqual(os.environ["PYINSTALLER_RESET_ENVIRONMENT"],"0")
        self.assertIn("$env:PYINSTALLER_RESET_ENVIRONMENT = '1'",INSTALL_SCRIPT)
    def test_versions(self):
        self.assertGreater(version("v2.0.1"),version("2.0.0"))
        with self.assertRaises(ValueError): version("v2.0.1-beta")
    def release(self):
        tag="v2.0.1"
        base=f"https://github.com/KrisDo05/eMS/releases/download/{tag}/"
        return {"tag_name":tag,"draft":False,"prerelease":False,"assets":[{"name":name,"browser_download_url":base+name} for name in ("eMS.exe","eMS.exe.sha256")]}
    def test_verified_download(self):
        payload=b"test executable"
        with patch("update_core.read",side_effect=[hashlib.sha256(payload).hexdigest().encode(),payload]):
            path=download_release(self.release(),"2.0.0")
            try: self.assertEqual(path.read_bytes(),payload)
            finally: shutil.rmtree(path.parent)
    def test_checksum_rejects_modified_payload(self):
        with patch("update_core.read",side_effect=[b"0"*64,b"modified"]):
            with self.assertRaisesRegex(ValueError,"Checksum mismatch"): download_release(self.release(),"2.0.0")
    def test_reject_downgrade_prerelease_and_other_host(self):
        with self.assertRaises(ValueError): download_release(self.release(),"2.0.2")
        with self.assertRaises(ValueError): download_release({**self.release(),"draft":True},"2.0.0")
        with self.assertRaises(ValueError): download_release({**self.release(),"prerelease":True},"2.0.0")
        with self.assertRaises(ValueError): asset_url("https://example.com/eMS.exe","eMS.exe","v2.0.1")
    def test_latest_release(self):
        with patch("update_core.read",return_value=b'{"tag_name":"v2.0.1","draft":false,"prerelease":false}'):
            self.assertEqual(latest_release()["tag_name"],"v2.0.1")
