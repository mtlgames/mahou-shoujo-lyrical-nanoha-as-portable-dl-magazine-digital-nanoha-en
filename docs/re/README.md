# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| `containers.md` | disc layout, GPDA archives, `seekmap.dat`, gzip members | layout and map verified, hash open |
| `text.md` | `text.dat` tables, break codes, drawing | verified, see also `layout.md` |
| `layout.md` | marker build, texture limit, measured widths, missing content | PPSSPP proofs under `work/qa/marker` |
| `program.md` | EBOOT decryption, its Japanese strings, loaders | strings found by scan |
| `graphics.md` | every text-bearing image and the staff movie | surveyed statically, screens not yet matched |
