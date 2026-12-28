# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool is next. Setup (0) and recon (1) passed on 2026-12-29.
- **Done:**
  - Repo wired: check, pre-commit hook, `rom.sha1`, PPSSPP headless (qa-4) and window build (v2.0.2). Smoke route
    `tools/routes/boot.txt`: cold boot -> main menu; state there `work/states/menu.ppst` (original data).
  - Recon in `docs/re/`: GPDA archives, `seekmap.dat` (**the game loads `resource.dat` by it; rewrite it on every
    change**), string table and break codes, EBOOT decryption and strings, graphics survey. No earlier English patch
    found (web search).
- **Next (phase 2):**
  - Scene list for `tools/debug/scenes.tsv`. Without magazine data these open from the main menu: each item's
    description, the missing-data dialog, the system-data save prompt, the Bind Breaker vertical-hold dialog, title and
    help pages. From the menu: `6 circle` picks an item, `6 down` moves. Movies, custom theme and staff items not tried.
  - Screens behind downloaded magazine data (Vinette Clock, Bind Breaker stages) need a way in, or are checked in the
    string viewer and by texture only. The loader at `0x50e80` probably reads that data from the memstick (`program.md`).
- **Later:**
  - Phase 3/7: `seekmap.dat` rewrite in `tools/gpda.py` with a test.
  - Phase 5: a line of about 75 ASCII characters crashes the game (`docs/re/text.md`); find the limit first.
- **Open bugs:** none in the build.
- **Not checked:** keyboard input in the PPSSPP window (`tools/ppsspp/`), because the run is unattended. Whether the
  voice clips play with text on screen.
- **Waiting on the user:** (not blocking) do you have the downloaded magazine data (準備号 to 第六号)? Without it the
  clock and the Bind Breaker game cannot be opened; work carries on without it.
