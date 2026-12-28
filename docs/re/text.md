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

## Extracted script

`python -X utf8 tools/extract.py` creates missing JSON files only. Use `--show utf16` (or another
bank name) to print a fresh bank without overwriting edits. The original ISO and the plain program
described in [program.md](program.md) are required. `python -X utf8 tests/test_extract.py` checks the
committed Japanese, all offsets, round trips and coverage against those inputs.

| Bank | Text | Data | Addressing |
|---|---:|---:|---|
| utf8 | 6 | 4 | Save titles and descriptions. Keep the two game IDs, DAT and the empty suffix. |
| utf16 | 136 | 2 | The spacer at 35 and empty suffix at 137 stay in place. |
| program | 54 | 49 | Plain ELF file offsets. Keep all repeated issue names as separate slots. |
| sfo | 1 | 0 | UTF-8 XMB TITLE in PARAM.SFO, 127 bytes plus NUL. |

The `line` indices start at zero and match `warp.py view`. Both GPDA names end in a space after `.gz`.
Offsets in these two files refer to the original uncompressed bytes. Rebuild by joining all rows,
including the final empty one, with CRLF. `[n]` encodes the ASCII underscore and `[p]` the fullwidth
underscore. `[lf]` is a literal LF in diagnostic strings. Preserve printf arguments in order. Rows
sharing a `dup` key belong to one number prompt. Test each pair together. Only 63/64 has been
verified on screen so far.

Exclude `status: data` from markers, translation and insertion. The 197 remaining rows include
digits, symbols and existing English. The `box` values are provisional until phase 5. A numeric
`max` is the in-place byte budget excluding the NUL, including alignment padding in ELF slots.
A null value means the line table has no fixed slot. Screen limits still need measurement.

Verified by byte scan of the unpacked archives. Outside the two text members, the name and Unicode
kana searches found no matches. Shift-JIS kana runs occurred in GIM pixels. In the program the two
outlying runs at 0xf4e8d and 0xf5021 cross entries of character tables. The scan cannot identify text
drawn as art or assembled in code. See [graphics.md](graphics.md) for art and the staff movie.
