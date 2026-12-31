# Playtester brief - Magical Girl Lyrical Nanoha A's Portable: DL Magazine Digital Nanoha

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test), a session dir of your own, and a goal ("play through all disc menus and dialogs"). Optional:
  `--sav` (a stage save; preferred, it survives rebuilds) or `--state` to start near the scene. A savestate from an
  older build can show stale or garbled text: when the first screens of a `--state` start look wrong, say so
  instead of filing them.
- Turn budget (default 80 calls). Stop at the goal or the budget, whichever comes first.
- Genre notes from this file's last section, and `glossary.md` for names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 tools/skill.py play.py SESSION --rom ROM --wait 360          # once: cold boot, step 0000
python -X utf8 tools/skill.py play.py SESSION circle                        # press Circle, wait 60 frames
python -X utf8 tools/skill.py play.py SESSION down down circle --gap 20     # move down twice and confirm
python -X utf8 tools/skill.py play.py SESSION --wait 180                    # wait 3 seconds
python -X utf8 tools/skill.py play.py SESSION --back 2                      # undo 2 steps (wrong choice, stuck)
```
Each call prints one PNG path. Read that PNG, then decide the next press. Never read a PNG in the same batch of tool
calls as the command that makes it.
- PSP buttons: `cross`, `circle`, `square`, `triangle`, `ltrigger`, `rtrigger`, `start`, `select`, `up`, `down`,
  `left`, `right`, `aup`, `adown`, `aleft`, `aright`.
- One to four presses per call. Batch presses only on a screen you understand (the 3rd item in a known menu); on a
  new screen, press once and look.
- `--back` then a replay reuses the step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try `cross`, `start`, then `--back` and take another
  path. Note it in the report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen in Catalog Binder UMD text or redrawn graphics (see standing non-bugs below); garbage or
  missing glyphs; text clipped by or spilling out of its box; a line cut mid-word, a page ending mid-sentence, an
  empty box where text belongs.
- English that reads wrong: typos, a name that differs from `glossary.md`, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Genre notes (Digital Nanoha - Catalog Binder)
- **Controls:**
  - `circle` confirms; `cross` goes back / cancels.
  - On the first boot (empty Memory Stick), a save-creation prompt appears: `circle` creates save data (Yes),
    `cross` skips it (No).
  - Title screen: `start` or `circle` enters the Main Menu.
  - Main Menu: `up` / `down` (`▲Previous` / `▼Next`) switches between the 5 modes, `circle` selects:
    1. **Nanoha Vinette** (Digital Figure Clock)
    2. **Bind Breaker** (Dress-Up Brick Breaker)
    3. **Digi-Nano Movies** (Bonus Footage)
    4. **Lyrical☆Themes** (Custom Themes)
    5. **Staff Roll** (96-second credits movie; press `cross` to exit back to Main Menu)
  - Inside **Nanoha Vinette Clock** (when magazine addon data is installed):
    - Clock Title (`Start` / `Controls` / `Exit`): `up`/`down` moves, `circle` confirms.
    - Controls page: `circle` (`○ Back`) returns to Clock Title.
    - Start opens **Clock Settings** (`right` enters multi-column fields like `Birthday`, `Alarm`, `Alarm Pattern` where `up`/`down` changes values and `left`/`right` switches columns; on single-value rows `left`/`right` toggles directly; `rtrigger`/`ltrigger` switches tabs between Clock Settings and Vinette Settings; `cross` (`× Finish`) opens `Are these settings OK?` Yes/No).
    - In **Vinette Settings**, `circle` opens Details (`cross` backs out to the tab); confirming starts the live 3D Clock (`triangle` toggles the top-left clock bar, holding `cross*60` exits to Clock Title).
  - Inside **Bind Breaker** (when magazine addon data is installed):
    - First shows a prompt to hold the PSP vertically and press `ltrigger` or `circle`.
    - Title screen (`START` / `HELP` / `EXIT`): Note that Bind Breaker renders rotated 90° counterclockwise (sideways
      in raw 480×272 shots). On the title menu `left`/`right` moves visually down/up, `ltrigger` or `circle` confirms, `cross` cancels.
    - `HELP` shows 2 pages (`blockhelp1`, `blockhelp2`; `ltrigger` advances); `START` opens Character Select (`down` cycles the 7 characters, `ltrigger` enters Stage Select) -> gameplay (`start` pauses).
  - Inside **Movies** and **Custom Themes** (with addon data): browse entries (`up`/`down`), open/install (`circle`),
    cancel/exit (`cross`).
- **Standing non-bugs (do not report as bugs):**
  - Original Japanese logos kept per owner decision (D5/D9): `DLマガジン デジタルなのは`, `なのヴィネ` /
    `デジタルフィギュアクロック`, `バインドブレイカー` / `着せ替えブロック崩し`.
  - Downloaded magazine addon data (when addons are installed on the Memory Stick) is separate from the Catalog Binder
    UMD and remains Japanese: character/room/outfit/event names in Vinette Settings, movie captions in Movies, theme
    names/descriptions in Custom Themes, the prepended theme name (e.g. `『雪のランデブー』`) in install/overwrite
    prompts, and the `・` dot joining two Japanese addon names. All surrounding Catalog Binder UI headings, labels,
    guides, and system messages must be clean English.
  - `"BUDDIST FESTIVAL"` on a holiday banner is the original game's own English art.
  - `Press the button` appears beside a drawn Circle button icon, so "the button" is intentional.
  - Bind Breaker screens appear rotated 90° sideways in raw 480×272 screenshots because the minigame is played holding
    the PSP vertically.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.ppst`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading).
### Notes
Controls and screens learned (which button confirms, how to navigate), for the next playtester.
