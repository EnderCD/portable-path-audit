import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import portable_path_audit as app


class AuditTests(unittest.TestCase):
    def fake(self, names, dirs=(), hidden=False):
        root = Path("root")
        with patch.object(app.os, "walk", return_value=iter([(root, list(dirs), names)])):
            return list(app.audit(root, hidden))

    def test_clean(self):
        self.assertEqual(self.fake(["one.wav", "two.png"]), [])

    def test_windows_device_with_extension(self):
        self.assertIn(("aux.txt", "reserved Windows device name"), self.fake(["aux.txt"]))

    def test_extended_windows_device(self):
        self.assertIn(("LPT².bin", "reserved Windows device name"), self.fake(["LPT².bin"]))

    def test_device_with_padding(self):
        self.assertIn(("COM1  .txt", "reserved Windows device name"), self.fake(["COM1  .txt"]))

    def test_invalid_character(self):
        self.assertIn(("file:x", "Windows-disallowed character"), self.fake(["file:x"]))

    def test_trailing_period_and_collision(self):
        result = self.fake(["menu", "menu."])
        self.assertIn(("menu.", "trailing space or period"), result)
        self.assertTrue(any("collision" in reason for _, reason in result))

    def test_case_collision_across_file_and_directory(self):
        self.assertTrue(any("collision" in reason for _, reason in self.fake(["FX"], ["fx"])))

    def test_unicode_equivalence(self):
        self.assertTrue(any("collision" in reason for _, reason in self.fake(["café", "cafe\u0301"])))

    def test_lengths_use_utf16(self):
        self.assertTrue(self.fake(["😀" * 128]))
        self.assertFalse(self.fake(["😀" * 127 + "a"]))

    def test_hidden_opt_in(self):
        self.assertEqual(self.fake([".bad:"], [".git"]), [])
        self.assertTrue(self.fake([".bad:"], [".git"], hidden=True))

    def test_real_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            cmd = [sys.executable, str(Path(app.__file__).resolve()), tmp]
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            result = subprocess.run(cmd + ["--invalid-option"], capture_output=True)
            self.assertEqual(result.returncode, 2)

    def test_propagates_walk_error(self):
        def fail(*args, **kwargs):
            kwargs["onerror"](PermissionError("no access"))
        with patch.object(app.os, "walk", side_effect=fail):
            with self.assertRaises(PermissionError):
                list(app.audit(Path("root")))


if __name__ == "__main__":
    unittest.main()
