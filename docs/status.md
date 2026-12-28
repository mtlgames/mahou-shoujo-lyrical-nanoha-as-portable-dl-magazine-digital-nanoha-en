# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build next. Phases 0 through 4 passed on 2026-12-29.
- **Done:**
  - Repo wired: check, pre-commit hook, `rom.sha1`, PPSSPP headless (qa-4) and window build (v2.0.2). Smoke route
    `tools/routes/boot.txt`: cold boot -> main menu.
  - Recon in `docs/re/`: GPDA archives, `seekmap.dat` (**the game loads `resource.dat` by it; rewrite it on every
    change**), string table and break codes, EBOOT decryption and strings, graphics survey. No earlier English patch
    found (web search).
  - Debug tool `tools/debug/warp.py`: 18 scenes from a cold boot (`scenes.tsv`), and `view` for any `text.dat` line in
    the dialog or menu-description box. `view` needs states newer than the build: run `regen` first.
  - Identity build: `python -X utf8 tests/test_identity.py` repacks all 18 ISO files and compares the full image.
    `build.archives(first_edits, resource_edits)` takes unpacked bytes by leaf path and regenerates `seekmap.dat`.
    Unchanged gzip streams keep their original encoding. The test also checks fresh compression of all 100 streams.
  - Extracted four JSON banks in `script/`. `python -X utf8 tests/test_extract.py` verifies round trips and
    range coverage for 197 text and 55 data records against the dump and the original `work/re/EBOOT.ELF`.
    See `docs/re/text.md` and `docs/re/program.md` for the formats, control codes, limits and scan results.
- **Next (phase 5):** find the long-line crash limit first (about 75 ASCII characters crashed the save prompt).
  Make the font decision, build ID markers, measure each box in game and run the skill's `boxes.py`.
  Skip `status: data` and preserve printf arguments. Current groups are provisional. Fixed-slot `max` values
  count bytes, excluding the NUL.
- **Later:**
  - Phase 7/8: a changed EBOOT moves the code addresses in `warp.py` (`GATES`, `SET_STATE`) and `scenes.tsv` only if
    code is added or removed; in-place string edits don't.
- **Not reachable without downloaded magazine data:** the clock and its settings (`text.dat` lines 83-135), Bind
  Breaker stages and `char_name` art, the movie and theme lists. Their strings are checked with `view`, their art by
  texture.
- **Open bugs:** none in the build.
- **Not checked:** keyboard input in the PPSSPP window (`tools/ppsspp/`), because the run is unattended. Whether the
  voice clips play with text on screen.
- **Waiting on the user:** (not blocking) do you have the downloaded magazine data (準備号 to 第六号)? Without it the
  screens above stay closed; work carries on without it.
