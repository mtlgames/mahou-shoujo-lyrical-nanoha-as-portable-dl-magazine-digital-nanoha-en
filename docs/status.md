# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translation, graphics and review next. Phases 0 through 5 passed on 2026-12-29.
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
    `python -X utf8 tools/marker.py check` passed for 197 records, 21 groups and 19 scenes. PPSSPP only.
- **Next (phase 6):** prepare translation and graphics batches, update the glossary and run independent reviews
  with codex. Read `docs/decisions.md`. Use `tools/layout.py` for grouping and pixel limits and `tools/insert.py`
  for encoded slots and printf checks. Preserve `status: data`. The five issue-name tables each have seven entries.
  Use the original art for the survey in `docs/re/graphics.md`, including the staff movie.
- **Later:**
  - Phase 7/8: a changed EBOOT moves the code addresses in `warp.py` (`GATES`, `SET_STATE`) and `scenes.tsv` only if
    code is added or removed; in-place string edits don't.
- **Not reachable without downloaded magazine data:** the running clock, Bind Breaker stages and `char_name` art,
  movie and theme lists. Check strings in the viewer and art by texture. The disc-only debug route opens the
  Clock Settings page. Firmware UI and the sister game's append data remain outside this tour.
- **Open bugs:** none in the build.
- **Not checked:** keyboard input in the PPSSPP window (`tools/ppsspp/`), because the run is unattended. Whether the
  voice clips play with text on screen.
- **Waiting on the user:** (not blocking) do you have the downloaded magazine data (準備号 to 第六号)? Without it the
  screens above stay closed; work carries on without it.
