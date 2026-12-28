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
