# Skill gotchas

- platform-psp.md: `pyeboot.decrypt` (0.3.0) takes two paths (in, out), not bytes.
- emulator-qa.md: a PPSSPP headless run whose game loops on bad reads writes hundreds of MB to `ppsspp.log` in `--out`
  and only ends at `--timeout`; delete the log afterwards.
- emulator-qa.md: with every emulator slot taken by other jobs, one short run can wait many minutes before it starts.
