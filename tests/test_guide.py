import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from guide_core import bundled_guide,materialize_guide

class UserGuideTests(unittest.TestCase):
    def test_bundled_pdf_and_offline_copy(self):
        with tempfile.TemporaryDirectory() as d:
            p=materialize_guide(Path(d))
            self.assertEqual(p.read_bytes(),bundled_guide().read_bytes())
            self.assertTrue(p.read_bytes().startswith(b"%PDF-"))
            self.assertEqual(materialize_guide(Path(d)),p)
            q=materialize_guide(Path(d),"emd");self.assertEqual(q.read_bytes(),bundled_guide("emd").read_bytes());self.assertNotEqual(p,q)
    def test_do_not_overwrite_modified_copy(self):
        with tempfile.TemporaryDirectory() as d:
            p=materialize_guide(d); p.write_bytes(b"keep user data")
            with self.assertRaises(ValueError): materialize_guide(d)
            self.assertEqual(p.read_bytes(),b"keep user data")
    def test_invalid_document(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"broken.pdf"; p.write_bytes(b"not a pdf")
            with patch("guide_core.bundled_guide",return_value=p):
                with self.assertRaises(ValueError): materialize_guide(d)
