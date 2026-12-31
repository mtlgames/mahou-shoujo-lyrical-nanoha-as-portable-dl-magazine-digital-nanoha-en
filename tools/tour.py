"""Phase 8/9 QA tour, text coverage, inkbox alignment and freeze checks for Digital Nanoha.

    python -X utf8 tools/tour.py export
    python -X utf8 tools/tour.py run [--rom ISO] [--out DIR] [--cover DIR] [--jobs N] [--only NAME,..] [--force]
    python -X utf8 tools/tour.py inkbox [--dir work/qa/tour]
    python -X utf8 tools/tour.py freeze [--rom ISO] [--jobs N]

Runs cold-boot PPSSPP tours across all disc-only screens, addon screens (when work/addons/memstick exists), live
staff.pmf playback (all 19 cards), XMB PNG assets, and the string viewer (remaining utf16 and live-RAM EBOOT strings).
Writes build/strings.tsv, build/text.tsv, contact sheets under --out/<scene>/*sheet*.png and TEXT coverage logs under
--cover/<scene>/log.txt (for textcover.py and qa_gate.py scope)."""
import argparse
import hashlib
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools/debug"))
import disc  # noqa: E402
import extract  # noqa: E402
import gfx  # noqa: E402
import insert  # noqa: E402
import layout  # noqa: E402
import sfo  # noqa: E402
import skill  # noqa: E402
import staff  # noqa: E402

sys.path.append(str(Path(skill.SKILL) / "scripts"))
import pool  # noqa: E402
import psp  # noqa: E402
import warp  # noqa: E402

SHEET_PY = Path(skill.SKILL) / "scripts" / "sheet.py"
INKBOX_PY = Path(skill.SKILL) / "scripts" / "inkbox.py"
ADDON_MS = ROOT / "work" / "addons" / "memstick"
BUILD_STRINGS = ROOT / "build" / "strings.tsv"
BUILD_TEXT = ROOT / "build" / "text.tsv"
DIALOG_CROP = "36,18,408,238"
ALARM_CROP = "40,120,428,60"
TITLE_COPY_CROP = "110,236,260,36"
VINE_TITLE_CROP = "200,176,120,96"
VINE_HELP_CROP = "12,2,276,174"


def string_addr(row):
    """Stable unique hex ID per non-data string (ELF strings use their relocated MIPS RAM address)."""
    key = row["id"]
    if key.startswith("utf16_"):
        return 0x10000 + row["line"]
    if key.startswith("elf_"):
        return warp.BASE + (row["offset"] - 0x54)
    if key.startswith("utf8_"):
        return 0x20000 + row["line"]
    if key == "sfo_TITLE":
        return 0x30000
    raise ValueError(f"unknown string id {key}")


def non_data_rows():
    banks, values = insert.english()
    rows = [r for rows_ in banks.values() for r in rows_ if r["status"] != "data"]
    return rows, values


def export_build_tables():
    """Write build/strings.tsv (for textcover.py) and build/text.tsv (for qa_gate.py --export)."""
    rows, values = non_data_rows()
    BUILD_STRINGS.parent.mkdir(parents=True, exist_ok=True)
    BUILD_STRINGS.write_text(
        "".join(f"{r['id']}\t{string_addr(r):08X}\n" for r in rows),
        encoding="utf-8",
        newline="\n",
    )
    BUILD_TEXT.write_text(
        "id\tgroup\tjp\ten\n"
        + "".join(
            f"{r['id']}\t{layout.group(r)}\t{r['jp']}\t{values[r['id']]}\n"
            for r in rows
        ),
        encoding="utf-8",
        newline="\n",
    )
    return rows, values


def make_sheet(inputs, out_png, *, cols=2, div=1, zoom=None, crop=None, rotate=0):
    """Build one contact sheet via the skill's sheet.py."""
    cmd = [sys.executable, "-X", "utf8", str(SHEET_PY), *[str(p) for p in inputs],
           "--cols", str(cols), "--max", str(max(16, len(inputs))), "--out", str(out_png)]
    if crop:
        cmd += ["--crop", crop]
    if rotate:
        cmd += ["--rotate", str(rotate)]
    if zoom:
        cmd += ["--zoom", str(zoom)]
    else:
        cmd += ["--div", str(div)]
    out_png.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"sheet.py failed for {out_png}: {r.stdout}\n{r.stderr}")


class TourRun(warp.Run):
    """warp.Run that supports relative step(), optional memstick/sav, and libfont 0x281F0 text logging."""

    def __init__(self, iso, out, *, gates=False, state=None, memstick=None, sav=None, trace_text=True):
        self.changes = []
        self.lines_seen = []
        self.cur = 0
        self.trace_text = trace_text
        if memstick or sav:
            out.mkdir(parents=True, exist_ok=True)
            ms = Path(memstick) if memstick else out / "memstick"
            if not memstick:
                shutil.rmtree(ms, ignore_errors=True)
            if sav:
                psp.seed_saves(str(ms), str(sav))
            psp.Run.__init__(self, psp.find_emu(None), str(iso), str(out), state and str(state), memstick=str(ms))
            self.deadline = time.monotonic() + 300
            self.ws.s.settimeout(600)
            if gates == "options":
                pc = warp.BASE + 0x6DF48
                assert self.ws.mem(pc, 4) == struct.pack("<I", 0x24050024)
                self.write(pc, struct.pack("<I", 0x24050010))
            elif gates:
                for a in warp.GATES:
                    old, = struct.unpack("<I", self.ws.mem(warp.BASE + a, 4))
                    assert old >> 26 == 0x23
                    self.write(warp.BASE + a, struct.pack("<I", warp.LI_V0_1))
            self.ws.call("cpu.breakpoint.add", address=warp.SET_STATE, enabled=True)
        else:
            super().__init__(iso, out, gates, state=state)
            self.deadline = time.monotonic() + 300
        if trace_text:
            self.ws.call("cpu.breakpoint.add", address=warp.BASE + 0x281F0, enabled=True)

    def wait_stop(self, target):
        r = psp.Run.wait_stop(self, target)
        if time.monotonic() > self.deadline:
            raise TimeoutError("Tour run exceeded deadline")
        pc = self.ws.call("cpu.status")["pc"]
        if pc == warp.SET_STATE:
            self.changes.append((self.frame(), self.reg("ra") - warp.BASE, self.reg("a1")))
        elif self.trace_text and pc == warp.BASE + 0x281F0:
            n = self.reg("s0") * 2
            if 0 < n <= 512:
                s = self.ws.mem(self.reg("s2") - n, n).decode("utf-16-le", "replace")
                self.lines_seen.append(s)
        return r

    def step(self, route_str):
        for n, keys in warp.route(route_str):
            self.press(keys)
            self.cur += n
            self.run_to(self.cur)
        self.press(set())

    def load_reset(self, state):
        self.load(state)
        self.cur = 0
        self.deadline = time.monotonic() + 300


def match_lines_to_ids(lines_seen, rows, values, *, context_ids=None):
    """Map actual runtime libfont lines back to non-data string IDs for textcover.py."""
    seen = set(lines_seen)
    joined = "\n".join(lines_seen)
    matched = set()
    by_id = {r["id"]: r for r in rows}

    def line_present(part):
        if not part:
            return True
        if part in seen:
            return True
        # Numbers / substitutions inside lines (e.g. "Installing it requires 544 KB...", "%s could not be loaded.")
        if "%s" in part or "%d" in part:
            pat = re.escape(part).replace(re.escape("%s"), ".+").replace(re.escape("%d"), r"\d+")
            return any(re.fullmatch(pat, s) for s in seen)
        return False

    for r in rows:
        key = r["id"]
        if key.startswith(("utf8_", "sfo_")):
            continue
        if context_ids is not None and key not in context_ids:
            continue
        val = values[key]
        if "dup" in r:
            # Match assembled split message (e.g. 63 + number + 64)
            left_id = r["dup"]
            right_id = f"utf16_{int(left_id[-3:]) + 1:03}"
            left_parts = [p for p in layout.lines(values[left_id]) if p]
            right_parts = [p for p in layout.lines(values[right_id]) if p]
            join_pat = re.escape(left_parts[-1]) + r"\d+" + re.escape(right_parts[0])
            if (all(line_present(p) for p in left_parts[:-1])
                    and all(line_present(p) for p in right_parts[1:])
                    and any(re.search(join_pat, s) for s in seen)):
                matched.add(left_id)
                matched.add(right_id)
            continue
        parts = [p for p in layout.lines(val) if p]
        if not parts:
            continue
        if key in ("utf16_000", "utf16_001", "utf16_002", "utf16_003", "utf16_004",
                   "utf16_005", "utf16_006", "utf16_007", "utf16_008", "utf16_009",
                   "utf16_010", "utf16_011", "utf16_012", "utf16_013", "utf16_014"):
            if val in seen or (len(val) == 1 and any(val in s for s in seen if len(s) <= 20)):
                matched.add(key)
            continue
        if all(line_present(p) for p in parts):
            matched.add(key)
    # Also check exact issue names that appear inside "%s" lines
    for r in rows:
        if r["id"].startswith("elf_") and layout.group(r) == "issue":
            if values[r["id"]] in joined:
                matched.add(r["id"])
    return matched


def write_cover_log(cover_dir, scene, ids, rows):
    if not cover_dir:
        return
    by_id = {r["id"]: r for r in rows}
    d = cover_dir / scene
    d.mkdir(parents=True, exist_ok=True)
    lines = [f"TEXT {string_addr(by_id[i]):08X}\n" for i in sorted(ids) if i in by_id]
    (d / "log.txt").write_text("".join(lines), encoding="utf-8", newline="\n")


def copy_addon_memstick(dst):
    if not ADDON_MS.is_dir():
        raise FileNotFoundError(f"Addon memstick missing: {ADDON_MS}")
    shutil.copytree(ADDON_MS, dst)
    return dst


def raw_shot(run, frames_dir, name):
    p = Path(run.shot(name))
    dst = frames_dir / name
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(p, dst)
    if psp.blank(str(dst)):
        raise RuntimeError(f"Blank frame: {dst}")
    return dst


# ---- Individual scene runners ----

def scene_boot_save_flow(iso, out_dir, cover_dir, rows, values, is_en):
    sdir = out_dir / "boot_save_flow"
    fdir = sdir / "frames"
    fdir.mkdir(parents=True, exist_ok=True)
    covered = set()
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        run = TourRun(iso, tmp / "create", gates=False)
        try:
            title_got = run.ws.call("game.status")["game"]["title"]
            if is_en and title_got != values["sfo_TITLE"]:
                raise RuntimeError(f"XMB title mismatch: {title_got!r} != {values['sfo_TITLE']!r}")
            covered.add("sfo_TITLE")
            run.step("580 -")
            f1 = raw_shot(run, fdir, "01_save_prompt.png")
            run.step("6 circle;300 -")
            f2 = raw_shot(run, fdir, "02_save_created.png")
            sfo_path = Path(run.ms) / "PSP/SAVEDATA/NPJH00031/PARAM.SFO"
            if not sfo_path.is_file():
                raise RuntimeError("Game did not create PSP/SAVEDATA/NPJH00031/PARAM.SFO")
            save_sfo = sfo.read(sfo_path.read_bytes())
            for i, k in enumerate(("TITLE", "SAVEDATA_TITLE", "SAVEDATA_DETAIL"), 1):
                uid = f"utf8_{i:03d}"
                if is_en and save_sfo[k][4] != values[uid]:
                    raise RuntimeError(f"Save SFO {k} mismatch: {save_sfo[k][4]!r} != {values[uid]!r}")
                covered.add(uid)
            saved = sdir / "savedata" / "NPJH00031"
            shutil.rmtree(saved.parent, ignore_errors=True)
            shutil.copytree(sfo_path.parent, saved)
            if is_en:
                covered |= match_lines_to_ids(run.lines_seen, rows, values)
        finally:
            run.close()
        # Cold boot WITH the created save: verifies loading completes and enters title -> main menu
        run2 = TourRun(iso, tmp / "with_save", gates=False, sav=saved)
        try:
            run2.step("240 -")
            f3 = raw_shot(run2, fdir, "03_boot_with_save_load.png")
            run2.step("1500 -;6 start;500 -")
            f4 = raw_shot(run2, fdir, "04_boot_with_save_menu.png")
            if is_en:
                covered |= match_lines_to_ids(run2.lines_seen, rows, values)
        finally:
            run2.close()
    make_sheet([f1, f2, f3, f4], sdir / "sheet.png", cols=2, div=1)
    make_sheet([f1, f2], sdir / "sheet_crop.png", cols=1, crop=DIALOG_CROP, zoom=2)
    write_cover_log(cover_dir, "boot_save_flow", covered, rows)


def scene_title(iso, out_dir, cover_dir, rows, values, is_en):
    sdir = out_dir / "title"
    fdir = sdir / "frames"
    fdir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        run = TourRun(iso, Path(td) / "run", gates=False)
        try:
            run.step("@title;100 -")
            f1 = raw_shot(run, fdir, "01_title.png")
            covered = match_lines_to_ids(run.lines_seen, rows, values) if is_en else set()
        finally:
            run.close()
    make_sheet([f1], sdir / "sheet.png", cols=1, div=1)
    make_sheet([f1], sdir / "sheet_copyright_crop.png", cols=1, crop=TITLE_COPY_CROP, zoom=3)
    write_cover_log(cover_dir, "title", covered, rows)


def scene_main_menu(iso, out_dir, cover_dir, rows, values, is_en):
    sdir = out_dir / "main_menu"
    fdir = sdir / "frames"
    fdir.mkdir(parents=True, exist_ok=True)
    menu_ids = {f"utf16_{i:03d}" for i in range(21, 41) if i != 35}
    with tempfile.TemporaryDirectory() as td:
        run = TourRun(iso, Path(td) / "run", gates=False)
        try:
            run.step("@boot")
            frames = [raw_shot(run, fdir, "01_menu_clock.png")]
            for idx, name in enumerate(("02_menu_block", "03_menu_movie", "04_menu_theme", "05_menu_staff"), 2):
                run.step("6 down;60 -")
                frames.append(raw_shot(run, fdir, f"{name}.png"))
            covered = match_lines_to_ids(run.lines_seen, rows, values, context_ids=menu_ids) if is_en else set()
        finally:
            run.close()
    make_sheet(frames, sdir / "sheet.png", cols=2, div=1)
    write_cover_log(cover_dir, "main_menu", covered, rows)


def scene_no_data_dialogs(iso, out_dir, cover_dir, rows, values, is_en):
    sdir = out_dir / "no_data_dialogs"
    fdir = sdir / "frames"
    fdir.mkdir(parents=True, exist_ok=True)
    specs = [
        ("01_need_data_clock.png", False, "@boot;6 circle;200 -", {"elf_129f74", "utf16_016"}),
        ("02_need_data_movie.png", False, "@boot;6 down;40 -;6 down;40 -;6 circle;200 -", {"elf_1298c8", "utf16_016"}),
        ("03_need_data_theme.png", False, "@boot;6 down;40 -;6 down;40 -;6 down;40 -;6 circle;200 -", {"elf_129674", "utf16_016"}),
        ("04_load_failed.png", True, "@boot;6 circle;200 -", {"elf_129f10", "elf_129e30", "utf16_016"}),
        ("05_block_vertical.png", False, "@boot;6 down;40 -;6 circle;200 -", {"elf_1294b8"}),
    ]
    frames, covered = [], set()
    with tempfile.TemporaryDirectory() as td:
        for fname, gates, rstr, ctx in specs:
            run = TourRun(iso, Path(td) / fname[:-4], gates=gates)
            try:
                run.step(rstr)
                frames.append(raw_shot(run, fdir, fname))
                if is_en:
                    covered |= match_lines_to_ids(run.lines_seen, rows, values, context_ids=ctx | {f"utf16_{i:03d}" for i in range(15, 41)})
            finally:
                run.close()
    make_sheet(frames, sdir / "sheet.png", cols=2, div=1)
    make_sheet(frames, sdir / "sheet_crop.png", cols=1, crop=DIALOG_CROP, zoom=2)
    write_cover_log(cover_dir, "no_data_dialogs", covered, rows)


def scene_clock_settings(iso, out_dir, cover_dir, rows, values, is_en):
    sdir = out_dir / "clock_settings"
    fdir = sdir / "frames"
    fdir.mkdir(parents=True, exist_ok=True)
    clock_ids = {f"utf16_{i:03d}" for i in range(82, 135)} | {"utf16_017", "elf_12a844"}
    with tempfile.TemporaryDirectory() as td:
        run = TourRun(iso, Path(td) / "run", gates="options")
        try:
            run.step("@boot;6 circle;240 -")
            f1 = raw_shot(run, fdir, "01_default.png")
            # Adjust Birthday to 12/31 (col0: 01 -> down -> 12; right -> col1: 01 -> down -> 31; left; left)
            run.step("6 right;20 -;6 down;20 -;6 right;20 -;6 down;20 -;6 left;20 -;6 left;20 -")
            # Move to Row 1 Alarm -> set 23:59 (right -> down -> 23; right -> down -> 59; left; left)
            run.step("6 down;20 -;6 right;20 -;6 down;20 -;6 right;20 -;6 down;20 -;6 left;20 -;6 left;20 -")
            # Move down to Row 3 Alarm Pattern (Row 2 is Volume, Row 3 is Alarm Pattern)
            run.step("6 down;20 -;6 down;20 -")
            # Enter col1: Off -> Every Day -> Monday-Saturday (up x2), default col2 = Voice 1
            run.step("6 right;20 -;6 up;20 -;6 up;20 -")
            f2 = raw_shot(run, fdir, "02_mon_sat_voice1.png")
            # Change col1 -> Sundays/Holidays (up x1), move to col2 -> Voice 2 (up x1)
            run.step("6 up;20 -;6 right;20 -;6 up;20 -")
            f3 = raw_shot(run, fdir, "03_sun_hol_voice2.png")
            # Change col2 -> Effect (up x1)
            run.step("6 up;20 -")
            f4 = raw_shot(run, fdir, "04_sun_hol_effect.png")
            # Exit row 3 (left x2), Row 4 Snooze -> 15 minutes (right, down), Row 5 Time Signal -> On (right, up),
            # Row 6 Backlight -> Off (right, up)
            run.step("6 left;20 -;6 left;20 -;6 down;20 -;6 right;20 -;6 down;20 -;6 left;20 -")
            run.step("6 down;20 -;6 right;20 -;6 up;20 -;6 left;20 -")
            run.step("6 down;20 -;6 right;20 -;6 up;20 -;6 left;20 -")
            f5 = raw_shot(run, fdir, "05_stress_all_rows.png")
            # Press Cross -> Confirm prompt ("Are these settings OK?" + Yes/No)
            run.step("6 cross;90 -")
            f6 = raw_shot(run, fdir, "06_confirm_prompt.png")
            covered = match_lines_to_ids(run.lines_seen, rows, values, context_ids=clock_ids) if is_en else set()
        finally:
            run.close()
    make_sheet([f1, f2, f3, f4, f5, f6], sdir / "sheet.png", cols=2, div=1)
    make_sheet([f2, f3, f4], sdir / "sheet_alarm_crop.png", cols=1, crop=ALARM_CROP, zoom=2)
    write_cover_log(cover_dir, "clock_settings", covered, rows)


def scene_block_disc(iso, out_dir, cover_dir, rows, values, is_en):
    sdir = out_dir / "block_disc"
    fdir = sdir / "frames"
    fdir.mkdir(parents=True, exist_ok=True)
    covered = set()
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        run1 = TourRun(iso, tmp / "help", gates=True)
        try:
            run1.step("@boot;6 down;40 -;6 circle;120 -;6 circle;150 -")
            f_title = raw_shot(run1, fdir, "01_block_title.png")
            run1.step("6 left;60 -;6 circle;150 -")
            f_help1 = raw_shot(run1, fdir, "02_block_help1.png")
            run1.step("6 circle;150 -")
            f_help2 = raw_shot(run1, fdir, "03_block_help2.png")
            if is_en:
                covered |= match_lines_to_ids(run1.lines_seen, rows, values)
        finally:
            run1.close()
        run2 = TourRun(iso, tmp / "save", gates=True)
        try:
            run2.step("@boot;6 down;40 -;6 circle;120 -;6 circle;150 -;6 right;60 -;6 circle;150 -")
            f_save = raw_shot(run2, fdir, "04_block_save.png")
            run2.step("6 circle;500 -")
            f_new_save = raw_shot(run2, fdir, "05_block_new_save.png")
            if is_en:
                covered |= match_lines_to_ids(run2.lines_seen, rows, values)
        finally:
            run2.close()
    make_sheet([f_title, f_save, f_new_save], sdir / "sheet.png", cols=3, div=1, rotate=90)
    make_sheet([f_help1], sdir / "sheet_help1.png", cols=1, zoom=2, rotate=90)
    make_sheet([f_help2], sdir / "sheet_help2.png", cols=1, zoom=2, rotate=90)
    write_cover_log(cover_dir, "block_disc", covered, rows)


def scene_addon_clock_title_help(iso, out_dir, cover_dir, rows, values, is_en):
    sdir = out_dir / "addon_clock_title_help"
    fdir = sdir / "frames"
    fdir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        ms = copy_addon_memstick(Path(td) / "ms")
        run = TourRun(iso, Path(td) / "run", memstick=ms)
        try:
            run.step("@boot;6 circle;240 -")
            f1 = raw_shot(run, fdir, "01_vine_title.png")
            run.step("6 down;40 -;6 circle;150 -")
            f2 = raw_shot(run, fdir, "02_vine_help.png")
            covered = match_lines_to_ids(run.lines_seen, rows, values, context_ids={"elf_12a0e8"}) if is_en else set()
        finally:
            run.close()
    make_sheet([f1, f2], sdir / "sheet.png", cols=2, div=1)
    # Two separate zoomed crops combined vertically via sheet.py
    c1 = fdir / "crop_title.png"
    c2 = fdir / "crop_help.png"
    make_sheet([f1], c1, cols=1, crop=VINE_TITLE_CROP, zoom=3)
    make_sheet([f2], c2, cols=1, crop=VINE_HELP_CROP, zoom=2)
    make_sheet([c1, c2], sdir / "sheet_crop.png", cols=1, div=1)
    write_cover_log(cover_dir, "addon_clock_title_help", covered, rows)


def scene_addon_clock_vinette(iso, out_dir, cover_dir, rows, values, is_en):
    sdir = out_dir / "addon_clock_vinette"
    fdir = sdir / "frames"
    fdir.mkdir(parents=True, exist_ok=True)
    vinette_ids = {f"utf16_{i:03d}" for i in range(82, 135)} | {"utf16_017", "elf_12a844", "elf_12a480"}
    with tempfile.TemporaryDirectory() as td:
        ms = copy_addon_memstick(Path(td) / "ms")
        run = TourRun(iso, Path(td) / "run", memstick=ms)
        try:
            run.step("@boot;6 circle;240 -;6 circle;240 -")
            f1 = raw_shot(run, fdir, "01_clock_tab.png")
            run.step("6 rtrigger;120 -")
            f2 = raw_shot(run, fdir, "02_vinette_auto.png")
            # Circle -> open "Details" (Data List) view, then Cross to return to Vinette Settings
            run.step("6 circle;120 -")
            f3 = raw_shot(run, fdir, "03_vinette_details.png")
            run.step("6 cross;90 -")
            # Switch Mode (row 1, below Room) from Auto Select -> Custom to enable Event, Main Outfit, Second Outfit
            run.step("6 down;20 -;6 right;20 -;6 up;20 -;6 left;20 -")
            f4 = raw_shot(run, fdir, "04_vinette_custom.png")
            # Cross -> confirm prompt (cursor defaults to No) -> Left (Yes) -> Circle -> live 3D Vinette Clock
            run.step("6 cross;90 -")
            f5 = raw_shot(run, fdir, "05_confirm.png")
            run.step("6 left;30 -;6 circle;400 -")
            f6 = raw_shot(run, fdir, "06_live_clock.png")
            # R trigger -> Full-screen clock
            run.step("6 rtrigger;120 -")
            f7 = raw_shot(run, fdir, "07_fullscreen_clock.png")
            covered = match_lines_to_ids(run.lines_seen, rows, values, context_ids=vinette_ids) if is_en else set()
        finally:
            run.close()
    make_sheet([f1, f2, f3, f4, f5, f6, f7], sdir / "sheet.png", cols=2, div=1)
    write_cover_log(cover_dir, "addon_clock_vinette", covered, rows)


def scene_addon_block_chars(iso, out_dir, cover_dir, rows, values, is_en):
    sdir = out_dir / "addon_block_chars"
    fdir = sdir / "frames"
    fdir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        ms = copy_addon_memstick(Path(td) / "ms")
        run = TourRun(iso, Path(td) / "run", memstick=ms)
        try:
            run.step("@boot;6 down;40 -;6 circle;150 -;6 circle;180 -;6 circle;180 -")
            chars = [raw_shot(run, fdir, "01_char_0.png")]
            for i in range(1, 7):
                run.step("6 down;50 -")
                chars.append(raw_shot(run, fdir, f"01_char_{i}.png"))
            # Open Stage Select + Live Gameplay on Reinforce (or cycle back to Nanoha)
            run.step("6 circle;150 -")
            f_stage = raw_shot(run, fdir, "02_stage_select.png")
            run.step("6 circle;240 -")
            f_play = raw_shot(run, fdir, "03_gameplay.png")
            run.step("6 start;90 -")
            f_pause = raw_shot(run, fdir, "04_pause.png")
            covered = match_lines_to_ids(run.lines_seen, rows, values) if is_en else set()
        finally:
            run.close()
    make_sheet(chars, sdir / "sheet.png", cols=4, div=1, rotate=90)
    make_sheet([f_stage, f_play, f_pause], sdir / "sheet_play.png", cols=3, div=1, rotate=90)
    write_cover_log(cover_dir, "addon_block_chars", covered, rows)


def scene_addon_movies(iso, out_dir, cover_dir, rows, values, is_en):
    sdir = out_dir / "addon_movies"
    fdir = sdir / "frames"
    fdir.mkdir(parents=True, exist_ok=True)
    movie_ids = {f"utf16_{i:03d}" for i in range(55, 60)}
    with tempfile.TemporaryDirectory() as td:
        ms = copy_addon_memstick(Path(td) / "ms")
        run = TourRun(iso, Path(td) / "run", memstick=ms)
        try:
            run.step("@boot;6 down;40 -;6 down;40 -;6 circle;240 -")
            f1 = raw_shot(run, fdir, "01_movie_1.png")
            run.step("6 down;60 -")
            f2 = raw_shot(run, fdir, "02_movie_2.png")
            covered = match_lines_to_ids(run.lines_seen, rows, values, context_ids=movie_ids) if is_en else set()
        finally:
            run.close()
    make_sheet([f1, f2], sdir / "sheet.png", cols=2, div=1)
    write_cover_log(cover_dir, "addon_movies", covered, rows)


def scene_addon_themes(iso, out_dir, cover_dir, rows, values, is_en):
    sdir = out_dir / "addon_themes"
    fdir = sdir / "frames"
    fdir.mkdir(parents=True, exist_ok=True)
    theme_ids = {f"utf16_{i:03d}" for i in range(41, 55)} | {"utf16_016", "utf16_017"}
    with tempfile.TemporaryDirectory() as td:
        ms = copy_addon_memstick(Path(td) / "ms")
        run = TourRun(iso, Path(td) / "run", memstick=ms)
        try:
            run.step("@boot;6 down;40 -;6 down;40 -;6 down;40 -;6 circle;240 -")
            f1 = raw_shot(run, fdir, "01_theme_list.png")
            run.step("6 circle;120 -")
            f2 = raw_shot(run, fdir, "02_theme_install_prompt.png")
            run.step("6 circle;300 -")
            f3 = raw_shot(run, fdir, "03_theme_installed.png")
            # Dismiss complete -> select same theme -> confirm Install -> Overwrite prompt!
            run.step("6 circle;120 -;6 circle;120 -;6 circle;120 -")
            f4 = raw_shot(run, fdir, "04_theme_overwrite_prompt.png")
            covered = match_lines_to_ids(run.lines_seen, rows, values, context_ids=theme_ids) if is_en else set()
        finally:
            run.close()
    make_sheet([f1, f2, f3, f4], sdir / "sheet.png", cols=2, div=1)
    make_sheet([f2, f3, f4], sdir / "sheet_crop.png", cols=1, crop=DIALOG_CROP, zoom=2)
    write_cover_log(cover_dir, "addon_themes", covered, rows)


def scene_staff_roll(iso, out_dir, cover_dir, rows, values, is_en):
    sdir = out_dir / "staff_roll"
    fdir = sdir / "frames"
    fdir.mkdir(parents=True, exist_ok=True)
    # 19 cards from staff.CARDS (exclude "cast" which overlaps cards 2 & 3)
    card_nums = [str(i) for i in range(1, 20)]
    mids = [(c, (staff.CARDS[c][0] + staff.CARDS[c][1]) // 2) for c in card_nums]
    frames = []
    with tempfile.TemporaryDirectory() as td:
        run = TourRun(iso, Path(td) / "run", gates=False, trace_text=False)
        try:
            run.deadline = time.monotonic() + 480
            run.step("@boot;6 down;40 -;6 down;40 -;6 down;40 -;6 down;40 -;6 circle;120 -")
            # Find the exact frame where state 38d28:21 started (normally 2400)
            start_f = next((f for f, a, s in reversed(run.changes) if a == 0x38D28 and s == 0x21), 2400)
            for idx, (c, pmf_f) in enumerate(mids, 1):
                target = start_f + round(pmf_f * 60 / 29.97)
                if target > run.cur:
                    run.step(f"{target - run.cur} -")
                frames.append(raw_shot(run, fdir, f"card_{idx:02d}.png"))
        finally:
            run.close()
    make_sheet(frames[:10], sdir / "sheet_1.png", cols=2, div=1)
    make_sheet(frames[10:], sdir / "sheet_2.png", cols=2, div=1)
    write_cover_log(cover_dir, "staff_roll", set(), rows)


def scene_xmb_graphics(iso, out_dir, cover_dir, rows, values, is_en):
    sdir = out_dir / "xmb_graphics"
    fdir = sdir / "frames"
    fdir.mkdir(parents=True, exist_ok=True)
    # Decode ICON0, PIC0, PIC1 directly from the ISO being toured (composite PIC0 alpha over dark slate for legibility)
    out_files = []
    for name, path in gfx.PNGS.items():
        im = Image.open(io.BytesIO(disc.read(path, iso))).convert("RGBA")
        bg = Image.new("RGBA", im.size, (45, 45, 70, 255))
        bg.alpha_composite(im)
        p = fdir / f"{name}.png"
        bg.convert("RGB").save(p)
        out_files.append(p)
    make_sheet(out_files, sdir / "sheet.png", cols=1, zoom=2)
    write_cover_log(cover_dir, "xmb_graphics", set(), rows)


def scene_viewer_dialogs(iso, out_dir, cover_dir, rows, values, is_en):
    """Render every remaining utf16 string and every EBOOT Shift-JIS slot (read from live RAM!) in the game's box."""
    sdir = out_dir / "viewer_dialogs"
    fdir = sdir / "frames"
    fdir.mkdir(parents=True, exist_ok=True)
    by_id = {r["id"]: r for r in rows}
    covered = set()

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        # First cold-boot to block_title on THIS iso so the state always matches iso!
        state_path = tmp / "block_title.ppst"
        boot_run = TourRun(iso, tmp / "boot_state", gates=True, trace_text=False)
        try:
            boot_run.step("@boot;6 down;40 -;6 circle;120 -;6 circle;150 -")
            boot_run.ws.call("cpu.breakpoint.remove", address=warp.SET_STATE)
            boot_run.save_state(str(state_path))
        finally:
            boot_run.close()

        # Now run the viewer on that fresh state with 0x281F0 text trace enabled!
        lines = warp.text_lines(iso)
        slot = warp.BOXES["dialog"][1]      # line 78 (1-based)
        redraw = warp.BOXES["dialog"][2]    # "6 right;60 -;6 circle;90 -"
        run = TourRun(iso, tmp / "viewer", gates=False, state=state_path, trace_text=True)
        try:
            table = warp.Table(run, lines)
            # Find a zero-filled scratch page in RAM (same method as boxprobe.py)
            ram = run.ws.mem(0x09E00000, 0x100000)
            off = ram.find(bytes(8192))
            if off < 0:
                raise RuntimeError("No free scratch page in RAM")
            page = 0x09E00000 + ((off + 4095) & ~4095)

            def show_custom(fname, body_text, choice_text=None):
                run.load_reset(state_path)
                at = page
                writes = [(slot, body_text)]
                if choice_text is not None:
                    writes.append((18, choice_text))  # 1-based line 18 = utf16_017 Yes/No
                for line1, text in writes:
                    data = (text + "\0").encode("utf-16-le")
                    run.write(at, data)
                    table.set(line1, struct.pack("<II", len(text), at))
                    at += (len(data) + 15) & ~15
                run.step(redraw)
                return raw_shot(run, fdir, fname)

            def iso_line(idx0):
                return lines[idx0]

            # --- Part 1 & 2: utf16 strings not already prominently featured (plus choice & split combos) ---
            # Pair 1: numeric symbols & title cache + choices
            p1_cases = [
                ("u01_numeric_symbols.png",
                 " ".join(iso_line(i) for i in range(0, 15)) + "_" + " ".join(iso_line(i) for i in range(91, 101)),
                 None,
                 [f"utf16_{i:03d}" for i in list(range(0, 15)) + list(range(91, 101))]),
                ("u02_sleep_cancel.png", iso_line(15), None, ["utf16_015"]),
                ("u03_choices_3way.png", iso_line(77), iso_line(18), ["utf16_018", "utf16_077"]),
                ("u04_title_cache.png", iso_line(19) + "_" + iso_line(20), None, ["utf16_019", "utf16_020"]),
                ("u05_theme_install.png", "Theme Name" + iso_line(41) + "99999" + iso_line(42), iso_line(43),
                 ["utf16_041", "utf16_042", "utf16_043"]),
                ("u06_no_ms_theme.png", iso_line(44), None, ["utf16_044"]),
                ("u07_theme_installing.png", iso_line(45), None, ["utf16_045"]),
                ("u08_theme_overwrite.png", "Theme Name" + iso_line(46), None, ["utf16_046"]),
                ("u09_theme_no_space.png", iso_line(47) + "99999" + iso_line(48), None, ["utf16_047", "utf16_048"]),
                ("u10_theme_done.png", iso_line(49), None, ["utf16_049"]),
            ]
            p2_cases = [
                ("u11_checking_media.png", iso_line(60), None, ["utf16_060"]),
                ("u12_no_ms_start.png", iso_line(61) + "99999" + iso_line(62), None, ["utf16_061", "utf16_062"]),
                ("u13_save_no_space.png", iso_line(65) + "99999" + iso_line(66), None, ["utf16_065", "utf16_066"]),
                ("u14_creating_save.png", iso_line(67), None, ["utf16_067"]),
                ("u15_ms_removed.png", iso_line(68), None, ["utf16_068"]),
                ("u16_media_locked.png", iso_line(69), None, ["utf16_069"]),
                ("u17_sleep_retry.png", iso_line(70), None, ["utf16_070"]),
                ("u18_corrupted_del.png", iso_line(72), None, ["utf16_072"]),
                ("u19_deleting_deleted.png", iso_line(73) + "＿" + iso_line(74), None, ["utf16_073", "utf16_074"]),
                ("u20_load_complete.png", iso_line(75) + "＿" + iso_line(76), None, ["utf16_075", "utf16_076"]),
                ("u21_saving_saved.png", iso_line(78) + "＿" + iso_line(79), None, ["utf16_078", "utf16_079"]),
                ("u22_access_noms.png", iso_line(80) + "＿" + iso_line(81), None, ["utf16_080", "utf16_081"]),
                ("u23_vol_corrupt_lic.png",
                 iso_line(135).replace("%d", "6") + "＿" + iso_line(136).replace("%d", "6"),
                 None, ["utf16_135", "utf16_136"]),
            ]

            p1_frames, p2_frames = [], []
            for fname, text, ch, ids in p1_cases:
                p1_frames.append(show_custom(fname, text, ch))
                if is_en:
                    covered.update(ids)
            for fname, text, ch, ids in p2_cases:
                p2_frames.append(show_custom(fname, text, ch))
                if is_en:
                    covered.update(ids)

            # --- Part 3: EVERY program Shift-JIS slot read directly from live PPSSPP RAM! ---
            def read_elf_str(row):
                addr = string_addr(row)
                raw = run.ws.mem(addr, row["max"] + 1).split(b"\0", 1)[0]
                return raw.decode("shift_jis")

            elf_rows = [r for r in rows if r["id"].startswith("elf_")]
            elf_live = {r["id"]: read_elf_str(r) for r in elf_rows}
            # Group the 5 issue-name pools (7 names each) + every distinct message slot
            pools = [
                ("e01_issues_pool1.png", ["elf_129348", "elf_129364", "elf_129380", "elf_12939c", "elf_1293b8", "elf_1293d4", "elf_1293f0"]),
                ("e02_issues_pool2.png", ["elf_129574", "elf_129590", "elf_1295ac", "elf_1295c8", "elf_1295e4", "elf_129600", "elf_12961c"]),
                ("e03_issues_pool3.png", ["elf_1297c8", "elf_1297e4", "elf_129800", "elf_12981c", "elf_129838", "elf_129854", "elf_129870"]),
                ("e04_issues_pool4.png", ["elf_129b9c", "elf_129bb8", "elf_129bd4", "elf_129bf0", "elf_129c0c", "elf_129c28", "elf_129c44"]),
                ("e05_issues_pool5.png", ["elf_129e30", "elf_129e4c", "elf_129e68", "elf_129e84", "elf_129ea0", "elf_129ebc", "elf_129ed8"]),
            ]
            prog_frames = []
            for fname, ids in pools:
                prog_frames.append(show_custom(fname, "_".join(elf_live[i] for i in ids)))
                if is_en:
                    covered.update(ids)

            prog_msgs = [
                ("e06_char_missing.png", elf_live["elf_128b44"], ["elf_128b44"]),
                ("e07_load_fail_all.png",
                 "＿".join(elf_live[i].replace("%s", elf_live["elf_129348"])
                           for i in ("elf_129428", "elf_129654", "elf_1298a8", "elf_129c7c")),
                 ["elf_129428", "elf_129654", "elf_1298a8", "elf_129c7c"]),
                ("e08_need_data_all.png",
                 "＿".join(elf_live[i] for i in ("elf_129674", "elf_1298c8", "elf_129c9c", "elf_129f74")),
                 ["elf_129674", "elf_1298c8", "elf_129c9c", "elf_129f74"]),
                ("e09_missing_file.png",
                 elf_live["elf_129d74"].replace("%s", elf_live["elf_129348"], 1).replace("%s", "DLRESOURCE.edat"),
                 ["elf_129d74"]),
                ("e10_vinette_errs.png",
                 elf_live["elf_129f30"] + "＿" + elf_live["elf_129fb4"],
                 ["elf_129f30", "elf_129fb4"]),
                ("e11_snooze_restore.png",
                 elf_live["elf_12a114"] + "＿" + elf_live["elf_12a154"].replace("%s", elf_live["elf_129e30"]),
                 ["elf_12a114", "elf_12a154"]),
                ("e12_back_dot_ok.png",
                 elf_live["elf_12a0e8"] + " / " + elf_live["elf_12a480"] + "＿" + elf_live["elf_12a844"]
                 + "＿" + elf_live["elf_1294b8"],
                 ["elf_12a0e8", "elf_12a480", "elf_12a844", "elf_1294b8"]),
            ]
            for fname, text, ids in prog_msgs:
                prog_frames.append(show_custom(fname, text))
                if is_en:
                    covered.update(ids)
        finally:
            run.close()

    make_sheet(p1_frames, sdir / "sheet_1.png", cols=2, crop=DIALOG_CROP, zoom=2)
    make_sheet(p2_frames, sdir / "sheet_2.png", cols=2, crop=DIALOG_CROP, zoom=2)
    make_sheet(prog_frames, sdir / "sheet_program.png", cols=2, crop=DIALOG_CROP, zoom=2)
    write_cover_log(cover_dir, "viewer_dialogs", covered, rows)


SCENES = {
    "boot_save_flow": (scene_boot_save_flow, 60),
    "title": (scene_title, 20),
    "main_menu": (scene_main_menu, 30),
    "no_data_dialogs": (scene_no_data_dialogs, 80),
    "clock_settings": (scene_clock_settings, 40),
    "block_disc": (scene_block_disc, 50),
    "addon_clock_title_help": (scene_addon_clock_title_help, 40),
    "addon_clock_vinette": (scene_addon_clock_vinette, 60),
    "addon_block_chars": (scene_addon_block_chars, 60),
    "addon_movies": (scene_addon_movies, 30),
    "addon_themes": (scene_addon_themes, 50),
    "staff_roll": (scene_staff_roll, 120),
    "xmb_graphics": (scene_xmb_graphics, 5),
    "viewer_dialogs": (scene_viewer_dialogs, 150),
}


def iso_key(iso):
    st = iso.stat()
    return f"{iso.name}:{st.st_size}:{int(st.st_mtime)}"


def cmd_run(args):
    iso = Path(args.rom).resolve()
    out_dir = Path(args.out).resolve()
    cover_dir = None if args.no_cover or not args.cover else Path(args.cover).resolve()
    is_en = iso == disc.BUILD.resolve()
    rows, values = export_build_tables()
    if cover_dir:
        cover_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(BUILD_STRINGS, cover_dir / "strings.tsv")

    names = list(SCENES)
    if args.only:
        names = [x.strip() for x in args.only.split(",") if x.strip()]
        bad = [n for n in names if n not in SCENES]
        if bad:
            sys.exit(f"Unknown scene(s): {', '.join(bad)}")
    if not ADDON_MS.is_dir():
        names = [n for n in names if not n.startswith("addon_")]

    tag = iso_key(iso)

    def run_one(name):
        t0 = time.time()
        fn, _ = SCENES[name]
        try:
            fn(iso, out_dir, cover_dir, rows, values, is_en)
            print(f"ok   {name} ({time.time() - t0:.1f}s)", flush=True)
            return 0
        except Exception as e:
            print(f"FAIL {name} ({time.time() - t0:.1f}s): {e}", flush=True)
            return 1

    res = pool.run_pool(
        names,
        run_one,
        workers=args.jobs,
        key=None if args.force else (lambda n: f"{tag}:{n}"),
        marker=None if args.force else (lambda n: out_dir / n / ".done"),
        retries=1,
        cost=lambda n: SCENES[n][1],
    )
    bad = [f"{k}: {v}" for k, v in res.items() if v not in ("ok", "skipped")]
    print(f"Tour finished: {len(names) - len(bad)}/{len(names)} ok -> {out_dir}")
    if bad:
        print("FAILED:\n  " + "\n  ".join(bad))
        return 1
    return 0


def cmd_inkbox(args):
    """Run inkbox.py centering checks on toured choice boxes and centred headings."""
    tdir = Path(args.dir)
    # (label, image path, rects, extra inkbox args)
    # Coordinates verified against original Japanese 480x272 screenshots (white libfont ink):
    # - Save/confirm choice row ("Yes / No") centers the "/" separator at x=240 (JP "はい / いいえ" is 5px asymmetric;
    #   EN "Yes / No" is 4px asymmetric because Yes is wider than No).
    # - Theme Install/Cancel choice row centered at x=240.
    # - Main menu heading ("Menu Select") centered at x=115; subtitle and title centered at x=370.
    # - Clock Settings tab heading centered at x=120.
    checks = [
        ("save_prompt_yes_no", tdir / "boot_save_flow/frames/01_save_prompt.png",
         ["160,232,160,14"], ["--tol", "4", "--ink", "255,255,255", "--diff", "60"]),
        ("clock_confirm_yes_no", tdir / "clock_settings/frames/06_confirm_prompt.png",
         ["160,142,160,14"], ["--tol", "4", "--ink", "255,255,255", "--diff", "60"]),
        ("clock_confirm_text", tdir / "clock_settings/frames/06_confirm_prompt.png",
         ["80,115,320,16"], ["--tol", "3", "--ink", "255,255,255", "--diff", "60"]),
        ("theme_install_choices", tdir / "addon_themes/frames/02_theme_install_prompt.png",
         ["140,192,200,12"], ["--tol", "3", "--ink", "255,255,255", "--diff", "60"]),
        ("menu_clock_heading", tdir / "main_menu/frames/01_menu_clock.png",
         ["40,10,150,16"], ["--tol", "2", "--ink", "255,255,255", "--diff", "60"]),
        ("menu_clock_title_sub", tdir / "main_menu/frames/01_menu_clock.png",
         ["270,54,200,18", "270,73,200,22"], ["--tol", "2", "--ink", "255,255,255", "--diff", "60"]),
        ("menu_block_title_sub", tdir / "main_menu/frames/02_menu_block.png",
         ["270,54,200,18", "270,73,200,22"], ["--tol", "2", "--ink", "255,255,255", "--diff", "60"]),
        ("menu_movie_title_sub", tdir / "main_menu/frames/03_menu_movie.png",
         ["270,54,200,18", "270,73,200,22"], ["--tol", "2", "--ink", "255,255,255", "--diff", "60"]),
        ("menu_theme_title_sub", tdir / "main_menu/frames/04_menu_theme.png",
         ["270,54,200,18", "270,73,200,22"], ["--tol", "2", "--ink", "255,255,255", "--diff", "60"]),
        ("menu_staff_title", tdir / "main_menu/frames/05_menu_staff.png",
         ["270,73,200,22"], ["--tol", "2", "--ink", "255,255,255", "--diff", "60"]),
        ("clock_tab_heading", tdir / "clock_settings/frames/01_default.png",
         ["10,8,220,18"], ["--tol", "2", "--ink", "255,255,255", "--diff", "60"]),
    ]
    failed = 0
    for label, img, rects, extra in checks:
        if not img.is_file():
            print(f"MISSING {label}: {img}")
            failed += 1
            continue
        r = subprocess.run([sys.executable, "-X", "utf8", str(INKBOX_PY), str(img), *rects, *extra],
                           capture_output=True, text=True)
        status = "ok  " if r.returncode == 0 else "FAIL"
        print(f"{status} {label}: {r.stdout.strip().replace(chr(10), ' | ')}")
        if r.returncode != 0:
            if r.stderr.strip():
                print("  ", r.stderr.strip())
            failed += 1
    return 1 if failed else 0


def cmd_freeze(args):
    """Test responsiveness / no-freeze on key states by navigating menus and verifying non-blank frames."""
    iso = Path(args.rom).resolve()
    cases = [
        ("save_skip_to_menu", False, "300 -;6 cross;1300 -;6 start;500 -;6 down;30 -;6 up;30 -"),
        ("menu_all_down_up", False, "@boot;6 down;30 -;6 down;30 -;6 down;30 -;6 down;30 -;6 up;30 -;6 up;30 -;6 up;30 -;6 up;30 -"),
        ("clock_opt_cancel_reopen", "options", "@boot;6 circle;240 -;6 down;30 -;6 cross;90 -;6 right;30 -;6 circle;90 -"),
        ("block_help_roundtrip", True, "@boot;6 down;40 -;6 circle;120 -;6 circle;150 -;6 left;40 -;6 circle;120 -;6 circle;120 -;6 cross;120 -"),
    ]

    def run_case(item):
        name, gates, rstr = item
        with tempfile.TemporaryDirectory() as td:
            run = TourRun(iso, Path(td) / name, gates=gates, trace_text=False)
            try:
                run.step(rstr)
                p = run.shot("final.png")
                if psp.blank(p):
                    print(f"FAIL {name}: blank final frame", flush=True)
                    return 1
                print(f"ok   {name}", flush=True)
                return 0
            except Exception as e:
                print(f"FAIL {name}: {e}", flush=True)
                return 1
            finally:
                run.close()

    res = pool.run_pool(cases, run_case, workers=args.jobs, retries=1)
    bad = [k[0] for k, v in res.items() if v != "ok"]
    print(f"Freeze check: {len(cases) - len(bad)}/{len(cases)} ok")
    return 1 if bad else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("export")
    p = sub.add_parser("run")
    p.add_argument("--rom", default=str(disc.BUILD))
    p.add_argument("--out", default=str(ROOT / "work/qa/tour"))
    p.add_argument("--cover", default=str(ROOT / "work/qa/cover"))
    p.add_argument("--no-cover", action="store_true")
    p.add_argument("--jobs", type=int, default=3)
    p.add_argument("--only")
    p.add_argument("--force", action="store_true")
    p = sub.add_parser("inkbox")
    p.add_argument("--dir", default=str(ROOT / "work/qa/tour"))
    p = sub.add_parser("freeze")
    p.add_argument("--rom", default=str(disc.BUILD))
    p.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args(argv)
    if a.cmd == "export":
        rows, _ = export_build_tables()
        print(f"Exported {len(rows)} strings -> {BUILD_STRINGS}, {BUILD_TEXT}")
        return 0
    if a.cmd == "run":
        return cmd_run(a)
    if a.cmd == "inkbox":
        return cmd_inkbox(a)
    return cmd_freeze(a)


if __name__ == "__main__":
    sys.exit(main())
