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
| D10 | 2026-12-29 | Weekday ranges in the alarm list (`utf16_111`, `utf16_112`) | full names, "Mon-Sat" and "Sun/Holidays", move the next column in code | Abbreviate, as a last resort: full names need 180 px, and the voice column starts at 144. The Japanese shortens the days too (月～土). Listed under "Waiting on the user" |
| D11 | 2026-12-29 | SE beside "Voice 1/2" (`utf16_116`) | Sound Effect, Sound | "Sound": the full term needs 133 px of 108, and "Sound" already contrasts with the voices |
| D12 | 2026-12-29 | Publisher's name in the credits | NAMCO BANDAI, BANDAI NAMCO | NAMCO BANDAI Games Inc.: the company's English name in 2010, and the NBGI of the copyright line |
| D13 | 2026-12-29 | Staff names with no known English spelling | leave in Japanese, most likely reading | Most likely Hepburn reading (D2, D3). The doubtful ones are in `docs/credits.md` |
