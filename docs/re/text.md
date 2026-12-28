# Text

`first.dat/text.dat` holds two gzipped tables (verified by decoding them):

| Member | Encoding | Content |
|---|---|---|
| `utf8.txt.gz` | UTF-8 | 9 lines: disc IDs, save-data title and descriptions, the append-data texts of the sister game `ULJS00241` |
| `utf16.txt.gz` | UTF-16LE, **no BOM** (write with `utf-16-le`), CRLF | 138 lines (the last empty): menus, item descriptions, save and install messages, clock options |

**Format**: no pointers and no offsets; a string is its line number, so lines are never added or removed (line 35 is a
lone `　`). Recompressing the member with `gpda.zip_` boots and reads correctly, and a longer or shorter member is fine
(verified on the first save prompt).

**Break codes** (verified on the first save prompt, lines 63-64, with an edited line):

- `_` line break;
- `＿` paragraph break (blank half-line). Menu descriptions (lines 36-40) use it for every line, and `はい＿いいえ`
  (lines 17, 18) uses it to separate choices.
- Messages split around a number the program inserts: line 63 ends in `_`, then the KB figure, then line 64 (verified).

**Drawing**: system font through `libfont.prx` (no font file on the disc). ASCII renders, proportionally, centred on
the save prompt (verified). There is no font or width table to patch for Latin text.

**In RAM** (verified by swapping entries): `utf16.txt` is a vector of 0x20-byte string entries, one per line, starting
`{u32 length, u32 pointer}` after a flags word. A dialog or menu description keeps the text it opened with, so
`warp.py view` swaps the entry before the box opens. The main menu's button guide is built once with the menu.

**Open (phase 5): long lines crash.** Replacing line 63 with one of about 75 ASCII characters before its first `＿`
(longer than any original line) made the game read bad pointers and loop (`0x08826890`, the record walker at vaddr
`0x226c0`, see `program.md`). A short ASCII line works. The limit (characters per line, glyphs per box, or pixels) is
not found yet; find it before translating.

Program strings (magazine names, loading errors): `program.md`.
