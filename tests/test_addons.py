"""Addon extraction, identity rebuild, encoding, and width checks for all 7 magazine issues."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import addons  # noqa: E402
import addons_gfx  # noqa: E402
import gpda  # noqa: E402


class AddonUnit(unittest.TestCase):
    def test_crc32_mpeg2_known_vector(self):
        # Standard CRC-32/MPEG-2 check value for b"123456789" is 0x0376E6E7.
        self.assertEqual(addons.mpeg_crc32(b"123456789"), 0x0376E6E7)

    def test_measure_and_encode_guards(self):
        char_row = {"id": "NPJH00027_clothes_0", "issue": "NPJH00027", "file": addons.CLOTHES_LEAF,
                    "line": 0, "jp": "なのは", "en": "Nanoha", "max": None, "box": "addon_char", "status": "done"}
        outfit_row = {"id": "NPJH00027_clothes_1", "issue": "NPJH00027", "file": addons.CLOTHES_LEAF,
                      "line": 1, "jp": "メイド", "en": "Maid", "max": None, "box": "addon_outfit", "status": "done"}
        event_row = {"id": "NPJH00027_event_00", "issue": "NPJH00027", "file": addons.EVENT_LEAF,
                     "line": 0, "jp": "魔法の練習なの", "en": "Magic Practice", "max": None, "box": "addon_event", "status": "done"}
        movie_row = {"id": "NPJH00027_movie_00", "issue": "NPJH00027", "file": addons.NEWS_LEAF,
                     "line": 1, "jp": "次回予告なの", "en": "Next Time", "max": None, "box": "addon_movie", "status": "done"}
        sfo_row = {"id": "NPJH00027_sfo_TITLE", "issue": "NPJH00027", "file": "PARAM.pbp/PARAM.SFO",
                   "line": 0, "jp": "準備号", "en": "Preview", "max": 127, "box": "xmb", "status": "done"}
        with self.assertRaises(ValueError):
            addons.encode_row(event_row, "Hello, World")
        with self.assertRaises(ValueError):
            addons.encode_row(event_row, "Bad_underscore")
        with self.assertRaises(ValueError):
            addons.encode_row(sfo_row, "A" * 128)
        with self.assertRaises(ValueError):
            addons.measure_row(outfit_row, "W" * 15, char_name="Reinforce")
        with self.assertRaises(ValueError):
            addons.measure_row(event_row, "Line 1[p]Line 2[p]Line 3")
        with self.assertRaises(ValueError):
            addons.measure_row(movie_row, "W" * 15 + "[p]Body")
        addons.measure_all([char_row, outfit_row, event_row, movie_row, sfo_row],
                           {r["id"]: r["en"] for r in (char_row, outfit_row, event_row, movie_row, sfo_row)})


@unittest.skipUnless(addons.addons_present(), "no extracted addons in work/addons/memstick/")
class AddonOriginals(unittest.TestCase):
    def test_originals_match_sha1(self):
        addons.check_originals()

    def test_identity_rebuild_all_7_issues(self):
        for iss in addons.ISSUE_IDS:
            with self.subTest(issue=iss):
                rebuilt = addons.rebuild_issue(iss)
                for fn, blob in rebuilt.items():
                    orig = (addons.ORIG_DIR / iss / fn).read_bytes()
                    self.assertEqual(blob, orig, f"{iss}/{fn} differs after identity rebuild")

    def test_extract_roundtrip_all_281_strings(self):
        banks = addons.extract_all()
        total = sum(len(rows) for rows in banks.values())
        self.assertEqual(total, 281)
        for iss, rows in banks.items():
            with self.subTest(issue=iss):
                jp_values = {r["id"]: r["jp"] for r in rows}
                rebuilt = addons.rebuild_issue(iss, rows, jp_values)
                for fn, blob in rebuilt.items():
                    orig = (addons.ORIG_DIR / iss / fn).read_bytes()
                    self.assertEqual(blob, orig, f"{iss}/{fn} roundtrip differs from original")

    def test_committed_script_matches_originals(self):
        if not all((addons.SCRIPT_DIR / f"{iss}.json").is_file() for iss in addons.ISSUE_IDS):
            self.skipTest("script/addons/ not extracted yet")
        extracted = addons.extract_all()
        committed = addons.load_script()
        total = 0
        for iss in addons.ISSUE_IDS:
            self.assertEqual(len(committed[iss]), len(extracted[iss]), iss)
            for row, src in zip(committed[iss], extracted[iss]):
                total += 1
                for k in ("id", "issue", "file", "line", "jp", "max", "box"):
                    self.assertEqual(row.get(k), src.get(k), row["id"])
        self.assertEqual(total, 281)

    def test_map_updates_when_dlresource_changes(self):
        # Verify MAP.edat updates offsets, sizes and CRC-32/MPEG-2 when a leaf grows.
        iss = "NPJH00027"
        orig_dl = (addons.ORIG_DIR / iss / "DLRESOURCE.edat").read_bytes()
        orig_map = (addons.ORIG_DIR / iss / "MAP.edat").read_bytes()
        leaves = dict(gpda.walk(orig_dl))
        grown = leaves[addons.NEWS_LEAF] + ("X" * 2048).encode("utf-16-le")
        new_dl = gpda.rebuild_plain(orig_dl, {addons.NEWS_LEAF: grown})
        self.assertGreater(len(new_dl), len(orig_dl))
        new_map = addons.rebuild_map(orig_map, orig_dl, new_dl)
        self.assertNotEqual(new_map, orig_map)
        plain = addons.unpack_map(new_map).decode("ascii").splitlines()
        self.assertEqual(plain[0].split()[:3], ["dlresource.dat", "0", str(len(new_dl))])
        self.assertEqual(int(plain[0].split()[3]), addons.mpeg_crc32(new_dl))

    def test_addon_pbp_graphics(self):
        for name, found in addons_gfx.all_problems().items():
            with self.subTest(name=name):
                self.assertEqual(found, [])

    def test_build_all_no_leftover_japanese_and_valid_containers(self):
        import io
        import re
        import tempfile
        from PIL import Image
        import sfo

        jp_re = re.compile(r"[぀-ヿ一-鿿]")
        banks, values = addons.english()
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td)
            addons.build_all(out_dir=out_dir)
            for iss in addons.ISSUE_IDS:
                d = out_dir / iss
                dl = (d / "DLRESOURCE.edat").read_bytes()
                mp = (d / "MAP.edat").read_bytes()
                pbp = (d / "PARAM.pbp").read_bytes()
                # MAP.edat must unpack with valid CRC-32/MPEG-2 and match dlresource.dat size & hash.
                plain_map = addons.unpack_map(mp).decode("ascii").splitlines()
                self.assertEqual(plain_map[0].split()[:3], ["dlresource.dat", "0", str(len(dl))])
                self.assertEqual(int(plain_map[0].split()[3]), addons.mpeg_crc32(dl))
                # Only the 4 text leaves in DLRESOURCE.edat may differ from original; Scene.csv stays identical.
                orig_leaves = dict(gpda.walk((addons.ORIG_DIR / iss / "DLRESOURCE.edat").read_bytes()))
                new_leaves = dict(gpda.walk(dl))
                self.assertEqual(set(orig_leaves), set(new_leaves))
                changed = {k for k in orig_leaves if orig_leaves[k] != new_leaves[k]}
                self.assertEqual(changed, {addons.CLOTHES_LEAF, addons.EVENT_LEAF, addons.THEME_LEAF, addons.NEWS_LEAF})
                self.assertEqual(new_leaves["dlclock.dat/text.dat/Scene.csv"], orig_leaves["dlclock.dat/text.dat/Scene.csv"])
                # Zero Japanese in all 4 text leaves and PARAM.pbp SFO TITLE.
                for leaf, enc in (
                    (addons.CLOTHES_LEAF, "cp932"),
                    (addons.EVENT_LEAF, "cp932"),
                    (addons.THEME_LEAF, "utf-16-le"),
                    (addons.NEWS_LEAF, "utf-16-le"),
                ):
                    self.assertIsNone(jp_re.search(new_leaves[leaf].decode(enc)), f"{iss} {leaf}")
                _, secs = addons.unpack_pbp(pbp)
                title = sfo.read(secs["PARAM.SFO"])["TITLE"][4]
                self.assertEqual(title, values[f"{iss}_sfo_TITLE"])
                self.assertIsNone(jp_re.search(title))
                for key, want_size in (("ICON0.PNG", (144, 80)), ("PIC0.PNG", (310, 180)), ("PIC1.PNG", (480, 272))):
                    im = Image.open(io.BytesIO(secs[key]))
                    self.assertEqual(im.size, want_size, f"{iss} {key}")


if __name__ == "__main__":
    unittest.main()
