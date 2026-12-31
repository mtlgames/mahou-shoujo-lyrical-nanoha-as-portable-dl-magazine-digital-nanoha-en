# Magical Girl Lyrical Nanoha A's Portable: DL Magazine Digital Nanoha — Magazine Issues English Patch (v{VERSION})

Unofficial English fan translation patch for the **7 downloadable magazine issues** (*Preview* and *Issues 1–6*:
`NPJH00027`, `NPJH00032`–`NPJH00037`) of **Magical Girl Lyrical Nanoha A's Portable: DL Magazine Digital Nanoha**
(PSP, NAMCO BANDAI Games Inc., 2010).

This archive contains only xdelta3 patches (3 per issue: `DLRESOURCE.edat.xdelta`, `MAP.edat.xdelta`, and
`PARAM.pbp.xdelta`) and this README. It holds no game data; **you must supply your own copies of the seven magazine
issues**. Do not share pre-patched files or game archives.

## Important notes

- **Decrypted files required:** these patches target the already-decrypted addon files (`DLRESOURCE.edat`, `MAP.edat`,
  and `PARAM.pbp`) matching the exact sizes and hashes listed below (as extracted directly from the decrypted issue
  archives). Encrypted NPDRM `.edat` files will not match.
- **Pair with the Catalog Binder UMD patch:** use these patched issues alongside the English-patched *Catalog Binder*
  ISO (`NPJH-00031`).
- **Tested in PPSSPP only:** verified in PPSSPP (headless qa-4 / v2.0.2). **Not tested on a real PSP or PS Vita
  (Adrenaline) hardware.**

## What is translated

| Part | Status |
|---|---|
| Vinette Settings names (`clothes.csv`, 28 strings) | 100% English (characters, rooms, main and special outfits across all 7 issues) |
| Vinette Settings & holiday event titles (`event.csv`, 210 strings) | 100% English (`Scene.csv` internal choreography keywords untouched) |
| Custom Themes list (`text.ptf`, 14 strings) | 100% English (all 7 theme titles and multi-line descriptions) |
| Movies list captions (`text.txt`, 22 strings) | 100% English (all 22 movie titles and captions) |
| XMB issue titles & artwork (`PARAM.pbp`, 7 issues) | 100% English `TITLE` in `PARAM.SFO` and redrawn `ICON0.PNG`, `PIC0.PNG`, and `PIC1.PNG` (original Japanese magazine logo stays as artwork) |
| Movies (`MOVIE*.edat`, 22 videos) and voice clips (`.ahx`) | Unchanged (remain Japanese; no subtitles) |

## How to patch and install

Use **xdelta3** (or Delta Patcher / xdelta UI) on each issue's three files (`DLRESOURCE.edat`, `MAP.edat`, `PARAM.pbp`)
and leave `MOVIE*.edat` unchanged.

Example for Preview (`NPJH00027`):

```sh
xdelta3 -d -s NPJH00027/DLRESOURCE.edat NPJH00027/DLRESOURCE.edat.xdelta out/NPJH00027/DLRESOURCE.edat
xdelta3 -d -s NPJH00027/MAP.edat        NPJH00027/MAP.edat.xdelta        out/NPJH00027/MAP.edat
xdelta3 -d -s NPJH00027/PARAM.pbp       NPJH00027/PARAM.pbp.xdelta       out/NPJH00027/PARAM.pbp
```

Repeat for `NPJH00032` through `NPJH00037` (or load each `.xdelta` in Delta Patcher against its matching original file).

To install in PPSSPP (or on a Memory Stick):
1. Copy the untouched `MOVIE*.edat` files alongside the 3 patched files inside each issue folder (`NPJH00027`,
   `NPJH00032`–`NPJH00037`).
2. Place those folders in `PSP/GAME/` on your Memory Stick (e.g. `memstick/PSP/GAME/NPJH00027/`).
3. Cold-boot the English-patched *Catalog Binder* ISO (do not load old savestates).

## Supported source files and expected patched hashes

{HASH_TABLE}

## Credits and licence

- Source repo and issue tracker:
  `https://github.com/mtlgames/mahou-shoujo-lyrical-nanoha-as-portable-dl-magazine-digital-nanoha-en`
- Font used for redrawn XMB images (SIL OFL 1.1): Nunito.
- Tools and English translation: MIT. Magical Girl Lyrical Nanoha A's Portable is (c) NANOHA A's PROJECT, (c) 2010
  NBGI; this project is unofficial and not affiliated with the rights holders.
- Made with extensive AI assistance (Claude by Anthropic and Gemini by Google).
