# Magical Girl Lyrical Nanoha A's Portable: DL Magazine Digital Nanoha English translation (v{VERSION})

Unofficial English fan translation of **Magical Girl Lyrical Nanoha A's Portable: DL Magazine Digital Nanoha - Catalog
Binder** (PSP, NAMCO BANDAI Games Inc., 2010, `NPJH-00031`).

This archive contains only an xdelta3 patch and this README. It holds no game data; you must supply your own unmodified
dump of the Japanese UMD image. Do not share pre-patched ISOs.

## Translation status

| Part | Status |
|---|---|
| Menus, descriptions, settings, system and save messages | 100% English (196 strings; `・` joining downloaded Japanese addon names stays) |
| Title copyright, menus, controls, help pages, character names and XMB pictures | Redrawn in English (original Japanese logos stay) |
| Staff roll movie (`staff.pmf`, 19 cards) | Redrawn in English; some staff names are likely Hepburn readings (see `docs/credits.md` in the repo) |
| Separately sold magazine issues (7 optional PlayStation Store addons) | Covered by their own optional patch archive (`Digital_Nanoha_Addons_EN_v1.0.zip`: all 281 strings and 21 `PARAM.pbp` images); the 22 movies and voice clips stay Japanese |

## How to patch

Use **xdelta3** (or Delta Patcher / xdelta UI) against an unmodified Japanese UMD dump:

```sh
xdelta3 -d -s "Mahou Shoujo Lyrical Nanoha As Portable - DL Magazine Digital Nanoha (Japan).iso" Digital_Nanoha_EN_v{VERSION}.xdelta digital_nanoha_en.iso
```

### Supported base ISO (unmodified Japanese dump)

- `{BASE}`
- MD5: `4bc1d9e0828857578bb9b9675ef71e4a`
- Disc ID: `NPJH-00031` (v1.01)

### Expected patched ISO

- `{PATCHED}`

## Playing notes

- **Cold boot only:** always cold-boot the patched ISO. Do not load savestates created on the unpatched Japanese image
  (savestates hold old code and VRAM).
- **Controls:** Circle confirms and Cross goes back. On the first boot with no save data, Circle creates save data and
  Cross skips it.
- **Tested in PPSSPP only:** verified in PPSSPP (v2.0.2 / headless qa-4) with clean hardware settings (`~PSP`-signed
  `EBOOT.BIN`, no texture packs or cheats). Not yet tested on real PSP or PS Vita (Adrenaline) hardware.

## Known issues

- The 7 separately sold magazine issues (`NPJH00027`, `NPJH00032`–`NPJH00037`) are optional and have their own
  per-file xdelta3 patches in `Digital_Nanoha_Addons_EN_v1.0.zip` (covering Vinette character/room/outfit/event names,
  movie captions, custom theme titles/descriptions, and `PARAM.pbp` titles and pictures). You need your own copies of
  the issues, and those patches apply to already-decrypted files matching the hashes in that zip's README. Without the
  issue patches, installed issues remain in Japanese while all Catalog Binder menus, guides and prompts around them are
  in English. The 22 movies and voice clips stay Japanese.
- Original Japanese logos (`DLマガジン デジタルなのは`, `なのヴィネ`, `バインドブレイカー`) are kept as artwork, and
  `"BUDDIST FESTIVAL"` on the holiday banner is the original game's own English graphic.
- Some staff names in the English staff roll movie are likely Hepburn readings where no official English credit was
  found.
- Append-data save metadata for the sister game (*The Battle of Aces*, `ULJS00241`) is translated in the text table,
  though unreachable without that game.

## Credits and licence

- Source repo and issue tracker:
  `https://github.com/mtlgames/mahou-shoujo-lyrical-nanoha-as-portable-dl-magazine-digital-nanoha-en`
- Fonts used for redrawn graphics and credits (SIL OFL 1.1): Nunito, Mystery Quest, Patrick Hand.
- Tools and English translation: MIT. Magical Girl Lyrical Nanoha A's Portable is (c) NANOHA A's PROJECT, (c) 2010
  NBGI; this project is unofficial and not affiliated with the rights holders.
- Made with extensive AI assistance (Claude by Anthropic and Gemini by Google). Bug reports and name-reading
  corrections are welcome on GitHub Issues.
