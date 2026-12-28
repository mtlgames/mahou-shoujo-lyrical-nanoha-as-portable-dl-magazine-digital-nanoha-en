# Disc and containers

Disc ID `NPJH00031` (PSN release, disc version 1.01, `PSP_SYSTEM_VER` 6.20). Files that matter (`iso9660.py list`):

| File | Size | What it is |
|---|---|---|
| `SYSDIR/EBOOT.BIN` | 1.6 MB | encrypted program. `BOOT.BIN` beside it is 348 bytes shorter and contains only zeroes (verified from the original ISO). |
| `USRDIR/first.dat` | 1.5 MB | GPDA: image-sharing graphics, logos, save icon and picture, `seekmap.dat`, system sounds, `text.dat` |
| `USRDIR/resource.dat` | 1.9 MB | GPDA: `block.dat` (Bind Breaker), `clock.dat` (Vinette Clock), `init.dat` (13 voice clips), `title.dat` (title and menus) |
| `USRDIR/bgm.afs` | 11 MB | AFS with 3 entries, presumably music (not opened yet) |
| `USRDIR/staff.pmf` | 13 MB | staff roll movie |
| `PARAM.SFO`, `ICON0.PNG`, `PIC0.PNG`, `PIC1.PNG` | | XMB title and pictures; `PIC1.PNG` has Japanese art text; the other pictures haven't been viewed |
| `SYSDIR/UPDATE/` | 108 MB | 0-byte `PARAM.SFO`, `EBOOT.BIN` and `DATA.BIN`; not inspected, probably filler |

The magazine issues themselves were downloads. None are on this disc (guess, from the file list; the program's
strings about `Vol.%d` data being broken or unlicensed point the same way).

## GPDA (verified: `tests/test_gpda.py` rebuilds both archives byte-identical)

`tools/gpda.py` has the layout and the reader/writer. Archives nest up to three deep. Members sit on 0x800 boundaries.
Most graphics (`.gim`, `.gim.gz`) and the `text.dat` members are gzip streams; the header bytes are always
`1f8b 0800 00000000 02 0b`. Of the 177 leaves, 100 use gzip. On this machine Python 3.14's zlib-ng
produces different deflate bytes for 75 of them. `gpda.rebuild_plain` keeps the original stream when the
unpacked bytes match, so a translation patch only needs new streams for edits. `tests/test_identity.py`
checks the header, trailer and decoded contents of each fresh compression and compares the repacked disc
with the dump byte for byte.

## seekmap.dat (used by the game: verified)

A gzipped text file in `first.dat`. One line per member of `resource.dat`, tab-indented by depth:
`name offset size hash flag count`, for example `block.dat 2048 804864 3822471181 0 6`. Offsets are absolute in
`resource.dat` (`block.dat/game.dat` is at 4096), sizes are the stored (compressed) sizes. Line 1 is `resource.dat`
itself with its total size.

**The game loads by this map** (verified: emulator, scratch builds). Growing `block.dat/game.dat/ball0.gim`, which
shifts every later member, and mirroring `title.dat/menu01.gim` without touching the map: the save prompt shows, then
the screen stays black after it. The same build with every line's offset and size rewritten in `seekmap.dat` shows the
main menu with the mirrored label. **Every build that changes `resource.dat` must rewrite the map.**
`build.archives` runs `gpda.seekmap` after packing resources. It checks names and indentation against the
archive tree in directory order and rewrites just the offsets and sizes. `tests/test_recon.py` checks all
139 rows against the archive both before and after growing a nested member.

The hash column was left as it was for the changed member and the game accepted it (verified for `ball0.gim` and
`menu01.gim` as far as the main menu). What it covers is unknown: CRC-32 of the stored bytes, of the gunzipped bytes
and of the name, and Adler-32, all fail to match.

`first.dat` has no map: a changed `text.dat` member of another size works (`text.md`).

**Room to grow**: `iso9660.patch` moves a file that no longer fits to the end of the image (verified: the grown
`resource.dat` above boots).
