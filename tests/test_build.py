"""Phase 7 build integrity: romdiff on the disc and decrypted EBOOT, decoded archive leaves, and leftover Japanese."""
import mmap
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import disc  # noqa: E402
import extract  # noqa: E402
import gfx  # noqa: E402
import gpda  # noqa: E402
import insert  # noqa: E402
import iso9660  # noqa: E402
import pmf  # noqa: E402
import romdiff  # noqa: E402
import sfo  # noqa: E402
import staff  # noqa: E402

INTENDED_DISC_FILES = {
    disc.FIRST,
    disc.RESOURCE,
    disc.EBOOT,
    disc.SFO,
    *gfx.PNGS.values(),
    staff.MOVIE,
}
INTENDED_FIRST_LEAVES = {*extract.MEMBERS.values(), "seekmap.dat"}
INTENDED_RESOURCE_LEAVES = {leaf for leaf, _ in gfx.GIMS.values()}
JAPANESE = re.compile(r"[぀-ヿ一-鿿]")


def sector_span(lba, size):
    return range(lba * 2048, lba * 2048 + -(-size // 2048) * 2048)


@unittest.skipUnless(disc.ROM.is_file(), "no dump in rom/")
class BuildIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.tmp = Path(cls._tmp.name)
        cls.src = extract.sources()
        cls.banks, cls.values = insert.english()
        cls.writes = []
        cls.repl = {
            **insert.edits(cls.src, cls.banks, cls.values, gfx.resource_edits(), writes=cls.writes),
            **gfx.disc_edits(),
            **staff.disc_edits(),
        }
        cls.iso = build.build(cls.tmp / "built.iso", repl=cls.repl)
        cls.built_eboot = disc.read(disc.EBOOT, cls.iso)
        import pyeboot
        eboot_in = cls.tmp / "EBOOT.BIN"
        elf_out = cls.tmp / "EBOOT.ELF"
        eboot_in.write_bytes(cls.built_eboot)
        pyeboot.decrypt(str(eboot_in), str(elf_out))
        cls.built_elf = elf_out.read_bytes()

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_disc_romdiff_only_intended_files(self):
        self.assertEqual(set(self.repl), INTENDED_DISC_FILES)
        with disc.ROM.open("rb") as orig_f, self.iso.open("rb") as new_f:
            orig_list = {p.lstrip("/"): (lba, size, pos) for p, lba, size, pos in iso9660.listing(orig_f)}
            new_list = {p.lstrip("/"): (lba, size, pos) for p, lba, size, pos in iso9660.listing(new_f)}
            self.assertEqual(set(orig_list), set(new_list))
            allowed = [range(16 * 2048 + 80, 16 * 2048 + 88)]  # PVD volume space size
            for path, (old_lba, old_size, old_pos) in orig_list.items():
                new_lba, new_size, new_pos = new_list[path]
                self.assertEqual(old_pos, new_pos, path)
                if path not in INTENDED_DISC_FILES:
                    self.assertEqual((old_lba, old_size), (new_lba, new_size), path)
                    continue
                allowed.append(range(old_pos + 2, old_pos + 18))  # LBA + size in directory record
                if new_lba == old_lba:
                    allowed.append(sector_span(old_lba, max(old_size, new_size)))
                else:
                    allowed.append(sector_span(new_lba, new_size))
            with (mmap.mmap(orig_f.fileno(), 0, access=mmap.ACCESS_READ) as orig_m,
                  mmap.mmap(new_f.fileno(), 0, access=mmap.ACCESS_READ) as new_m):
                errs, _ = romdiff.check(orig_m, new_m, allowed, [])
            self.assertEqual(errs, [])

    def test_eboot_writes_and_signing(self):
        self.assertEqual(self.built_eboot[:4], b"~PSP", "EBOOT.BIN must be signed, not a plain ELF")
        program_text = [r for r in self.banks["program"] if r["status"] != "data"]
        self.assertEqual(len(self.writes), len(insert.CLOCK_PATCH) + len(program_text))
        for off, _, _ in insert.CLOCK_PATCH:
            self.assertEqual(off % 4, 0)  # single-word MIPS edits cannot swallow an interior branch target
        log_path = self.tmp / "elf_writes.txt"
        log_path.write_text(insert.format_writes(self.writes), encoding="utf-8", newline="\n")
        loaded = romdiff.load_writes(str(log_path))
        self.assertEqual(loaded, self.writes)
        errs, _ = romdiff.check(self.src["program"], self.built_elf, [], loaded)
        self.assertEqual(errs, [])

    def test_decoded_archive_leaves(self):
        built_by_archive = {}
        for archive, expected_changes in (
            (disc.FIRST, INTENDED_FIRST_LEAVES),
            (disc.RESOURCE, INTENDED_RESOURCE_LEAVES),
        ):
            orig_leaves = {k: gpda.unzip(v) for k, v in gpda.walk(disc.read(archive, disc.ROM))}
            built_leaves = {k: gpda.unzip(v) for k, v in gpda.walk(disc.read(archive, self.iso))}
            built_by_archive[archive] = built_leaves
            self.assertEqual(set(orig_leaves), set(built_leaves), archive)
            changed = {k for k in orig_leaves if orig_leaves[k] != built_leaves[k]}
            self.assertEqual(changed, expected_changes, archive)
        expected_gims = gfx.resource_edits()
        for leaf, _ in gfx.GIMS.values():
            self.assertEqual(built_by_archive[disc.RESOURCE][leaf], expected_gims[leaf], leaf)
        # Verify seekmap.dat matches the built resource.dat layout.
        built_first = built_by_archive[disc.FIRST]
        built_res = disc.read(disc.RESOURCE, self.iso)
        where = {}

        def index(data, base, prefix):
            for name, off, size in gpda.members(data):
                path = prefix + name.decode("ascii")
                where[path] = (base + off, size)
                if data[off:off + 4] == b"GPDA":
                    index(data[off:off + size], base + off, path + "/")

        index(built_res, 0, "")
        rows = built_first["seekmap.dat"].decode("ascii").splitlines()
        self.assertEqual(rows[0].split()[:3], ["resource.dat", "0", str(len(built_res))])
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
        # Verify every line table wrote all its entries.
        for bank, member in extract.MEMBERS.items():
            enc = extract.ENCODING[bank]
            built_lines = built_first[member].decode(enc).split("\r\n")
            self.assertEqual(len(built_lines), len(self.banks[bank]), bank)
            for row, got in zip(self.banks[bank], built_lines):
                want = insert.encode(bank, row, self.values.get(row["id"], row["jp"])).decode(enc)
                self.assertEqual(got, want, row["id"])

    def test_sfo_and_disc_assets(self):
        orig_sfo = sfo.read(disc.read(disc.SFO, disc.ROM))
        built_sfo = sfo.read(disc.read(disc.SFO, self.iso))
        self.assertEqual(set(orig_sfo), set(built_sfo))
        for k in orig_sfo:
            if k == "TITLE":
                self.assertEqual(built_sfo[k][4], self.values["sfo_TITLE"])
            else:
                self.assertEqual(built_sfo[k], orig_sfo[k], k)
        for name, path in gfx.PNGS.items():
            self.assertEqual(disc.read(path, self.iso), gfx.stored(name), path)
        built_pmf = disc.read(staff.MOVIE, self.iso)
        self.assertEqual(built_pmf, staff.build())
        self.assertEqual(pmf.problems(disc.read(staff.MOVIE, disc.ROM), built_pmf), [])

    def test_no_leftover_japanese_in_built_text(self):
        keep = insert.keep_jp()
        built_first = {k: gpda.unzip(v) for k, v in gpda.walk(disc.read(disc.FIRST, self.iso))}
        for bank, member in extract.MEMBERS.items():
            lines = built_first[member].decode(extract.ENCODING[bank]).split("\r\n")
            for row, line in zip(self.banks[bank], lines):
                if row["status"] == "data" or row["id"] in keep:
                    continue
                self.assertIsNone(JAPANESE.search(line), f"{row['id']}: {line!r}")
        self.assertIsNone(JAPANESE.search(sfo.read(disc.read(disc.SFO, self.iso))["TITLE"][4]))
        # Every Shift-JIS Japanese run in the built ELF's application string pool must be a data or keep_jp slot.
        allowed_slots = [
            (r["offset"], r["offset"] + r["max"] + 1)
            for r in self.banks["program"]
            if r["offset"] < 0x12A8D0 and (r["status"] == "data" or r["id"] in keep)
        ]
        runs = re.compile(rb"(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]|[\x20-\x7e\xa1-\xdf\n])+\0")
        for match in runs.finditer(self.built_elf, 0x128B44, 0x12A8D0):
            raw = match[0][:-1]
            decoded = raw.decode("shift_jis", "ignore")
            if re.search(r"[ぁ-ヿ一-鿿。！？…「」　]", decoded):
                off = match.start()
                self.assertTrue(
                    any(lo <= off < hi for lo, hi in allowed_slots),
                    f"unexpected Japanese at ELF {off:#x}: {decoded!r}",
                )


if __name__ == "__main__":
    unittest.main()
