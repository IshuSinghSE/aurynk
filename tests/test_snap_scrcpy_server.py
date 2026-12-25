"""The Snap builds the scrcpy client, so its server has to be the same release."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class TestSnapScrcpyServer(unittest.TestCase):
    def setUp(self):
        snapcraft = (ROOT / "snapcraft.yaml").read_text()
        self.part = snapcraft.split("\n  scrcpy:\n")[1].split("\n  adb:\n")[0]

    def test_downloads_the_server_matching_the_client(self):
        client = re.search(r"archive/refs/tags/v([\d.]+)\.tar\.gz", self.part).group(1)
        url = f"releases/download/v{client}/scrcpy-server-v{client}"
        self.assertIn(url, self.part)

    def test_checks_the_download(self):
        self.assertRegex(self.part, r"\b[0-9a-f]{64}\b")
        self.assertIn("sha256sum -c", self.part)

    def test_no_binaries_are_kept_in_the_repository(self):
        self.assertFalse((ROOT / "vendor").exists())
        self.assertNotIn("vendor/", self.part)


if __name__ == "__main__":
    unittest.main()
