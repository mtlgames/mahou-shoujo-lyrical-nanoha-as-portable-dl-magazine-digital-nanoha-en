# Magical Girl Lyrical Nanoha A's Portable: DL Magazine Digital Nanoha English translation

Unofficial English fan translation of **Magical Girl Lyrical Nanoha A's Portable: DL Magazine Digital Nanoha - Catalog
Binder** (PSP, NAMCO BANDAI Games Inc., 2010, `NPJH-00031`): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own unmodified dump of the Japanese game. Do not share pre-patched ISOs.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

| ![Title screen](docs/screenshots/01-title.png) | ![Main menu](docs/screenshots/02-menu.png) |
|---|---|
| ![Clock settings](docs/screenshots/03-clock-settings.png) | ![Controls](docs/screenshots/04-controls.png) |

## Translation status

| Part | Status |
|---|---|
| Menus, descriptions, settings, system and save messages | Translated, reviewed and verified in-game (196 strings; `・` joining downloaded Japanese addon names stays) |
| Title copyright, menus, controls, help pages, character names and XMB pictures | Redrawn in English and verified in-game (original Japanese logos stay) |
| Staff roll movie (`staff.pmf`, 19 cards) | Redrawn in English and verified in-game; some staff names are [likely readings](docs/credits.md) |
| Separately distributed magazine addons (7 PlayStation Store issues, optional) | Text (281 strings) and XMB `PARAM.pbp` pictures (21 PNGs) translated, reviewed, verified in PPSSPP and packaged as per-file xdelta3 patches in `Digital_Nanoha_Addons_EN_v1.0.zip`; the 22 movies and voice clips stay Japanese |

## Playing notes and known issues

- **Tested in PPSSPP only:** verified in PPSSPP (v2.0.2 and headless qa-4) with clean hardware settings (`~PSP`-signed
  `EBOOT.BIN`, no texture packs or cheats). Not yet tested on real PSP or PS Vita (Adrenaline) hardware.
- **Cold boot only:** always cold-boot the patched ISO; do not load savestates created on the unpatched Japanese image.
- **Downloaded magazine addons (optional):** the 7 separately sold PlayStation Store magazine issues (`NPJH00027`,
  `NPJH00032`–`NPJH00037`) are optional and have their own per-file xdelta3 patches (`Digital_Nanoha_Addons_EN_v1.0.zip`,
  built via `tools/addons.py patch`) covering all 281 player-facing strings (Vinette character/room/outfit/event names,
  movie captions, custom theme titles/descriptions, XMB titles) and all 21 `PARAM.pbp` images (`ICON0`/`PIC0`/`PIC1`).
  Players need their own copies of the issues, and the issue patches target already-decrypted files matching the hashes
  listed in the addon README (and `addons.sha1`). The 22 voiced PMF movies and voice clips stay Japanese, and real PSP
  or PS Vita hardware has not been tested.
- **Original art and sister-game metadata:** original Japanese logos stay as artwork; `"BUDDIST FESTIVAL"` on the
  holiday banner is the original game's own English graphic; append-data save strings for *The Battle of Aces*
  (`ULJS00241`) are translated in the table but unreachable without that game.
- See [Issues](../../issues) for any open bug reports.

## Supported base ISO

An unmodified Japanese UMD dump (`NPJH-00031`, v1.01) is required (`rom.sha1` enforces the SHA-1):

- File: `Mahou Shoujo Lyrical Nanoha As Portable - DL Magazine Digital Nanoha (Japan).iso`
- Size: `140,738,560` bytes
- CRC32: `76DE01CE`
- MD5: `4bc1d9e0828857578bb9b9675ef71e4a`
- SHA-1: `69fb45264ead54c18139ac018aa557954a54f9bd`

## What's here

| Path | What it is |
|---|---|
| `build.py` | Builds the English image from your dump. |
| `script/` | Original text and translation fields, and the staff roll (`credits.tsv`). [Text format and coverage](docs/re/text.md). |
| `fonts/` | Fonts used for redrawn graphics and credits (`tools/gfx.py` and `tools/addons_gfx.py` generate images into gitignored `build/`). |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python tools the build uses, release packaging (`tools/release.py`), and QA helpers. |
| `tests/` | unittest suite (tests that need the dump skip when it is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched image

Needs Python 3.12+ with Pillow, NumPy, OpenCV (`opencv-python`) and `pyeboot`, ffmpeg with libx264 on the PATH, your
own dump of the Japanese game, and the matching [plain program](docs/re/program.md) in `work/re/EBOOT.ELF`. The first
build encodes the staff roll movie, which takes several minutes and about 3 GB of free disk space.

```sh
git clone https://github.com/mtlgames/mahou-shoujo-lyrical-nanoha-as-portable-dl-magazine-digital-nanoha-en
cd mahou-shoujo-lyrical-nanoha-as-portable-dl-magazine-digital-nanoha-en
# copy your dump to: "rom/Mahou Shoujo Lyrical Nanoha As Portable - DL Magazine Digital Nanoha (Japan).iso"
#   (140,738,560 bytes, CRC32 76DE01CE, SHA-1 69fb45264ead54c18139ac018aa557954a54f9bd; see rom.sha1)
python -X utf8 build.py                                # -> build/digital_nanoha_en.iso
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. Fonts used for redrawn graphics and credits are under SIL OFL 1.1
([docs/fonts.md](docs/fonts.md)). The original Japanese text belongs to its rights holders and is included only so the
translation can be checked against it. Magical Girl Lyrical Nanoha A's Portable is (c) NANOHA A's PROJECT, (c) 2010
NBGI; this project is unofficial and not affiliated with them. Do not share pre-patched images.

The translation was made with extensive AI assistance (Claude by Anthropic and Gemini by Google). Corrections are very
welcome.
