"""The facts in docs/re/ that later phases build on, checked against the dump."""
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build  # noqa: E402
import disc  # noqa: E402
import gpda  # noqa: E402


def leaves(name):
    return dict(gpda.walk(disc.read(name)))


@unittest.skipUnless(disc.ROM.is_file(), "no dump in rom/")
class Recon(unittest.TestCase):
    def test_docs(self):
        for name in ("containers", "text", "program", "graphics"):
            self.assertTrue((ROOT / "docs/re" / f"{name}.md").is_file(), name)

    def test_seekmap_is_the_layout_of_resource_dat(self):
        self.check_map(leaves(disc.FIRST)["seekmap.dat"], disc.read(disc.RESOURCE))

    def test_seekmap_tracks_growth(self):
        path = "block.dat/game.dat/ball0.gim"
        changed = random.Random(0).randbytes(4096)  # incompressible, forces later archives to move
        rebuilt = build.archives({}, {path: changed})
        res = rebuilt[disc.RESOURCE]
        self.assertGreater(len(res), len(disc.read(disc.RESOURCE)))
        self.assertEqual(gpda.unzip(dict(gpda.walk(res))[path]), changed)
        self.check_map(dict(gpda.walk(rebuilt[disc.FIRST]))["seekmap.dat"], res)

    def check_map(self, stored_map, res):
        where = {}

        def index(data, base, prefix):
            for name, off, size in gpda.members(data):
                path = prefix + name.decode("ascii")
                where[path] = (base + off, size)
                if data[off:off + 4] == b"GPDA":
                    index(data[off:off + size], base + off, path + "/")

        index(res, 0, "")
        rows = gpda.unzip(stored_map).decode("ascii").splitlines()
        self.assertEqual(rows[0].split()[:3], ["resource.dat", "0", str(len(res))])
        stack, seen = [], set()
        for row in rows[1:]:
            depth = len(row) - len(row.lstrip("\t"))
            name, off, size = row.split()[:3]
            del stack[depth - 1:]
            stack.append(name)
            path = "/".join(stack)
            self.assertEqual((int(off), int(size)), where[path], path)
            seen.add(path)
        self.assertEqual(seen, set(where))

    def test_string_table(self):
        blob = next(v for k, v in leaves(disc.FIRST).items() if k.startswith("text.dat/utf16"))
        data = gpda.unzip(blob)
        lines = data.decode("utf-16-le").split("\r\n")
        self.assertNotIn(lines[0][0], "\ufeff\ufffe")  # no byte-order mark
        self.assertEqual(lines[0], "\uff10")
        self.assertEqual(len(lines), 138)
        self.assertEqual(data, "\r\n".join(lines).encode("utf-16-le"))


if __name__ == "__main__":
    unittest.main()
