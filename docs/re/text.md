# Encoding, font, and the text outside the story scripts

## Encoding and font
- **verified (test)** All text is Shift-JIS. Archive 0/2 lists every character that has a glyph: 1,932 codes in lines of 16 with CR LF, then four spaces and FF. Every story character is in it.
- **verified** (rendered) Archive 0/1 is the font: a 4bpp image of 256x253 whose four bit planes are four 1bpp sheets. Cells are 12x11 pixels, 21 columns by 23 rows per plane. The table's order is plane, column, row.
- **verified** (code) `80019A7C(ctx, code)` searches the table at ctx+0x10140 and returns plane << 10 | column << 5 | row, or 0 when there is no glyph. 33 calls.
- Full-width digits and Latin letters exist, plus ○△◎‰♪ and similar. There are no half-width glyphs and no proportional drawing: English needs an engine change (phase 5).

## Battle scripts (archive group 14, 30 files)
- **verified** (read) The developers' own source as plain text: Shift-JIS with CR LF, tabs and comments. The game reads numbers and quoted strings from it.
- To translate: every string in double quotes. Lines look like `number speaker, expression, "text"`; unit names, attack names, retreat (撤退) and mission (作戦) lines are quoted too. New line inside a string: `__` (two underscores). After `trg prm action prm` comes the trigger table (numbers).
- No addresses, so strings can grow; the file's sector count is the limit until its index entry changes.
- **verified** (RAM) Talk lines are copied to blocks of 0x7E bytes: two bytes of face and speaker, then at most 124 bytes with the `||` (engine.md). Sizes for unit and attack names: not read yet, find them before phase 6.

## Text in the program (SLPS_022.46)
- Two ranges: **0x80010000-0x800168A0**, and short strings in 8-byte slots at **0x800CD4C8-0x800CD8D0** (gate names 疾風 生命 迫撃 鉄壁 幻惑 電光 百獣 氷雪 爆熱, 司令, 秘書, 移動, 行動, 通信, 待機, 会話, 体力, なし, 長, 員, 歩行, 浮遊). A sweep of the rest of the program found no other text.
- Shift-JIS; end mark `||` (some short ones end with 00), new line `__`.
- **verified** (search) Of 197 text runs with three or more Japanese characters in the first range, 196 have a pointer to their first byte; the other one is number data. Shorter strings exist in both ranges: extract by end mark and pointer, not by length.
- **Pointer formats** (verified by that search): u32 addresses in tables, and lui/addiu pairs in code.

| Pointer table | Entries | Text |
|---|---|---|
| 0x80012424 | 17 | Technique names, one record per character or line-up |
| 0x800134D4, 0x80013528 | 3, 3 | Turn menu (作戦目的…), end-of-phase prompt |
| 0x80013750, 0x8001384C, 0x80013948 | 5, 3, 3 | Help for battle commands |
| 0x800C1738 | 19 | Unit names, players then enemies (司令 and 秘書 in the short slots) |
| 0x800C1788 | 9 | Gate names |
| 0x800C17AC-0x800C1964 | 98 | Technique and item descriptions, 体力, なし |
| 0x800C47D8-0x800C48E0 | 67 | Action prompt, 昭和年月日, 会話, 移動, place names, speaker names |
| 0x800C4974, 0x800C49DC | 4, 8 | More speaker names |

- A technique record has eight cells of 20 bytes (10 characters, padded with full-width spaces), then four zero bytes; no `||`. The last filled cell is the weapon. Records 0-8 are the nine characters, 9-16 the Gate Robo line-ups. English names need wider cells or a pointer per name; the code that cuts the cells is not read yet.
- Save-file titles for the memory card (ゲートキーパーズ, システムブロック, ゲームデータ) are shown by the console's own card screen: Shift-JIS full-width there, no half-width letters.
- Not text: `BISLPS-02246GKSYS` / `GKGAME` (save names: changing them breaks saves), file names, debug strings.

## Text in other archive files
| File | Text |
|---|---|
| 0/9, 0/10 | Name-entry characters: rows of 5 with `||` and CR LF, FF at the end (kana; kanji) |
| 20/2 | Option mode: tables, then album and episode titles from 0x1228 to 0x1D50, 13 characters padded with full-width spaces, `||` CR LF |
| 0/7, 0/20 | Number tables with Japanese labels and comments. **guess**: the labels are never shown |

## Voice
**guess** (from the numbers rising line by line): `A9` in a story script plays voice clip n from `XA.XA`. The movies have sound but no Japanese subtitles, except MO01 (graphics-text.tsv); the spoken ones are due English subtitles.
