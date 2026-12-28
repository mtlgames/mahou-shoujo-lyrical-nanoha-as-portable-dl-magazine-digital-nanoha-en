# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build is next. Setup (0), recon (1) and the debug tool (2) passed on 2026-12-29.
- **Done:**
  - Repo wired: check, pre-commit hook, `rom.sha1`, PPSSPP headless (qa-4) and window build (v2.0.2). Smoke route
    `tools/routes/boot.txt`: cold boot -> main menu.
  - Recon in `docs/re/`: GPDA archives, `seekmap.dat` (**the game loads `resource.dat` by it; rewrite it on every
    change**), string table and break codes, EBOOT decryption and strings, graphics survey. No earlier English patch
    found (web search).
  - Debug tool `tools/debug/warp.py`: 18 scenes from a cold boot (`scenes.tsv`), and `view` for any `text.dat` line in
    the dialog or menu-description box. `view` needs states newer than the build: run `regen` first.
- **Next (phase 3):** identity test (unpack and repack with no edits is byte-identical), covering `first.dat`,
  `resource.dat`, the gzip members and the ISO. `tests/test_gpda.py` already rebuilds both archives.
- **Later:**
  - Phase 3/7: `seekmap.dat` rewrite in `tools/gpda.py` with a test.
  - Phase 5: a line of about 75 ASCII characters crashes the game (`docs/re/text.md`); find the limit first.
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
