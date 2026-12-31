"""addons_qa.py: emulator QA tour of the 7 patched magazine issues in PPSSPP (1 emulator at a time).

    python -X utf8 tools/addons_qa.py [--out work/qa/addons]

Builds patched DLRESOURCE.edat, MAP.edat, PARAM.pbp for all 7 issues, mounts them into a temporary memstick
(hardlinking untouched MOVIE*.edat from work/addons/memstick/PSP/GAME so zero extra disk space is used), and runs
3 sequential cold-boot PPSSPP sessions on build/digital_nanoha_en.iso:
  1. Vinette Settings across all 7 issues (room, event, main outfit, second outfit) + live 3D running clock
  2. Movies list (all 22 movie captions)
  3. Custom Themes list (all 7 themes) + Install prompt + Install complete + Overwrite prompt

Stops every emulator it starts, cleans up its temporary memstick, and writes screenshots + contact sheets to --out.
"""
import argparse
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools/debug"))
import addons  # noqa: E402
import disc  # noqa: E402
import tour  # noqa: E402


def prepare_memstick(dst_ms, orig_dir=addons.ORIG_DIR, build_dir=addons.BUILD_DIR):
    """Populate dst_ms/PSP/GAME/<id>/ with patched files + hardlinks to original MOVIE*.edat."""
    game_root = dst_ms / "PSP" / "GAME"
    for iss in addons.ISSUE_IDS:
        dst = game_root / iss
        dst.mkdir(parents=True, exist_ok=True)
        for fn in addons.MOD_FILES:
            os.link(build_dir / iss / fn, dst / fn)
        for mov in sorted((orig_dir / iss).glob("MOVIE*.edat")):
            os.link(mov, dst / mov.name)
    return dst_ms


def run_vinette_and_clock(iso, ms, out_dir):
    """Capture Vinette Settings for all 7 rooms (custom mode + 2-line with-events + outfits) and live 3D clock."""
    fdir = out_dir / "vinette"
    fdir.mkdir(parents=True, exist_ok=True)
    frames = []
    with tempfile.TemporaryDirectory() as td:
        run = tour.TourRun(iso, Path(td) / "run", memstick=ms, trace_text=False)
        try:
            # Boot -> Main Menu -> Nanoha Vinette -> Start -> R trigger (Vinette Settings) -> Circle (Details)
            run.step("@boot;6 circle;240 -;6 circle;240 -;6 rtrigger;120 -;6 circle;100 -")
            # Switch Mode (row 1) from Auto Select -> Custom so Event, Main Outfit, Second Outfit unlock!
            run.step("6 down;20 -;6 right;20 -;6 up;20 -")
            # Cursor is now on Room (row 0), showing NPJH00027 (Nanoha - Room).
            # For each of the 7 issues: switch to a 'with ...' event (row 2, press left 1-2x or right 6x) so BOTH
            # Main Outfit AND Second Outfit are populated, and also toggle Main Outfit on alternating issues so both
            # default and special outfits are verified on screen!
            for idx, iss in enumerate(addons.ISSUE_IDS):
                if idx > 0:
                    # Room row: press right to advance to next issue's room
                    run.step("6 right;35 -")
                # Move to Event row (down x2), step to a 2-line 'with ...' event (right x6), capture!
                run.step("6 down;15 -;6 down;15 -")
                for _ in range(6 + (idx % 6)):
                    run.step("6 right;15 -")
                # Move to Main Outfit (down x1) and toggle to special outfit on odd indices (plus issue 0!)
                run.step("6 down;15 -")
                if idx in (0, 1, 3, 5, 6):
                    run.step("6 right;15 -")
                # Move to Second Outfit (down x1) and toggle on even indices
                run.step("6 down;15 -")
                if idx in (0, 2, 4, 6):
                    run.step("6 right;15 -")
                frames.append(tour.raw_shot(run, fdir, f"{idx+1:02d}_{iss}_vinette.png"))
                # Return cursor to Room row (up x4)
                run.step("6 up;15 -;6 up;15 -;6 up;15 -;6 up;15 -")

            # Now confirm settings and launch the live 3D running clock!
            # Cross -> exit Details -> Cross -> "Are these settings OK?" (default No) -> Left -> Circle -> save prompt -> Cross -> live clock
            run.step("6 cross;60 -;6 cross;80 -;6 left;20 -;6 circle;120 -")
            # Dismiss "Do you want to save the system data?" with Cross, then wait for live 3D clock to render
            run.step("6 cross;420 -")
            f_clock = tour.raw_shot(run, fdir, "08_live_clock.png")
            frames.append(f_clock)
        finally:
            run.close()
    tour.make_sheet(frames, out_dir / "sheet_vinette_and_clock.png", cols=2, div=1)
    return frames


def run_movies(iso, ms, out_dir):
    """Capture all 22 movie captions in Movies mode."""
    fdir = out_dir / "movies"
    fdir.mkdir(parents=True, exist_ok=True)
    frames = []
    with tempfile.TemporaryDirectory() as td:
        run = tour.TourRun(iso, Path(td) / "run", memstick=ms, trace_text=False)
        try:
            run.step("@boot;6 down;35 -;6 down;35 -;6 circle;240 -")
            for i in range(22):
                if i > 0:
                    run.step("6 down;30 -")
                frames.append(tour.raw_shot(run, fdir, f"movie_{i+1:02d}.png"))
        finally:
            run.close()
    tour.make_sheet(frames[:12], out_dir / "sheet_movies_1.png", cols=3, div=1)
    tour.make_sheet(frames[12:], out_dir / "sheet_movies_2.png", cols=3, div=1)
    return frames


def run_themes(iso, ms, out_dir):
    """Capture all 7 custom themes plus the install, completion, and overwrite prompts."""
    fdir = out_dir / "themes"
    fdir.mkdir(parents=True, exist_ok=True)
    frames, prompts = [], []
    with tempfile.TemporaryDirectory() as td:
        run = tour.TourRun(iso, Path(td) / "run", memstick=ms, trace_text=False)
        try:
            run.step("@boot;6 down;35 -;6 down;35 -;6 down;35 -;6 circle;240 -")
            for i in range(7):
                if i > 0:
                    run.step("6 down;35 -")
                frames.append(tour.raw_shot(run, fdir, f"theme_{i+1:02d}.png"))
            # Wrap back to theme 1/7 (down once from 7/7) and test Install + Overwrite prompts
            run.step("6 down;35 -;6 circle;100 -")
            prompts.append(tour.raw_shot(run, fdir, "prompt_01_install.png"))
            run.step("6 circle;260 -")
            prompts.append(tour.raw_shot(run, fdir, "prompt_02_complete.png"))
            run.step("6 circle;100 -;6 circle;100 -;6 circle;100 -")
            prompts.append(tour.raw_shot(run, fdir, "prompt_03_overwrite.png"))
        finally:
            run.close()
    tour.make_sheet(frames + prompts[:1], out_dir / "sheet_themes_all.png", cols=2, div=1)
    tour.make_sheet(prompts, out_dir / "sheet_theme_prompts.png", cols=1, crop=tour.DIALOG_CROP, zoom=2)
    return frames + prompts


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="work/qa/addons")
    ap.add_argument("--iso", default=str(disc.BUILD))
    a = ap.parse_args(argv)

    out_dir = ROOT / a.out
    out_dir.mkdir(parents=True, exist_ok=True)
    print("== Building all 7 patched addon issues", flush=True)
    addons.build_all()

    tmp_ms = ROOT / "work/addons/_tmp_ms"
    if tmp_ms.exists():
        shutil.rmtree(tmp_ms)
    try:
        ms = prepare_memstick(tmp_ms)
        print("== [1/3] Vinette Settings (7 issues) + Live 3D Clock", flush=True)
        run_vinette_and_clock(a.iso, ms, out_dir)
        print("== [2/3] Movies list (22 captions)", flush=True)
        run_movies(a.iso, ms, out_dir)
        print("== [3/3] Custom Themes (7 themes + install/overwrite prompts)", flush=True)
        run_themes(a.iso, ms, out_dir)
    finally:
        shutil.rmtree(tmp_ms, ignore_errors=True)
    print(f"done: sheets in {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
