"""GPDA archive rebuilds and seek-map validation."""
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


class Seekmap(unittest.TestCase):
    def test_mismatched_template(self):
        resource = gpda.pack([(b"file", b"contents")])
        root = b"resource.dat 0 4096 123 0 1 \r\n"
        child = b"\tfile 2048 8 456 \r\n"
        for template in (root, root + child + child, root + child.lstrip()):
            with self.subTest(template=template), self.assertRaises(ValueError):
                gpda.seekmap(template, resource)


if __name__ == "__main__":
    unittest.main()
