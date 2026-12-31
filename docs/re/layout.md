# Text layout and marker build

Run `python -X utf8 tools/marker.py check` from the root. This needs the original inputs from
[text.md](text.md), the skill, PPSSPPHeadless and `pyeboot`. It builds `build/marker.iso` separately
from the translation, signs and checks the patched program, and generates `work/qa/marker/text.tsv`
for the skill's `boxes.py`. The scene proofs and states live beside that TSV. An identical image
can reuse newer scene proofs. Use `python -X utf8 tools/marker.py build` before the check to force
fresh states. The smoke, metadata and glyph probes always rerun.

## Font and crash limit

Keep the game's proportional PSP font. Verified in PPSSPP by trapping the return from
`sceFontGetCharInfo` at vaddr 0x281d8. The game sums horizontal advances in units of 1/64 pixel
and shifts the sum right by six at 0x281f0. The draw loop at 0x283a8 uses the same advance.
The marker check compares the table in `tools/layout.py` to the runtime values for every printable
ASCII character except underscore. The test includes double spaces. Underscore itself is a
line break, so use `[n]` in the script. Use `[p]` for fullwidth underscore.

The cache at 0x451ec makes **one texture entry per line**. At 0x452c0 it adds two pixels.
The allocator at 0x4530c requires the padded width to be strictly smaller than the remaining
row width. With an empty 512 px row, 509 passes and 510 fails. If no row fits it returns -2
at 0x45378. There is no automatic word wrapping. A line of 32 W's and an X (583 px) reproduced
the bad read at 0x08826890. A line of 74 i's and an X (330 px) rendered correctly.
The connection from the allocation failure to the invalid record pointer is inferred.

The save prompt shows nine lines at up to 509 px, rendered about 340 screen pixels wide,
with a warning icon above and a separate choice row below. A normal step is 18 screen pixels.
Each paragraph adds six. Keep the total from first to last baseline at or below 156 px.
This includes the assembled message, after the game's KB insertion. The first prompt showed
352 KB. The check reserves five digits. Split messages share a `dup` key and the gate measures
both halves together. The theme installer prepends a downloaded name at 0x624cc.
Give it its own line by starting 41 and 46 with a break. The actual names aren't on the disc.

## Applying the limits

- Use `layout.group(row)` to refine the bank's broad category. [boxes.tsv](../boxes.tsv) gives
  the unscaled width and a proof per group. Pass all display rows and a complete ID-to-text map
  to `layout.measure`. It expands variables before measuring. Also call `insert.encode` for byte
  budgets and argument counts. Keep the two tests separate. A 27-byte ELF slot can run out of
  space even when its dialog has room.
- Use stored `[p]` breaks in the main-menu descriptions. A line starts near x289 and should
  end by x469. The first row starts at y96. Keep the last above the controls. For choices,
  `[p]` separates options horizontally. Keep the option count. The menu title, subtitle and
  description are drawn at different scales.
- "Previous" and "Next" have their own group, `guide_item` (88 px): they start at x97, before the next
  icon at x173. The Confirm label keeps the narrower `guide` limit.
- ClockOption's Alarm Pattern row (`tools/insert.py`, `CLOCK_PATCH`) is patched in-place in `EBOOT.BIN`: both the
  pattern value (`x=228`) and voice value (`x=370 -> 392`) and their selection boxes (`x=227`, `x=369 -> 391`) scale
  from `0.85f` to `0.78f` (`0x7a9a0`, `0x7a9ec`, `0x7aa04`, `0x7ac1c`, `0x7ac90`, `0x7acbc`). This raises `clock`
  to 184 px and sets `voice` to 84 px without shifting any code addresses.
- Vinette Settings' selection highlight box (`tools/insert.py`, `CLOCK_PATCH` at file `0x7b5dc` / vaddr `0x7b588`) is
  patched in-place from `1.5f` (`0x3fc00000`) to `1.1875f` (`0x3f980000`) so the highlight bar and right selection
  arrow stay cleanly left of the `x=213` value column across every selectable row (`Room`, `Mode`, `Event`,
  `Main Outfit`, `Second Outfit`) while keeping the full `"Second Outfit"` label (D4, D17).
- The JSON IDs are zero-based. A marker like `[63]` is `utf16_063`. For `warp.py view` add one.
  The ELF marker uses the last four hex digits of the file offset. The two tiny slots use
  `[B]` and `[.]`. Date and time suffixes 102, 103, 105 and 106 use `[i]`, `[j]`, `[l]` and
  `[r]`. Digits mark themselves. The save strings use `[S1]` etc. The 55 data entries never
  receive markers. All probes run against a diagnostic build. The debug routes stay out of it.

## Scope of the proofs

The title caches lines 19–35 at 0x37d38, but the visible Start prompt and copyright line
come from GIMs 175 and 176 even with markers in 19–20. The cached text stays in scope. See
[graphics.md](graphics.md). The missing-data route now opens Clock Settings for measurement.
This does not supply playable stages, themes, movies or a running Vinette. The disc-only
tour cannot check their content or every combination of settings. For the install choices
the probe puts line 43 in the same choice renderer as the save prompt.

The final four rows of the TSV use UTF-8 **bytes** excluding the NUL. The external firmware
controls display. The check reads the title reported by PPSSPP and creates a real save
with Circle, then reads TITLE, SAVEDATA_TITLE and SAVEDATA_DETAIL from the new PARAM.SFO.
The screenshot shows all seven metadata values in the game's viewer. It cannot establish
how another game's append data or the PSP system menus look. Test those separately when
hardware and the corresponding software are available.
