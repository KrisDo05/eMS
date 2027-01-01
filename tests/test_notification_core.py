import hashlib
import shutil
import unittest
from unittest.mock import patch

from notification_core import NoticePolicy, parse_release, note_lines, release_notes, SNOOZE_SECONDS
from update_core import download_verified_release

def release_fixture(tag="v99.0.0"):
    base = f"https://github.com/KrisDo05/eMS/releases/download/{tag}/"
    return {"tag_name":tag,"draft":False,"prerelease":False,"published_at":"2027-01-01T00:00:00Z",
            "body":"<!-- ems:vi -->\n## Tính năng mới\n- **Thông báo**\n<!-- ems:en -->\n## New features\n- **Notifications**",
            "assets":[{"name":name,"browser_download_url":base+name,"size":58173828 if not name.endswith(".sha256") else 66}
                      for name in ("eMS.exe","eMS.exe.sha256","eMS-portable.zip","eMS-portable.zip.sha256")]}

class NotificationCoreTests(unittest.TestCase):
    def test_release_metadata_and_package_readiness(self):
        raw=release_fixture();n=parse_release(raw)
        self.assertEqual(n.tag,"v99.0.0")
        self.assertTrue(n.published)
        self.assertEqual(n.sizes["eMS.exe"],58173828)
        self.assertTrue(n.package_ready("eMS.exe"))
        self.assertTrue(n.package_ready("eMS-portable.zip"))
        self.assertTrue(n.url.endswith("/v99.0.0"))
        raw["assets"][1]["browser_download_url"]="https://example.invalid/eMS.exe.sha256"
        self.assertFalse(parse_release(raw).package_ready("eMS.exe"))
        raw["assets"][0]["size"]=True
        self.assertNotIn("eMS.exe",parse_release(raw).sizes)
    def test_stable_release_only(self):
        for flag in ("draft","prerelease"):
            self.assertIsNone(parse_release({**release_fixture(),flag:True}))
        with self.assertRaises(ValueError):parse_release(release_fixture("v2.0.0-beta"))
        with self.assertRaises(ValueError):parse_release([])
    def test_bilingual_and_inert_notes(self):
        body=release_fixture()["body"]
        self.assertEqual(note_lines(body,"vi"),[("heading","Tính năng mới"),("bullet","Thông báo")])
        self.assertEqual(note_lines(body,"en"),[("heading","New features"),("bullet","Notifications")])
        self.assertEqual(release_notes("Legacy notes","vi"),"Legacy notes")
        self.assertEqual(note_lines("<img src=x>","vi"),[("text","<img src=x>")])
    def test_read_and_snooze_and_new_version(self):
        p=NoticePolicy();tag="v99.0.0"
        self.assertTrue(p.unread(tag,1000))
        p.mark_read(tag);self.assertFalse(p.unread(tag,1000))
        p.remind(tag,1000)
        self.assertFalse(p.unread(tag,1000+SNOOZE_SECONDS-1))
        self.assertTrue(p.unread(tag,1000+SNOOZE_SECONDS))
        self.assertTrue(p.unread("v99.0.1",1001))
        p.skip(tag)
        self.assertFalse(p.unread(tag,1000000))
        clone=NoticePolicy.from_dict(p.as_dict())
        self.assertEqual(p.as_dict(),clone.as_dict())
        self.assertTrue(clone.unread("v99.0.1",1000000))
    def test_invalid_settings(self):
        p=NoticePolicy.from_dict({"read":"bad","snoozed":object(),"until":float("nan"),"skipped":"v1.0.0"})
        self.assertEqual((p.read,p.snoozed,p.until,p.skipped),("","",0,"v1.0.0"))
    def test_download_retains_published_sha256(self):
        payload=b"test executable";expected=hashlib.sha256(payload).hexdigest()
        with patch("update_core.read",side_effect=[expected.encode(),payload]):
            receipt=download_verified_release(release_fixture(),"3.6.0")
        try:
            self.assertEqual(receipt.path.read_bytes(),payload)
            self.assertEqual(receipt.sha256,expected)
        finally:shutil.rmtree(receipt.path.parent)
