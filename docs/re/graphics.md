# Text drawn as graphics

Surveyed statically (verified by looking at every image): all 96 unique GIMs (`gim.py scan work/unpacked`, ids below),
the XMB and save pictures, and `staff.pmf` (one frame every 4 s). Seen in the emulator (debug-tool scenes): the title,
main menu, staff roll, Bind Breaker title and both help pages (116_0, 117_0). The clock's images and `char_name` are not
reachable without downloaded issues. The only GIM magic in `EBOOT.BIN` is the reader's constant, so no art hides in the
program.

## To redraw

| id | File | Size | Japanese on it |
|---|---|---|---|
| 111_0 | `block.dat/select.dat/char_name` | 512x256 | seven character names (vertical-hold art): Nanoha, Fate, Hayate, Signum, Vita, Shamal, Reinforce |
| 116_0 | `block.dat/title.dat/blockhelp1` | 512x272 | Bind Breaker help page 1: rules and controls (rotated) |
| 117_0 | `block.dat/title.dat/blockhelp2` | 512x272 | help page 2: items (rotated) |
| 154_0 | `clock.dat/ClockTitle.dat/vine_help` | 512x272 | clock controls page |
| 155_0 | `clock.dat/ClockTitle.dat/vine_title` | 512x272 | the menu under the logo: 開始 / 操作説明 / 終了 |
| 176_0 | `title.dat/titlebg` | 512x272 | ©なのはA's PROJECT at the foot of the image. Keep the logo decision below. The title shows this texture even with markers in lines 19 and 20. |
| - | `PSP_GAME/PIC0.PNG` | | XMB description of the binder |
| - | `PSP_GAME/ICON0.PNG`, `PIC1.PNG` | | the caption カタログバインダー (the logo above it stays, see below) |
| - | `PSP_GAME/USRDIR/staff.pmf` | 480x272, 95.8 s, 29.97 fps | staff roll: white text over animated art, baked into the H.264 video (D3: English) |

All of these are redrawn (phase 6). `python -X utf8 tools/gfx.py draw` makes the still images from the disc's art into
`build/gfx/<name>.png` (upright, gitignored). `gfx.py check` compares them with the generator, rejects any change outside the text areas and
decodes what the build stores. `tools/staff.py` makes the movie from `script/credits.tsv`.

## How the originals are built (verified on the pixels)

- The paper of both help pages repeats exactly every 99 x 60 pixels, so the art under the text is known, not guessed.
- The copyright line on PIC1 and on 176_0 has the same letter shapes. NANOHA is made of the line's own N, A and O.
- `staff.pmf` has no text-free layer. The sky, frame and flowers stand still while the sky's colour drifts, and Nanoha
  sways in a 40-frame cycle. Pixels under a letter come from frames of the same phase in which no text covers them.
  Traces of a faded card stay until the next I frame (every 59 frames). The picture fades to black over frames 2588-2664.
- Only groups of pictures with a changed frame are encoded again, into the same packs. The movie keeps its size, header,
  clocks and audio packs (`staff.py check`). The result is cached in `work/staff/` under a hash of its inputs. One encode
  takes minutes, and the frame files there are 1.1 GB each.

## Logos (D5: no official English version, so the lettering stays)

`title.dat/titlebg` (176_0, DLマガジン デジタルなのは), `ClockOption.dat/vinelogo` (151_0) and the same logo on
`vine_title` (なのヴィネ, already subtitled NANOHA VINETTE CLOCK), `block.dat/title.dat/blocklogo` (118_0, バインドブレイカー,
already subtitled BIND BREAKER), and the magazine logo on ICON0/PIC1 and the save pictures. The small descriptive
captions inside the logos (着せ替えブロック崩し, デジタルフィギュアクロック) stay too: they are part of the logo artwork (D9).

## Already English or no text

Company logos (006-010), button icons (001), NOW LOADING (002), main-menu labels `title.dat/menu01..05` (169-173),
PUSH START BUTTON (175), Bind Breaker banners 061-071, 108, 110, 113-115 (rotated English), stage numbers (109),
holiday names `ClockFullTimer.dat/holiday01/02` (127-128, English; "BUDDIST FESTIVAL" is the original's spelling),
clock digits, emotion balloons (131-146), backgrounds, sprites and effects.
