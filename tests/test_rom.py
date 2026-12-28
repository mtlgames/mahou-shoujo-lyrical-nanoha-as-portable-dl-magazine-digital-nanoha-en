"""The dump in rom/ is the one listed in rom.sha1 (skipped on a clone without the dump)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_rom  # noqa: E402


class Rom(unittest.TestCase):
    @unittest.skipUnless(any((ROOT / "rom").glob("*.iso")), "no dump in rom/")
    def test_sha1(self):
        check_rom.check()


if __name__ == "__main__":
    unittest.main()
