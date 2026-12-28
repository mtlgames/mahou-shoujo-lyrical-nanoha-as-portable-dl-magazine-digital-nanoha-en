"""GPDA archives rebuild byte-identical with no edits, and gzip members survive a round trip."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import disc  # noqa: E402
import gpda  # noqa: E402


@unittest.skipUnless(disc.ROM.is_file(), "no dump in rom/")
class Gpda(unittest.TestCase):
    def test_identity(self):
        for name in (disc.FIRST, disc.RESOURCE):
            data = disc.read(name)
            self.assertEqual(gpda.rebuild(data, {}), data, name)

    def test_gzip(self):
        for name in (disc.FIRST, disc.RESOURCE):
            for path, blob in gpda.walk(disc.read(name)):
                if blob[:2] == b"\x1f\x8b":
                    self.assertEqual(gpda.unzip(gpda.zip_(gpda.unzip(blob))), gpda.unzip(blob), path)


if __name__ == "__main__":
    unittest.main()
