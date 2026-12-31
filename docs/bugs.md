# Bugs

Tick `- [x] (fixed in <build>)` once re-checked from the cited state.

## 2026-12-31 playtest - digital_nanoha_en.iso sha1 ec9e16b00da4

Two full turn-by-turn agent playtest sessions ran on the release candidate (`build/digital_nanoha_en.iso`, 142,682,112 bytes, sha1 `ec9e16b00da40df0ebbb4b41e8694736c822687b`):

1. **Disc-only session (`work/playtest/rc_disc`, 35 steps, `0000`–`0035`):** cold boot with empty Memory Stick -> create 352 KB save data (`Yes`) -> boot logos -> Title screen -> Main Menu (all 5 modes: Nanoha Vinette, Bind Breaker, Digi-Nano Movies, Lyrical☆Themes, Staff Roll) -> disc-only no-magazine-data dialogs for all 4 data-dependent modes -> Bind Breaker vertical prompt, Title, Help 1/2 & 2/2, and exit save prompts (`Yes` and `No`) -> Staff Roll (5 credit cards inspected, skipped back with `cross`).
2. **Addon-enabled session (`work/playtest/rc_addons`, 53 steps, `0000`–`0053`):** cold boot with all 7 magazine addons installed (`NPJH00027`, `NPJH00032`–`NPJH00037`) -> decline save creation (`No`) -> Title -> Main Menu -> Nanoha Vinette Clock (Title, Controls `vine_help`, Clock Settings across all rows including `Alarm Pattern` `Monday-Saturday`/`Sundays/Holidays` + `Voice 1`/`Voice 2`/`Effect`, `Snooze`/`Time Signal`/`Backlight`, Vinette Settings + Details + `Custom` mode, `Are these settings OK?`, live 3D Clock, exit) -> Bind Breaker (vertical prompt, Title, Help 1/2 & 2/2, Character Select cycling `Nanoha`/`Fate`/`Hayate`, Stage Select, exit save prompt) -> Movies (`1/22`..`2/22`, guide bar) -> Custom Themes (`1/7`, install confirmation dialog for `『雪のランデブー』`, cancel/exit).

No bugs found (0 issues reported).
