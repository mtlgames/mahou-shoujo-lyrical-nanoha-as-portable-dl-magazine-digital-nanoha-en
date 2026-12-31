# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D8 are the owner's standing answers for unattended runs.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-29 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order, given name first (Nanoha Takamachi) |
| D2 | 2026-12-29 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons |
| D3 | 2026-12-29 | Credits | stay Japanese, translate | English (this includes the staff roll movie, `staff.pmf`) |
| D4 | 2026-12-29 | Abbreviations | engine work first (default), abbreviate | Skill default: full names and terms, engine work before shortening |
| D5 | 2026-12-29 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); the original logo stays only if it has no official English version |
| D6 | 2026-12-29 | Specs and plans | need approval, pre-approved | Pre-approved, through every checkpoint |
| D7 | 2026-12-29 | Saves or savestates to start from | - | None provided; build the debug tool as usual |
| D8 | 2026-12-29 | Review agent | claude, codex, opencode, antigravity | codex, through `review_agent.py` / `vqa.py` |

Made by the agent in an unattended run (everything is pre-approved, D6). The owner can overrule any of them.

| # | Date | Question | Options | Decision and reason |
|---|---|---|---|---|
| D9 | 2026-12-29 | Captions inside the logos | translate, keep | Keep: part of the logo artwork, which stays under D5 |
| D10 | 2026-12-29 | Weekday ranges in the alarm list (`utf16_111`, `utf16_112`) | full names, "Mon-Sat" and "Sun/Holidays", move the next column in code | Replaced by D14. (Originally abbreviated as a last resort before patching the row layout.) |
| D11 | 2026-12-29 | SE beside "Voice 1/2" (`utf16_116`) | Sound Effect, Sound | Replaced by D15. (Originally "Sound", which did not contrast clearly with "Voice 1/2".) |
| D12 | 2026-12-29 | Publisher's name in the credits | NAMCO BANDAI, BANDAI NAMCO | NAMCO BANDAI Games Inc.: the company's English name in 2010, and the NBGI of the copyright line |
| D13 | 2026-12-29 | Staff names with no known English spelling | leave in Japanese, most likely reading | Most likely Hepburn reading (D2, D3). The doubtful ones are in `docs/credits.md` |
| D14 | 2026-12-31 | Weekday ranges in the alarm list (`utf16_111`, `utf16_112`) | full names via EBOOT patch, abbreviate | Full names ("Monday-Saturday", "Sundays/Holidays") per D4: patched ClockOption's Alarm Pattern row in-place (`tools/insert.py`: scale 0.85f -> 0.78f, voice column x=370 -> 392) so both fit beside the voice column with arrow clearance |
| D15 | 2026-12-31 | SE beside "Voice 1/2" (`utf16_116`) | Effect, Sound Effect | "Effect": clearly distinguishes non-voice alarm sound effects from "Voice 1" / "Voice 2" with no abbreviation, while fitting cleanly at x=392 beside "Monday-Saturday" and "Sundays/Holidays" ("Sound Effect" at 133 px cannot fit without severely shrinking or misaligning the table) |
| D16 | 2026-12-31 | Scope of the 7 magazine issues (`NPJH00027`, `NPJH00032`–`NPJH00037`) | UMD only, text + PARAM.pbp pictures, also subtitle movies | Owner approved translating the 281 text strings (`clothes.csv`, `event.csv`, `text.ptf`, `text.txt`, `PARAM.pbp` titles) and the 7 `PARAM.pbp` image sets (`ICON0`/`PIC0`/`PIC1`, keeping logos per D5/D9), packaged as per-file xdelta3 patches against the decrypted files; the 22 movies (`MOVIE*.edat`) and voice clips stay Japanese with no subtitles |
| D17 | 2026-12-31 | Vinette Settings right arrow touching value column on `"Second Outfit"` | shorten label, narrow highlight multiplier in code | Patched Vinette Settings' highlight box width multiplier in-place (`tools/insert.py`, `CLOCK_PATCH`, `EBOOT.ELF` `0x7b5dc` / vaddr `0x7b588`: `1.5f` -> `1.1875f`) per D4; original JP never overlapped (`メイン衣装設定` 126 px -> right edge 198.75 px vs value `x=213`), while English `"Second Outfit"` (140 px) hit `213.75 px` at `1.5f`. At `1.1875f`, every selectable row (`Room`, `Mode`, `Event`, `Main Outfit`, `Second Outfit`) clears `x=213` cleanly with no label abbreviation |
