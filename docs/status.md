# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check. Phases 0 through 6 passed on 2026-12-29.
- **Done:**
  - Repo wired: check, pre-commit hook, `rom.sha1`, PPSSPP headless (qa-4) and window build (v2.0.2). Smoke route
    `tools/routes/boot.txt`: cold boot -> main menu.
  - Recon in `docs/re/`: GPDA archives, `seekmap.dat` (**the game loads `resource.dat` by it; rewrite it on every
    change**), string table and break codes, EBOOT decryption and strings, graphics survey. No earlier English patch
    found (web search).
  - Debug tool `tools/debug/warp.py`: 19 scenes from a cold boot (`scenes.tsv`), including Clock Settings. For
    `view`, run `regen` on the same image first and add one to a zero-based `utf16` index.
  - Identity build: `python -X utf8 tests/test_identity.py` repacks all 18 ISO files and compares the full image.
    `build.archives(first_edits, resource_edits)` takes unpacked bytes by leaf path and regenerates `seekmap.dat`.
    Unchanged gzip streams keep their original encoding. The test also checks fresh compression of all 100 streams.
  - Extracted four JSON banks in `script/`. `python -X utf8 tests/test_extract.py` verifies round trips and
    range coverage for 197 text and 55 data records against the dump and the original `work/re/EBOOT.ELF`.
    See `docs/re/text.md` and `docs/re/program.md` for the formats, control codes, limits and scan results.
  - Diagnostic ISO at `build/marker.iso`. Keep the proportional font. See `docs/re/layout.md` for marker keys,
    the 509 px texture ceiling and the smaller per-field limits in `docs/boxes.tsv`. The title's copyright is
    in GIM 176 even after marking `utf16_020`. Added it to the graphics survey.
    `python -X utf8 tools/marker.py check` passed for 197 records, 22 groups and 19 scenes. PPSSPP only.
  - All 196 strings are in English (`・` at 0x12a480 stays, `script/keep_jp.txt`). Patched ClockOption's Alarm Pattern
    row in-place (`tools/insert.py`, `CLOCK_PATCH`: scale `0.85 -> 0.78`, voice column `x=370 -> 392`) so full weekday
    names ("Monday-Saturday", "Sundays/Holidays") fit beside "Voice 1" / "Voice 2" / "Effect" (D14, D15), verified in
    PPSSPP across all options and selection states. Story pass (`docs/synopsis.md`) and fixes re-reviewed by
    `claude:claude-sonnet-5-6`: no Critical or Important left. Verdicts in `work/qa/story/`. `tests/test_layout.py`
    checks chapter exports against `work/qa/story/manifest.tsv`.
  - Nine images redrawn (`tools/gfx.py` -> `gfx/`) and the staff movie (`script/credits.tsv`, `tools/staff.py`, Card 13
    updated to `KOBI Co., Ltd.` per `https://www.kobi.co.jp/about.html` and re-reviewed by `claude:claude-sonnet-5-6`).
    Method: `docs/re/graphics.md`. Name readings: `docs/credits.md`.
  - `build.py` already inserts text, images and movie. All 19 scenes were toured on an English build: no overflow, and
    the blank date and time units and "Previous" fit. That was the agent's own look, not the phase 8 gate. That build
    had the original staff movie. The full build passed smoke, and `staff_roll` plays the English movie on it.
- **Next (phase 7):** set the phase's `check`. Tick the notes in `docs/polish.md`: apply fixes with `batches.py fix`,
  then run `chapters`, `qa_gate.py init` and a new story pass for any changed chapter. Add a `romdiff.py` check that
  only the intended files change on the disc.
- **Memory:** other jobs share this machine. `tools/staff.py build` failed twice when memory ran out. Run it alone.
  It takes about 3 minutes and only runs when the credits or its code change.
- **Later:**
  - Phase 7/8: a changed EBOOT moves the code addresses in `warp.py` (`GATES`, `SET_STATE`) and `scenes.tsv` only if
    code is added or removed; in-place string edits don't.
- **Not reachable without downloaded magazine data:** the running clock, Bind Breaker stages and `char_name` art,
  movie and theme lists. Check strings in the viewer and art by texture. The disc-only debug route opens the
  Clock Settings page. Firmware UI and the sister game's append data remain outside this tour.
- **Open bugs:** none in the build.
- **Not checked:** keyboard input in the PPSSPP window (`tools/ppsspp/`), because the run is unattended. Whether the
  voice clips play with text on screen.
- **Waiting on the user:** (none of these stops the work)
  - Do you have the downloaded magazine data (準備号 to 第六号)? Without it the screens above stay closed.
  - Some staff names are likely readings, not known ones (`docs/credits.md`). Do you know any of them?
