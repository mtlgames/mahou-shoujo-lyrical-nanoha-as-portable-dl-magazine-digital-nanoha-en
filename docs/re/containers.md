# Disc and containers

Disc ID `NPJH00031` (PSN release, disc version 1.01, `PSP_SYSTEM_VER` 6.20). Files that matter (`iso9660.py list`):

| File | Size | What it is |
|---|---|---|
| `SYSDIR/EBOOT.BIN` | 1.6 MB | encrypted program; `BOOT.BIN` beside it is 348 bytes shorter and hasn't been looked at yet |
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
`1f8b 0800 00000000 02 0b`.

## seekmap.dat (format read from the plain text, use not proven)

A gzipped text file in `first.dat`. One line per member of `resource.dat`, tab-indented by depth:
`name offset size hash flag count`, for example `block.dat 2048 804864 3822471181 0 6`. Offsets are absolute in
`resource.dat` (`block.dat/game.dat` is at 4096), sizes are the stored (compressed) sizes. The game probably seeks
by this map, so a member that moves or changes size needs a new line. Open: what the hash covers (the name, or the
data?) and whether the game checks it.
