# EBOOT.BIN

`pyeboot.decrypt(EBOOT.BIN, out)` gives the plain ELF (1,592,596 bytes, same size as `BOOT.BIN`), one LOAD segment
(file offset 0x54 = vaddr 0), relocatable, module name `ookami` (verified). `work/re/EBOOT.ELF`, not committed. To
disassemble, strip the 0x54-byte header and use `disasm.py --arch mips` with base 0.

## Japanese strings in the program (Shift-JIS; file offsets; found by scan, use on screen not proven)

| Offset | Content |
|---|---|
| 0x128b44 | character data missing, press HOME |
| 0x128e40, 0x128e54 | module load failures (verified diagnostics, see below) |
| 0x129348.. | seven magazine issue names `【デジタルなのは　準備号】`..第六号, repeated in 5 places (0x129348, 0x129574, 0x1297c8, 0x129b9c, 0x129e30) |
| 0x129428.. | `%sの_読み込みに失敗しました` and variants, `本機能をお楽しみいただくには、_別途マガジンデータが必要です` |
| 0x1294b8 | hold the PSP vertically, then press L or Circle (Bind Breaker) |
| 0x129d74 | `%sの_%sが存在しません` |
| 0x129f30.. | Vinette settings could not be loaded |
| 0x12a0e8 | 戻る |
| 0x12a114 | snooze off |
| 0x12a154 | load failed, restoring default Vinette settings |
| 0x12a480 | middle dot: joins two names read from the downloaded Japanese magazine data (code at 0x70f48), so it stays (`script/keep_jp.txt`) |
| 0x12a844 | この設定でよろしいですか？ |

The same `_` / `＿` break codes as `text.dat`. The rest of the Japanese (`生成`, `解放`, `IDが一致しません`, ...) reads as
debug logging. UTF-8 and UTF-16 scans found no other sentences. No `text.dat`, `seekmap` or member names appear in the
program, so it reaches archive members by index or through the table it loads.

## Extraction checks

`tools/extract.py` reads the original plain ELF in `work/re/EBOOT.ELF`. Keep this file outside Git.
Its SHA-256 is `00eebaa4ed3836c3ef890e9259b02b27055c627cf22f4eec7f8382b9014eea01`.
`tests/test_extract.py` checks these Shift-JIS pools in addition to checking the original ISO.

- File range [0x128b44, 0x12a8d0) has 54 possible display strings, six strings made of break codes and
  16 diagnostic lines. The two module errors at 0x128e40 and 0x128e54 go to vaddr 0x35878, as does the
  StartCheckSize retry log. Verified by disassembly at 0x48c20, 0x48c80 and 0x66630. The callee saves
  argument registers and returns zero without using the message. Other log classifications are based
  on the diagnostic wording and trailing LF.
- [0x1308b4, 0x130dcc) has 27 more diagnostic lines tagged `[WAR]` or `[ERR]`. The float before
  0x130cd4 ends in 0x3f. It does not belong to the message. Only the application pool is for markers.
- Verified from the ELF relocations and the five seven-pointer arrays. Addresses in the arrays are
  file offsets minus 0x54. Every application string starts at a direct target or a matching relocated
  low halfword. No direct pointer or relocated low halfword matches an interior byte of those slots.
  This does not establish which messages the player can reach.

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
- `0x226c0`: walks a list of 0x14-byte records by type (1-4). The [long-line crash](layout.md) lands here.

## Clock settings without downloaded data

Verified in PPSSPP on both original and marker text. The branch at `0x6df48` normally requests state
0x24 (no magazine). The debug tool's `options` route requests 0x10 instead. The dispatch table at
0xe03dc leads to `0x6cf6c`, which calls `0x6efd0` to construct ClockOption. It progresses to 0x11 and
the options page reaches `785e0:5`. The loop at `0x78228` caches 53 strings starting with index 82.
Only the emulator's memory changes. Nothing in the built program forces this route.
