# Glossary - DL Magazine Digital Nanoha

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.

## Rulings (the owner's; options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (Nanoha-chan). Name order: Western (Nanoha Takamachi).
- Romanisation source: official English names, else an earlier fan patch, else Hepburn without macrons.
- Credits: English.
- Abbreviations: full names and terms everywhere, prefer engine changes over shortening.

## Style rules
- Punctuation map: 「」 -> "..." round a game title, nothing round Nanoha or Digital Nanoha; 『』 -> nothing (the menu
  names stand alone in their own field); ・・・ -> ..., ！？ -> !?, ＿ and _ are the game's own break codes
  (docs/re/text.md). ☆ ♪ ™ ® © stay.
- Menu descriptions: lively magazine copy, short sentences, contractions welcome.
- System, save and install messages: plain, complete sentences in the tone of a PSP system message. The last line of a
  question asks a question ("Do you want to ...?").
- Labels in title case (Alarm Volume). Button guides are one word.
- Bind Breaker help pages: Nanoha explains the rules in a friendly voice (だよ, よ), so contractions and "you".

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 高町なのは / なのは | Nanoha Takamachi / Nanoha | | | |
| フェイト・テスタロッサ / フェイト | Fate Testarossa / Fate | | | Feito |
| 八神はやて / はやて | Hayate Yagami / Hayate | | | |
| シグナム | Signum | | | Signam |
| ヴィータ | Vita | | | Vīta, Veeta |
| シャマル | Shamal | | | Shamaru |
| リインフォース | Reinforce | | | Rein Force |
| クロノ・ハラオウン | Chrono Harlaown | | | Kurono, Haraoun |
| ザフィーラ | Zafira | | | Zafīra |
| レイジングハート | Raising Heart | | Nanoha's Device | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 魔法少女リリカルなのは | Magical Girl Lyrical Nanoha | | the series | |
| デジタルなのは | Digital Nanoha | | the magazine | |
| カタログバインダー | Catalog Binder | | this disc | Catalogue |
| マガジンデータ | magazine data | | the issues sold as downloads | |
| 準備号 | Preview | 27 bytes | "Digital Nanoha: Preview", the free issue before Issue 1 | |
| 第一号 | Issue 1 | 27 bytes | | |
| 第二号 | Issue 2 | 27 bytes | | |
| 第三号 | Issue 3 | 27 bytes | | |
| 第四号 | Issue 4 | 27 bytes | | |
| 第五号 | Issue 5 | 27 bytes | | |
| 第六号 | Issue 6 | 27 bytes | | |
| バリアジャケット | Barrier Jacket | | Nanoha/Fate combat outfit | |
| 騎士甲冑 | Knight Armor | | Wolkenritter combat outfit | |
| ヴォルケンリッター | Wolkenritter | | Hayate's knights | |
| ウィッチクラフト | Witch Craft | | developer (`credits.tsv`: Witch Craft Co., Ltd.) | |
| 電撃ONLINE | Dengeki Online | | gaming website | |
| アペンドデータ | append data | | read by The Battle of Aces | |
| なのヴィネ | Nanoha Vinette | | logo subtitle: NANOHA VINETTE CLOCK | Vignette |
| ヴィネット | Vinette | | the game's own spelling on its art | Vignette |
| デジタルフィギュアクロック | Digital Figure Clock | | | |
| バインドブレイカー | Bind Breaker | | the game's own art | |
| 着せ替えブロック崩し | Dress-Up Brick Breaker | | ブロック崩し = brick breaker, the English name of the genre | Block Breaker |
| バインド | bind / Bind | | the restraining spell | |
| デジなの動画 | Digi-Nano Movies | | デジなの is the original's own short form | |
| リリカル☆テーマ | Lyrical☆Themes | | | |
| カスタムテーマ | custom theme | | PSP system term | |
| スタッフロール | Staff Roll | | | |
| 時報 | time signal / Time Signal / tell the time | | a voice clip that tells the time | Chime |
| スヌーズ | snooze | | | |
| セーブデータ | save data | | PSP system term, no plural | |
| メモリースティック™ | Memory Stick™ | | trademark sign as in the Japanese | |
| 記録メディア | storage media | | | recording media |
| 空き容量 | free space / more is needed | | | |
| システムデータ | system data | | | |

## Decisions from earlier batches
- The date and time units 月 日 時 分 are "/", blank, ":" and blank, so the clock settings read "01 / 01" and "00 : 00".
  The label says "Birthday (M/D)".
- 前の項目 / 次の項目 = Previous / Next, 決定する = Select, 戻る = Back, 詳細設定 = Details, 設定終了 = Finish,
  音量確認 = Listen (plays the alarm at the chosen volume).
- Alarm pattern options: 平日(月～土) = Monday-Saturday, 休日(日、祝祭日) = Sundays/Holidays,
  ボイス１ / ボイス２ / SE = Voice 1 / Voice 2 / Effect (Alarm Pattern row patched in-place to scale 0.78, voice at x392; D14, D15).
