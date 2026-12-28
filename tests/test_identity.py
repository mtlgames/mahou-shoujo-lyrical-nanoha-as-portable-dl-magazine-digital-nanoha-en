"""Repack every ISO file and GPDA leaf without edits. Run directly for the phase 3 check."""
import filecmp
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build  # noqa: E402
import disc  # noqa: E402
import gpda  # noqa: E402
import iso9660  # noqa: E402


@unittest.skipUnless(disc.ROM.is_file(), "no dump in rom/")
class Identity(unittest.TestCase):
    def unpack(self, archive, expected_leaves, expected_gzip):
        plain = {}
        compressed = 0
        for path, blob in gpda.walk(archive):
            data = gpda.unzip(blob)
            if blob.startswith(b"\x1f\x8b"):
                compressed += 1
                # Fresh deflate output can vary by zlib version. Check its header, trailer and payload.
                encoded = gpda.zip_(data)
                self.assertEqual(encoded[:10], blob[:10], path)
                self.assertEqual(encoded[-8:], blob[-8:], path)
                self.assertEqual(gpda.unzip(encoded), data, path)
            plain[path] = data
        self.assertEqual(len(plain), expected_leaves)
        self.assertEqual(compressed, expected_gzip)
        return plain

    def test_disc_identity(self):
        with disc.ROM.open("rb") as src:
            paths = [p.lstrip("/") for p, *_ in iso9660.listing(src)]
        files = {path: disc.read(path) for path in paths}
        self.assertEqual(len(files), 18)
        first = self.unpack(files[disc.FIRST], 53, 14)
        resource = self.unpack(files[disc.RESOURCE], 124, 86)
        original_map = first.pop("seekmap.dat")
        rebuilt = build.archives(first, resource)
        new_map = dict(gpda.walk(rebuilt[disc.FIRST]))["seekmap.dat"]
        self.assertEqual(gpda.unzip(new_map), original_map)
        for name in (disc.FIRST, disc.RESOURCE):
            self.assertTrue(rebuilt[name] == files[name], f"{name} differs after repacking")
        files.update(rebuilt)
        with tempfile.TemporaryDirectory() as tmp:
            out = build.build(Path(tmp) / "identity.iso", repl=files)
            self.assertTrue(filecmp.cmp(disc.ROM, out, shallow=False), "repacked ISO differs from dump")


if __name__ == "__main__":
    if not disc.ROM.is_file():
        sys.exit(f"identity check requires {disc.ROM}")
    unittest.main()
