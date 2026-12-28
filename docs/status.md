# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon is next. Setup (phase 0) passed on 2026-12-29.
- **Done:**
  - Repo wired: check, pre-commit hook, `rom.sha1`, PPSSPP headless (qa-4) and window build (v2.0.2), guard hook proven
    in the session. `build.py` runs with no edits and gives an image with the dump's own SHA-1.
  - Smoke route `tools/routes/boot.txt`: cold boot -> save prompt -> logos -> title -> main menu. State there:
    `work/states/menu.ppst` (original data).
  - First look at the disc, ahead of phase 1: `docs/re/containers.md` (GPDA archives, `tools/gpda.py` rebuilds both
    byte-identical) and `docs/re/text.md` (one UTF-16 string table of under 200 lines, so most of the work is graphics).
- **Next (phase 1):**
  - Search for an earlier patch and documentation of this disc (not done yet).
  - Decrypt `EBOOT.BIN` (`pyeboot`), look for strings in it, find how it reads `text.dat`, what it does with `_` and `＿`,
    how it draws text (`libfont.prx`), and whether it checks the hash in `seekmap.dat`.
  - Graphics survey into `docs/re/graphics.md`: every GIM in both archives (`gim.py scan work/unpacked`), the four XMB
    and two save pictures, and `staff.pmf`. Check whether the voice clips (`init.dat`, `block.dat/voice.dat`) play
    with or without text on screen.
- **Open bugs:** none.
- **Not checked:** keyboard input in the PPSSPP window (`tools/ppsspp/`), because the run is unattended. Input does reach
  the game in the headless build (`emu.py --selfcheck` passed).
- **Waiting on the user:** nothing.
