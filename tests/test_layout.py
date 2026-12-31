"""Width, argument, and record invariants for the marker and translated builds."""
import contextlib
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import batches  # noqa: E402
import insert  # noqa: E402
import layout  # noqa: E402
import marker  # noqa: E402


class Layout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.banks = {p.stem: json.loads(p.read_text("utf8")) for p in (ROOT / "script").glob("*.json")}
        cls.rows = [r for bank in cls.banks.values() for r in bank if r["status"] != "data"]
        cls.tags = marker.markers(cls.rows)

    def test_coverage(self):
        self.assertEqual(len(self.tags), 197)
        self.assertEqual(set(map(layout.group, self.rows)), set(layout.limits()))
        for bank, records in self.banks.items():
            for r in records:
                if r["status"] == "data":
                    self.assertNotIn(r["id"], self.tags)
                else:
                    insert.encode(bank, r, self.tags[r["id"]])
        layout.measure(self.rows, self.tags)
        layout.measure(self.rows, {r["id"]: r["jp"] for r in self.rows}, original=True)

    def test_subpixel(self):
        self.assertEqual(layout.width("i" * 74 + "X"), 330)
        self.assertEqual(layout.width("W" * 25 + "X"), 459)
        self.assertEqual(layout.width(marker.fill("[63]", 509)), 509)
        self.assertEqual(layout.width("W" * 32 + "X"), 583)

    def test_layout_failures(self):
        for key, text in [("utf16_077", "M" * 28 + "I"), ("utf16_042", "M" * 25),
                          ("utf16_046", "overwrite?"), ("utf16_036", "[p]".join(["text"] * 12)),
                          ("utf16_021", "Two[n]lines"), ("utf16_017", "Yes"), ("utf16_064", "M" * 25),
                          ("utf16_067", "[n]".join(["text"] * 10)), ("utf16_085", "WWWWWW"),
                          ("utf16_114", "MMMMMMM"), ("utf16_103", "Month"), ("utf16_079", "Bad_")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                layout.measure(self.rows, {**self.tags, key: text})

    def test_byte_and_data_guards(self):
        for bank, key, bad in [("program", "elf_129428", "no argument"), ("program", "elf_12a480", "long"),
                               ("utf8", "utf8_000", "wrong id"), ("utf16", "utf16_001", "1\r\n2"),
                               ("sfo", "sfo_TITLE", "A" * 128)]:
            row = next(r for r in self.banks[bank] if r["id"] == key)
            with self.subTest(key=key), self.assertRaises(ValueError):
                insert.encode(bank, row, bad)

    def test_story_chapters_current(self):
        manifest = ROOT / "work/qa/story/manifest.tsv"
        if not manifest.is_file():
            self.skipTest("no story-pass manifest in work/qa/story/")
        rows = [line.split("\t") for line in manifest.read_text("utf-8").splitlines() if line.strip()]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            with contextlib.redirect_stdout(io.StringIO()):
                rc = batches.chapters(ROOT / "docs/synopsis.md", out)
            self.assertEqual(rc, 0)
            fresh = {p.name: hashlib.sha1(p.read_bytes()).hexdigest() for p in out.glob("*.txt")}
            recorded = {Path(path).name: sha1 for _, path, sha1, *_ in rows}
            self.assertEqual(fresh, recorded)


if __name__ == "__main__":
    unittest.main()
