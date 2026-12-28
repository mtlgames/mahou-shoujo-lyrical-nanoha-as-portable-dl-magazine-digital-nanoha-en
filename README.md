# Magical Girl Lyrical Nanoha A's Portable: DL Magazine Digital Nanoha English translation

Unofficial English fan translation of **Magical Girl Lyrical Nanoha A's Portable: DL Magazine Digital Nanoha - Catalog
Binder** (PSP, Bandai Namco Games, 2010): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Menus, descriptions, system and save messages | Translated and reviewed, in-game testing next |
| Title screen, menus and help pages drawn as graphics | Redrawn (the logos stay Japanese), in-game testing next |
| Staff roll movie | Redrawn in English. Some staff names are [likely readings](docs/credits.md) |

Known issues: see [Issues](../../issues).

## What's here

| Path | What it is |
|---|---|
| `build.py` | Builds the English image from your dump. |
| `script/` | Original text and translation fields, and the staff roll (`credits.tsv`). [Text format and coverage](docs/re/text.md). |
| `gfx/`, `fonts/` | The redrawn images and the fonts they use. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python tools the build uses, and QA helpers. |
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
#   (140738560 bytes, SHA-1 69fb45264ead54c18139ac018aa557954a54f9bd; the build refuses any other dump, see rom.sha1)
python -X utf8 build.py                                # -> build/digital_nanoha_en.iso
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text belongs to its rights holders and is included only so
the translation can be checked against it. Magical Girl Lyrical Nanoha A's Portable is (c) NANOHA A's PROJECT, (c) 2010
NBGI; this project is not affiliated with them. Do not share patched images.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
