# EBOOT.BIN

`pyeboot.decrypt(EBOOT.BIN, out)` gives the plain ELF (1,592,596 bytes, same size as `BOOT.BIN`), one LOAD segment
(file offset 0x54 = vaddr 0), relocatable, module name `ookami` (verified). `work/re/EBOOT.ELF`, not committed. To
disassemble, strip the 0x54-byte header and use `disasm.py --arch mips` with base 0.

## Japanese strings in the program (Shift-JIS; file offsets; found by scan, use on screen not proven)

| Offset | Content |
|---|---|
| 0x128b44 | character data missing, press HOME |
| 0x128e40, 0x128e54 | `%sの読み込みに失敗`, NPDRM module load failure |
| 0x129348.. | seven magazine issue names `【デジタルなのは　準備号】`..第六号, repeated in 5 places (0x129348, 0x129574, 0x1297c8, 0x129b9c, 0x129e30) |
| 0x129428.. | `%sの_読み込みに失敗しました` and variants, `本機能をお楽しみいただくには、_別途マガジンデータが必要です` |
| 0x1294b8 | hold the PSP vertically, then press L or Circle (Bind Breaker) |
| 0x129d74 | `%sの_%sが存在しません` |
| 0x129f30.. | Vinette settings could not be loaded |
| 0x12a0e8 | 戻る |
| 0x12a114 | snooze off |
| 0x12a844 | この設定でよろしいですか？ |

The same `_` / `＿` break codes as `text.dat`. The rest of the Japanese (`生成`, `解放`, `IDが一致しません`, ...) reads as
debug logging. UTF-8 and UTF-16 scans found no other sentences. No `text.dat`, `seekmap` or member names appear in the
program, so it reaches archive members by index or through the table it loads.

## Screens and magazine data (verified in the emulator by `tools/debug/warp.py`)

The program loads at `0x08804000`. `setState(obj, state, deferred)` at `0x44db4` takes every screen change; the calls'
`caller:state` pairs identify screens (the proofs in `tools/debug/scenes.tsv`).

Issues are read from `ms0:/PSP/GAME/<id>/map.edat` and `dlresource.edat` (NPDRM), ids like `NPJH00027`. Each feature
tests the word that `0x5325c`'s object starts with; replacing the `lw` after those calls with `li v0, 1` (`GATES` in
`warp.py`) opens Bind Breaker's title, help and exit/save screens without any data. Its START then fails to load the
issue and the game crashes; the clock shows the load-failed message; movies and themes keep their own check.

## Loaders (verified by disassembly unless noted)

- `0x3bbc0` (vaddr) loads `utf16.txt`: every line goes into its own dynamic string in a vector, so lines have no fixed
  load buffer.
- `0x50e80`..`0x51040`: loader of the downloaded magazine data (strings `LoadResTable:...`, `sceNpDrm...`): u32 size,
  payload, u32 CRC at the end. It is not used for `first.dat`/`resource.dat` (guess, from the DRM calls).
- `0x226c0`: walks a list of 0x14-byte records by type (1-4). The long-line crash below lands here.
