# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release complete. Phases 0 through 9 passed on 2026-12-31.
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
    PPSSPP across all options and selection states.
  - Nine images redrawn (`tools/gfx.py` -> `gfx/`) and the staff movie (`script/credits.tsv`, `tools/staff.py`, Card 13
    updated to `KOBI Co., Ltd.` per `https://www.kobi.co.jp/about.html` and re-reviewed by `claude:claude-sonnet-5-6`).
    Method: `docs/re/graphics.md`. Name readings: `docs/credits.md`.
  - Phase 7 complete: applied all polish fixes (`utf16_135`, `utf16_136`, `utf16_037`, `utf16_062`, `elf_1294b8`,
    `elf_129d74`, `elf_128b44`), verified `utf16_016` has a Circle icon drawn beside it (`need_data_movie.png`) and
    confirmed by EBOOT disassembly (`0x37e90` callers) that `utf16_135`/`utf16_136` are never loaded at runtime, ticked
    all items in `docs/polish.md`, re-exported chapters and ran fresh read-only story reviews on both chapters with
    `claude:claude-sonnet-5-6` (`ok`, 0 Critical/Important, `qa_gate.py check work/qa/story/manifest.tsv
    work/qa/story/verdicts --polish docs/polish.md` passed). Added `insert.patch_elf` write logging and
    `tests/test_build.py`: builds a fresh ISO into a temp dir and verifies `romdiff.py` on the disc (only the 8 intended
    files, their directory records and PVD volume size change) and on the decrypted `EBOOT.ELF` via write log (only
    `CLOCK_PATCH` + 54 program slots), `~PSP` signing, decoded `first.dat` / `resource.dat` leaves (including exact
    content equality for all 6 redrawn GIMs against `gfx.resource_edits()`) + `seekmap.dat`, `PARAM.SFO`/PNG/PMF assets,
    and zero leftover Japanese in built text. Rebuilt `build/digital_nanoha_en.iso` (142,682,112 bytes, sha1
    `21da7eb37c3307f21a913d04f1b7ea9b5d41e14d`); passed `tools/check.py` (28 tests + lint), `tools/staff.py check` and
    `emu.py --smoke` (2.7 s).
  - Phase 8 complete: built `tools/tour.py` (14 cold-boot scenes -> 30 EN|JP paired contact sheets across disc-only
    screens, all 7 addon screens with `work/addons/memstick`, live 19-card `staff.pmf` playback, XMB PNGs, and a full
    dialog + live-RAM EBOOT string viewer), `docs/visual-qa-brief.md`, and `docs/text_unshown.tsv`. Ran 2-pass
    independent visual QA (`vqa.py claude:claude-sonnet-5-6 --jp work/qa/tour_jp --passes 2`), fixed both round-1
    findings (`utf16_038` rewrapped to eliminate the one-word last line `"footage!"`, and `addon_clock_vinette` extended
    to open `○ Details`), rebuilt `build/digital_nanoha_en.iso` (142,682,112 bytes, sha1
    `ec9e16b00da40df0ebbb4b41e8694736c822687b`), re-ran chapter 01 story review (`ok`, `docs/polish.md` fully ticked),
    re-toured all 14 EN scenes on the rebuilt ISO and re-reviewed the 3 updated sheets (`30/30` current `ok`, `0`
    issues, `0` stale, `qa_gate.py scope`: `0` scenes to re-tour). Passed `emu.py --smoke` (3.4 s), `tools/check.py`
    (28 tests + lint), `textcover.py` (`194/197` shown via runtime `0x281F0` libfont hook + save SFO verification +
    string viewer, `3` sister-game `ULJS00241` append-data rows waived in `docs/text_unshown.tsv`), `tools/tour.py
    inkbox` (`11/11` centered choice/heading rects), `tools/tour.py freeze` (`4/4`), and `ocr_jp.py` across 109 raw
    frames (`0` unexpected Japanese in UMD text or redrawn graphics).
  - Phase 9 complete: completed two full turn-by-turn agent playtest sessions on the release candidate
    `build/digital_nanoha_en.iso` (sha1 `ec9e16b00da40df0ebbb4b41e8694736c822687b`): disc-only (`work/playtest/rc_disc`,
    35 steps) and addon-enabled (`work/playtest/rc_addons`, 53 steps) covering save creation/decline, Title, all 5 Main
    Menu modes, disc-only notices, Nanoha Vinette Clock (Title, Controls, Clock Settings, Vinette Settings, live 3D
    Clock), Bind Breaker (vertical prompt, Title, Help 1/2 & 2/2, Character Select, Stage Select), Movies, Custom Themes
    (including install dialog), and Staff Roll (`docs/bugs.md`: 0 bugs found; controls documented in
    `docs/playtester-brief.md`). Committed 4 full-frame 480×272 project-page screenshots in `docs/screenshots/`
    (`01-title.png`, `02-menu.png`, `03-clock-settings.png`, `04-controls.png`), updated `README.md` with full base ISO
    hashes and status, added `docs/release/README.md`, `docs/jp_kept.txt`, `tools/release.py`, and
    `tools/release_checks.py`. Ran `python -X utf8 tools/release.py --version 1.0 --force` (exit 0 in 35 s): build,
    28 tests + lint, smoke (1.8 s), `jp_left` (0 unexpected Japanese; 21 verified diagnostic/keep_jp runs skipped),
    `qa_gate` (30/30 visual QA + 2/2 story chapters ok, 0 stale, `qa_gate scope` clean), `page_shots` (4/4),
    `textcover` (194/197 shown, 3 waived), `boxes` (0 problems), `polish` (`docs/polish.md` + `docs/bugs.md`),
    `readme`, `debug_off`, `xdelta3` patch (`release/Digital_Nanoha_EN_v1.0.xdelta`, 13,004,685 bytes, sha1
    `ca4d302258537ef6ba02514fa4f672bcf3c112a5`), re-apply byte-exact verification, `patchaudit.py` (`carries 12.3 MB`
    across only the 8 intended files, `ok: no original data found in the patch`), and zip packaging
    (`release/Digital_Nanoha_EN_v1.0.zip`, 13,008,717 bytes, sha1 `2f79cdd4d3274ff6b0b685251d25e77e69c9b3bc`, holding
    only the `.xdelta` patch + filled `README.md`).
- **Next:** ready for owner review, real-hardware PSP/Vita verification if available, and publishing (`gh release
  create` is left to the owner).
- **Memory:** other jobs share this machine. `tools/staff.py build` failed twice when memory ran out. Run it alone.
  It takes about 3 minutes and only runs when the credits or its code change.
- **Later:**
  - Phase 8: a changed EBOOT moves the code addresses in `warp.py` (`GATES`, `SET_STATE`) and `scenes.tsv` only if
    code is added or removed; in-place string edits don't.
- **Magazine data (in `rom/`):** the owner added all seven `.7z` addon archives in `rom/` (`Junbi-Gou` -> `NPJH00027`,
  `Dai-1-Gou`..`Dai-6-Gou` -> `NPJH00032`..`NPJH00037`, gitignored). Extracted once (nothing executed, gitignored) and
  installed as real directories in `work/addons/memstick/PSP/GAME/<id>/` (one copy on disk; do not use Windows junctions
  with PPSSPPHeadless). All `.edat` files (`DLRESOURCE.edat`, `MAP.edat`, `MOVIE*.edat`) are already decrypted (plain
  GPDA, gzipped seekmap, plain PMF); both the unpatched ISO and `build/digital_nanoha_en.iso` open them with **no
  license errors**.
  - **Previously locked screens verified on `build/digital_nanoha_en.iso`** (`work/addons/en_*`): Nanoha Vinette Clock
    title (`vine_title`: Start / Controls / Exit), Controls page (`vine_help`), Clock Settings + confirm prompt, Vinette
    Settings (`Room`, `Mode`, `Event`, `Main Outfit`, `Second Outfit`), live running 3D clock, Bind Breaker Character
    Select (`Nanoha`, `Shamal`, `Reinforce` — longest name fits cleanly inside the arrows) + Stage Select + live stage
    gameplay, Movies list (`1/22`), and Custom Themes list (`1/7`) + real theme install prompt (`『雪のランデブー』`). No
    English overflow or art glitches found; include these screens in Phase 8's formal visual-QA tour.
  - **Japanese content inside the 7 addons** (not translated yet; awaiting owner's decision):
    - **281 player-facing text strings:** `dlclock.dat/text.dat/clothes.csv` (28 lines: 4/issue — character, outfit 1,
      room, outfit 2), `dlclock.dat/text.dat/event.csv` (210 event titles: 30/issue), `dlcustomtheme.dat/text.ptf` (14
      UTF-16LE strings: 7 theme titles + 7 multi-line descriptions), `dlnews.dat/text.txt` (22 UTF-16LE movie captions:
      1+3+4+6+3+3+2), and `PARAM.pbp` SFO `TITLE` (7 XMB titles). (`Scene.csv` has 2,064–3,104 lines/issue of internal
      choreography keywords, not player-facing prose.)
    - **Pictures, themes and media:** 77 GIMs in `DLRESOURCE.edat` (11/issue: Bind Breaker character/hit/select art
      carrying only the existing magazine logo that stays per D5; no new UI text panels), 7 `PARAM.pbp` XMB image sets
      (`ICON0.PNG`, `PIC0.PNG` with Japanese issue descriptions, `PIC1.PNG` with issue badge + `©なのはA's PROJECT`),
      7 `.ptf` custom theme files, 22 voiced Japanese PMF movies (`MOVIE*.edat`), and 119–135 `.ahx` voice clips/issue.
- **Not reachable without external software:** PSP firmware UI and the sister game's append data remain outside this tour.
- **Open bugs:** none in the build.
- **Not checked:** keyboard input in the PPSSPP window (`tools/ppsspp/`), because the run is unattended. Whether the
  voice clips play with text on screen.
- **Waiting on the user:** (none of these stops the work)
  - The 7 downloaded magazine addons open cleanly and hold 281 player-facing Japanese strings, 7 `PARAM.pbp` XMB image
    sets (`PIC0`/`PIC1`) and 22 voiced PMF movies (details above). Should we keep this patch scoped to the Catalog Binder
    UMD only, or also patch the addon data later?
  - Some staff names are likely readings, not known ones (`docs/credits.md`). Do you know any of them?
  - Real hardware check: `build/digital_nanoha_en.iso` has been tested in PPSSPP only (v2.0.2 / headless qa-4); please
    boot on a real PSP or PS Vita (Adrenaline) before publishing if hardware is available.
