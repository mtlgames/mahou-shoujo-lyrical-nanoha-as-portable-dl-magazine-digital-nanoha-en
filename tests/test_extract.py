"""Phase 4. Check the committed Japanese against the original, independently of translations."""
import json
import re
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import disc  # noqa: E402
import extract  # noqa: E402
import gpda  # noqa: E402
import sfo  # noqa: E402


def original(row, encoding):
    # Independent of the extractor's table. All characters in this revision are known.
    tokens = {"[n]": "_", "[p]": "＿", "[lf]": "\n"}
    text = re.sub(r"\[(?:n|p|lf)\]", lambda m: tokens[m[0]], row["jp"])
    return text.encode(encoding)


class Codec(unittest.TestCase):
    def test_unknown_does_not_cut_off_text(self):
        raw = b"\xff" + "あ_い＿".encode("shift_jis")
        table = extract.codec("program", [raw])
        text, used = table.decode(raw, length=len(raw))
        self.assertEqual((text, used), ("[FF]あ[n]い[p]", len(raw)))
        self.assertEqual(table.encode(text), raw)

    def test_never_overwrite_translation(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            existing = [{"id": "test", "en": "Keep me"}]
            extract.dump({"utf16": existing}, folder)
            extract.dump({"utf16": []}, folder)
            self.assertEqual(json.loads((folder / "utf16.json").read_text("utf-8")), existing)


@unittest.skipUnless(disc.ROM.is_file() or __name__ == "__main__", "no dump in rom/")
class Extraction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = extract.sources()
        cls.banks = {k: json.loads((extract.SCRIPT / f"{k}.json").read_text("utf-8"))
                     for k in cls.src}

    def test_committed_source(self):
        ids = set()
        for bank, expected in extract.extract(self.src).items():
            rows = self.banks[bank]
            self.assertEqual(len(rows), len(expected), bank)
            for row, source in zip(rows, expected):
                key = row["id"]
                self.assertNotIn(key, ids)
                ids.add(key)
                for field in ("id", "offset", "line", "jp"):
                    self.assertEqual(row.get(field), source.get(field), key)
                self.assertIsInstance(row["en"], str)
                self.assertEqual(row["status"] == "data", source["status"] == "data", key)
                if row["status"] == "data":
                    self.assertEqual(row["en"], "", key)
                if source["max"] is not None:
                    self.assertEqual(row["max"], source["max"], key)
        self.assertEqual(len(ids), 252)

    def test_whole_line_tables(self):
        for bank, enc, count in (("utf8", "utf-8", 10), ("utf16", "utf-16-le", 138)):
            rows = self.banks[bank]
            self.assertEqual([r["line"] for r in rows], list(range(count)))
            rebuilt = bytearray()
            for i, row in enumerate(rows):
                if i:
                    rebuilt.extend("\r\n".encode(enc))
                self.assertEqual(row["offset"], len(rebuilt), row["id"])
                rebuilt.extend(original(row, enc))
            self.assertEqual(rebuilt, self.src[bank], bank)
        self.assertEqual(self.banks["utf16"][35]["jp"], "　")

    def test_sfo(self):
        data = self.src["sfo"]
        titles = {k for k, v in sfo.read(data).items()
                  if isinstance(v[-1], str) and not v[-1].isascii()}
        self.assertEqual(titles, {"TITLE"})
        row, = self.banks["sfo"]
        self.assertEqual(sfo.set_str(data, "TITLE", row["jp"]), data)

    def test_program_ranges(self):
        data = self.src["program"]
        rows = self.banks["program"]
        # Scan the two pools as byte runs, without using the extractor's offsets,
        # requiring alignment or assuming a NUL precedes a string.
        runs = re.compile(rb"(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]|[\x20-\x7e\xa1-\xdf\n])+\0")
        found = {}
        for lo, hi in ((0x128B44, 0x12A8D0), (0x1308B4, 0x130DCC)):
            for match in runs.finditer(data, lo, hi):
                raw = match[0][:-1]
                # A float 1.0 ends with ASCII '?' immediately before [ERR].
                if raw.startswith(b"?[ERR]"):
                    raw = raw[1:]
                if re.search("[ぁ-ヿ一-鿿。！？…「」　＿]", raw.decode("shift_jis", "ignore")):
                    found[match.end() - 1 - len(raw)] = raw
        self.assertEqual(len(found), 103)
        self.assertEqual({r["offset"]: original(r, "shift_jis") for r in rows}, found)
        end = 0
        for row in rows:
            off = row["offset"]
            self.assertGreaterEqual(off, end)
            end = off + row["max"] + 1
            self.assertEqual(data[off:end], found[off].ljust(end - off, b"\0"), row["id"])
            self.assertEqual(end % 4, 0)

    def test_program_targets(self):
        data = self.src["program"]
        # The five issue lists and their failure messages use direct file-relative
        # pointers measured from the start of the load segment.
        for base in (0x129348, 0x129574, 0x1297C8, 0x129B9C, 0x129E30):
            ptrs = struct.unpack_from("<7I", data, base + 7 * 28)
            self.assertEqual([p + 0x54 for p in ptrs], list(range(base, base + 196, 28)))
        # All application strings are within one HI16 window. Include even possible
        # LO16 matches there to catch a reference to a suffix of a string.
        slots = {r["offset"]: r["max"] for r in self.banks["program"] if r["offset"] < 0x12A8D0}
        targets = set()
        for loc, kind in struct.iter_unpack("<II", data[0x13B3F4:0x184BB4]):
            if kind == 2:  # R_MIPS_32
                targets.add(0x54 + struct.unpack_from("<I", data, loc + 0x54)[0])
            elif kind == 6:  # R_MIPS_LO16
                targets.add(0x130054 + struct.unpack_from("<h", data, loc + 0x54)[0])
        self.assertTrue(slots.keys() <= targets)
        interior = {off + i for off, size in slots.items() for i in range(1, size + 1)}
        self.assertFalse(interior & targets)

    def test_unpacked_sweep(self):
        # Do not mask known ranges when looking for names and kana. GIM pixel
        # data has runs of palette index 0x83 that look like Shift-JIS.
        sjis = re.compile(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x7e\x80-\x96]){3,}")
        unicode_kana = re.compile(rb"(?:[\x41-\xfa]\x30){4,}|(?:\xe3[\x81-\x83][\x80-\xbf]){3,}")
        names = [n.encode(enc) for enc in ("utf-8", "utf-16-le", "shift_jis")
                 for n in ("なのは", "デジタル", "フェイト", "はやて")]
        seen = set()
        for archive in (disc.FIRST, disc.RESOURCE):
            for path, blob in gpda.walk(disc.read(archive)):
                raw = gpda.unzip(blob)
                if unicode_kana.search(raw) or any(n in raw for n in names):
                    seen.add(path)
                if sjis.search(raw):
                    self.assertTrue(path.endswith(".gim"), path)
        self.assertEqual(seen, set(extract.MEMBERS.values()))
        data = self.src["program"]
        spans = [(r["offset"], r["offset"] + r["max"] + 1) for r in self.banks["program"]]
        outside = {m.start() for m in sjis.finditer(data)
                   if not any(lo <= m.start() < hi for lo, hi in spans)}
        self.assertEqual(outside, {0xF4E8D, 0xF5021})  # character conversion tables


if __name__ == "__main__":
    unittest.main()
