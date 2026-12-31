# Skill gotchas

- platform-psp.md: `pyeboot.decrypt` (0.3.0) takes two paths (in, out), not bytes.
- emulator-qa.md: a PPSSPP headless run whose game loops on bad reads writes hundreds of MB to `ppsspp.log` in `--out`
  and only ends at `--timeout`; delete the log afterwards.
- emulator-qa.md: with every emulator slot taken by other jobs, one short run can wait many minutes before it starts.
- emulator-qa.md §Debug tool: `scene_states.py` refuses PSP. A project script over `psp.Run` works: override `wait_stop`
  to read registers at an exec breakpoint on the screen-state setter, so each scene is proven without a RAM address.
- platform-psp.md: PPSSPPHeadless sends no WebSocket `log` event for a `log: true`, `enabled: false` breakpoint; use a
  stopping one.
- platform-psp.md: inspect GPDA member names with `repr`. Both `text.dat` paths end in an ASCII space (0x20).
- pipeline.md §Extract: a NUL-delimited scan missed three Shift-JIS messages after binary data ending in 0xff.
- pipeline.md §Identity: Python 3.14 on Windows can use zlib-ng. Even at level 9 with matching gzip headers,
  deflate bytes can differ. Keep the stored stream for unchanged data and test fresh compression separately.
- pipeline.md §Width gate — a 509 px line renders at about 340 screen pixels. Check native libfont advances
  before scaling. A longer line can fail texture allocation even with room left on screen.
- platform-psp.md — after a bad read, PPSSPP can keep returning stepping events at one emulated time.
  A socket timeout alone never fires. Give the entire route a deadline as well.
- emulator-qa.md — under load, even a 90-frame redraw can hit a 15-second WebSocket timeout.
  The box probe allows 120 seconds per stop and resets its overall deadline for each case.
- graphics.md §Movies: text over a mostly still animated picture needs no hand repair. Take each covered pixel from
  frames of the same animation phase with no text there, add the scene's slow colour change per row, then carry the
  difference seen around the letters over them (`tools/staff.py`).
- graphics.md §Movies: 2,888 PSP frames are 1.1 GB as arrays. Keep them in a memory-mapped file. libx264 failed with
  "malloc of size 1500068 failed" while two copies were in memory on a shared machine.
- graphics.md §Movies: a wrapper that ends in `tail` or `echo` hides a failed encode. Pass the exit code through.
- graphics.md §Edit: find the repeat of a patterned background before inpainting. Both help pages repeat every 99 x 60 px.
- translation.md §Story pass: `chapters` listed debug records as empty English. This repo's `story()` skips `status: data`.
- pipeline.md §Width gate — `boxes.py` takes headerless rows or a commented header. It skips numeric checks
  for `px` groups. The project must measure both Japanese and English itself.
- platform-psp.md: on Windows, PPSSPPHeadless hangs (`debugger port never opened`) when `PSP/GAME/<id>` folders
  inside `--memstick` are NTFS directory junctions; use real directories instead.
- emulator-qa.md §Visual QA: pass native-resolution `frames/` dirs to `ocr_jp.py` rather than whole contact sheets
  (`--scale 2` on 2000 px sheets takes >5 min on CPU vs ~30 s on raw 480x272 frames).
- platform-psp.md: when a tour dir holds a game-written `savedata/` copy (`ICON0.PNG`/`PIC1.PNG`), pass
  `--exclude "*/savedata/*"` to `qa_gate.py init` alongside `"*/frames/*"` to avoid unreviewed-PNG warnings.
- pipeline.md §Release: `qa_gate.py scope` prints `0 scenes to re-tour` on stderr rather than stdout, so wrapper checks
  must inspect `stdout + stderr`.
