# Magical Girl Lyrical Nanoha A's Portable: DL Magazine Digital Nanoha (PSP) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Build:    `python -X utf8 build.py`        -> build/digital_nanoha_en.iso (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this; once per clone: `git config core.hooksPath tools/hooks`)
- Marker:   `python -X utf8 tools/marker.py check` (diagnostic ISO, scene tour and width gate, see `docs/re/layout.md`)
- Smoke:    `python -X utf8 tools/skill.py emu.py build/digital_nanoha_en.iso --out work/qa/smoke --route tools/routes/boot.txt --smoke` (cold boot -> main menu)
- Warp:     `python -X utf8 tools/debug/warp.py regen` (every scene of `tools/debug/scenes.tsv` from a cold boot -> `work/states/<name>.ppst` + .png); `... warp.py view 75,82 --box dialog|menu` shows `text.dat` lines in the game's box
- Unpack:   `python -X utf8 tools/gpda.py x work/disc/PSP_GAME/USRDIR/first.dat work/disc/PSP_GAME/USRDIR/resource.dat --out work/unpacked` (after `python -X utf8 tools/iso9660.py x rom/<dump> work/disc`)
- Release:  `python -X utf8 tools/release.py --version X.Y` (from phase 9; patch + verify; never publish without the user)

## Paths
- Original ISO: `rom/` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`; path constants in `tools/disc.py`).
- Emulator: headless QA runs the machine-wide PPSSPPHeadless fork (`fetch_emu.py ppsspp-headless`, qa-4); the window build for playing is `tools/ppsspp/` (v2.0.2, gitignored). Settings that match real hardware: `tools/emu-config/ppsspp-hw.ini`. Savestates: `work/states/`.
- Text: `script/`. Images: `tools/gfx.py` -> `build/gfx/` (gitignored). Staff movie: `script/credits.tsv`, `tools/staff.py` (cached in `work/staff/`). Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.

## Rulings
- Edit source files (.py .json .tsv) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the types shipped by the plugin (`translate-retro-game:translator`, `reviewer`, `visual-qa`, `playtester`, `graphics`), never general-purpose.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Reproduce in the emulator, fix, commit with `Fixes #N`, update `docs/status.md`.
- In the game's menus Circle confirms and Cross goes back. On the first prompt Circle creates a save and Cross skips it.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
