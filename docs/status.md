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
  - Vinette Settings highlight fix (2026-12-31, D17): verified against the untouched Japanese disc + untouched issues
    (`work/qa/vinette_arrow_check/vinette_rows_jp_vs_en.png`) that no JP Vinette row overlaps the `x=213` value column,
    whereas English `"Second Outfit"` (140 px vs JP's max `メイン衣装設定` 126 px) pushed the `1.5f` highlight box right
    arrow to `x=213.75` onto the first letter of the value. Patched the Vinette highlight width multiplier in-place
    (`tools/insert.py`, `CLOCK_PATCH`, `EBOOT.ELF` `0x7b5dc` / vaddr `0x7b588`: `1.5f` -> `1.1875f`), verified all 5
    selectable rows (`Room`, `Mode`, `Event`, `Main Outfit`, `Second Outfit`) clear `x=213` cleanly, re-toured all 14
    base QA scenes (`14/14` ok, `11/11` inkbox ok), passed 2-pass Codex visual QA on the 1 changed sheet
    (`addon_clock_vinette/sheet`, `0` issues), and re-ran `python -X utf8 tools/release.py --version 1.0 --force`
    (exit 0: `build/digital_nanoha_en.iso` 142,682,112 bytes sha1 `4281f1a395032acec43df8b7b286ef9284642f55`,
    `release/Digital_Nanoha_EN_v1.0.xdelta` 13,004,676 bytes sha1 `001ad8a67db64ae8fe0b1cd2f20069ef85d3f29e`,
    `release/Digital_Nanoha_EN_v1.0.zip` 13,009,023 bytes sha1 `79420642eb0f7012b162013309fee94502b838cd`, `37/37`
    tests + `533/533` lint, smoke 2.1 s, `jp_left` 0, `qa_gate` 30/30 + 3/3 ok, `patchaudit` ok).
- **Next:** publish v1.0 release and clean up temporary workspace files (`rom/`, `release/`, and mirror backup stay).
- **Memory:** other jobs share this machine. `tools/staff.py build` failed twice when memory ran out. Run it alone.
  It takes about 3 minutes and only runs when the credits or its code change.
- **Later:**
  - Phase 8: a changed EBOOT moves the code addresses in `warp.py` (`GATES`, `SET_STATE`) and `scenes.tsv` only if
    code is added or removed; in-place string edits don't.
- **Magazine data (in `rom/`):** the owner added all seven `.7z` addon archives in `rom/` (`Junbi-Gou` -> `NPJH00027`,
  `Dai-1-Gou`..`Dai-6-Gou` -> `NPJH00032`..`NPJH00037`, gitignored). To re-extract them into
  `work/addons/memstick/PSP/GAME/<id>/` after cleanup (real directories, no Windows junctions):
  `mkdir -p work/addons/memstick/PSP/GAME` then for each `rom/*Addon*.7z` run
  `tar -xf "<archive>.7z" -C work/addons/memstick/PSP/GAME` (PowerShell:
  `New-Item -ItemType Directory -Force work/addons/memstick/PSP/GAME; Get-ChildItem rom/*.7z | ForEach-Object { tar -xf $_.FullName -C work/addons/memstick/PSP/GAME }`),
  then verify with `python -X utf8 tools/addons.py identity`. All `.edat` files (`DLRESOURCE.edat`, `MAP.edat`,
  `MOVIE*.edat`) are already decrypted (plain GPDA, gzipped seekmap, plain PMF); both the unpatched ISO and
  `build/digital_nanoha_en.iso` open them with **no license errors**.
  - **Previously locked screens verified on `build/digital_nanoha_en.iso`** (`work/addons/en_*`): Nanoha Vinette Clock
    title (`vine_title`: Start / Controls / Exit), Controls page (`vine_help`), Clock Settings + confirm prompt, Vinette
    Settings (`Room`, `Mode`, `Event`, `Main Outfit`, `Second Outfit`), live running 3D clock, Bind Breaker Character
    Select (`Nanoha`, `Shamal`, `Reinforce` — longest name fits cleanly inside the arrows) + Stage Select + live stage
    gameplay, Movies list (`1/22`), and Custom Themes list (`1/7`) + real theme install prompt (`『雪のランデブー』`). No
    English overflow or art glitches found; include these screens in Phase 8's formal visual-QA tour.
  - **Addon translation complete (2026-12-31, D16):** translated all **281 player-facing text strings**
    (`script/addons/NPJH*.json`: `clothes.csv` 28, `event.csv` 210, `text.ptf` 14, `text.txt` 22, `PARAM.pbp` SFO
    `TITLE` 7; `Scene.csv` untouched) and redrew all **21 `PARAM.pbp` images** (`tools/addons_gfx.py` ->
    `build/addons_gfx/<id>/{icon0,pic0,pic1}.png`, gitignored, keeping original logos per D5/D9). Added `addons.sha1`, `tools/addons.py`, `tools/addons_gfx.py`, `tools/addons_qa.py`,
    `tests/test_addons.py`, and `docs/release/ADDONS_README.md`; verified `MAP.edat`'s 4-byte length prefix + gzip +
    CRC-32/MPEG-2 trailer and per-entry hashes (`EBOOT.ELF` `0x4290c`/`0x50fb8..0x51040`), byte-identical rebuild of all
    21 files, full 281-string round-trip, zero leftover Japanese, and libfont pixel-width checks via `tools/batches.py`.
    Independent Codex review (`review_agent.py codex`): applied all Pass-1 fixes (35 entries) and passed Pass-2 story
    review (`03_magazine_addons`: `ok`, 0 Critical/Important/Minor; `qa_gate.py check` 3/3 chapters ok). Verified in
    PPSSPP (`tools/addons_qa.py` -> `work/qa/addons/`): Vinette Settings across all 7 issues (room, 2-line `with ...`
    events, main/second outfits) + live 3D running clock, all 22 Movie captions, and all 7 Custom Themes + install,
    complete, and overwrite prompts. Packaged and verified all **21 per-file xdelta3 patches**
    (`release/Digital_Nanoha_Addons_EN_v1.0/` and `release/Digital_Nanoha_Addons_EN_v1.0.zip`, 1,374,334 bytes, sha1
    `7a7270c4a57fdeef8d7b24e90ab1a63878f420ce`) by re-applying every `.xdelta` to a fresh copy of the decrypted
    originals and comparing bytes and hashes. Left in Japanese by scope/decision: the 22 PMF movies (`MOVIE*.edat`,
    no subtitles), `.ahx` voice clips, 7 `.ptf` theme payload binaries, `Scene.csv` internal keywords, and original
    Japanese logos on art/GIMs (D5, D9).
- **Not reachable without external software:** PSP firmware UI and the sister game's append data remain outside this tour.
- **Open bugs:** none in the build.
- **Not checked:** keyboard input in the PPSSPP window (`tools/ppsspp/`), because the run is unattended. Whether the
  voice clips play with text on screen. Real PSP / PS Vita (Adrenaline) hardware (PPSSPP only).
- **Waiting on the user:** (none of these stops the work)
  - Some staff names are likely readings, not known ones (`docs/credits.md`). Do you know any of them?
  - Real hardware check: `build/digital_nanoha_en.iso` and the 7 patched magazine issues have been tested in PPSSPP only
    (v2.0.2 / headless qa-4); please verify on a real PSP or PS Vita (Adrenaline) before publishing if hardware is
    available.
