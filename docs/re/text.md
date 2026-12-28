# Text

`first.dat/text.dat` holds two gzipped tables (verified by decoding them):

| Member | Encoding | Content |
|---|---|---|
| `utf8.txt.gz` | UTF-8 | 9 lines: disc IDs, save-data title and descriptions, the append-data texts of the sister game `ULJS00241` |
| `utf16.txt.gz` | UTF-16LE with BOM, CRLF | one string per line: menus, item descriptions, save and install messages, clock options |

Guesses, still to be proven:
- The program picks a string by its line number, so lines must never be added or removed (one line is a lone `　`).
- `_` is a line break and `＿` a paragraph or choice break (`はい＿いいえ`). The first boot prompt fits this: small gap at
  `_`, bigger gap at `＿`. But the menu descriptions use `＿` for plain line breaks.
- Some messages are split around a number the program inserts (`...作成するには_` + size + `KBの空き容量が...`).

Drawn with a system font through `libfont.prx` (guess: the disc ships that module and has no font file of its own).

Not searched yet: strings inside `EBOOT.BIN`. Text drawn as graphics isn't surveyed yet either.
