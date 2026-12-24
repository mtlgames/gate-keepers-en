# Encoding, font, and the text outside the story scripts

## Encoding and font
- **verified (test)** All text is Shift-JIS. Archive 0/2 lists every character that has a glyph: 1,932 codes in lines of 16 with CR LF, then four spaces and FF. Every story character is in it.
- **verified** (rendered) Archive 0/1 is the font: a 4bpp image of 256x253 whose four bit planes are four 1bpp sheets. Cells are 12x11 pixels, 21 columns by 23 rows per plane. The table's order is plane, column, row.
- **verified** (code) `80019A7C(ctx, code)` searches the table at ctx+0x10140 and returns plane << 10 | column << 5 | row, or 0 when there is no glyph. 33 calls.
- Full-width digits and Latin letters exist, plus ○△◎‰♪ and similar. There are no half-width glyphs and no proportional drawing; the English engine adds them: [font-engine.md](font-engine.md).

## Battle scripts (archive group 14, 30 files)
- **verified** (read) The developers' own source as plain text: Shift-JIS with CR LF, tabs and comments.
- **verified** (code) The loader (`800344CC`, `8003053C`) has two readers. A number (`800303E8`) starts at the next ASCII digit byte. A string (`80030148`, `800302CC`) starts behind the next `"` and is copied **two bytes at a time** until a pair starts with `"`: **a text of odd length runs past its quote**. Everything else (Japanese notes, full-width line numbers) is skipped.
- **verified (test)** Order in a file: numbers; attack names up to `"||"` (35 at most); the units, as many as the header says; talk lines `speaker, expression, "text"` until a speaker of 255 (155 at most). Talk, then retreat lines (撤退), then the objective (作戦), then the changed objective. Then the trigger table.
- No addresses, so strings can grow; the file's sector count is the limit until its index entry changes (`arc.pack` does that).

| String | Copied to | Room for text |
|---|---|---|
| Attack name | 0x62-byte records at work+0x60F26 | 20 bytes, no end mark (names are padded to 10 characters; one of 11 loses its last) |
| Unit name | 130-byte records, name at +6, numbers from +0x14 | 12 bytes, then `\|\|` |
| Talk, retreat, objective | first a table of 126 bytes a line, then a 0x7E-byte block with the text at +2 (engine.md) | 122 bytes with the surname filled in, then `\|\|` (the longest Japanese line has 118) |

- **verified** (code) Codes in talk: `__` new line, `$$` the player's surname (written out when the file is loaded, so a line keeps room for it; a speaker who is a boss, 12-17, or a member is skipped with the line when not on the map), `w0`-`w7` the battle counter n (halfword at work+0x61EFC + 2n) as a number (`800388E8`).
- **verified** (code) Speakers: 0-15 are the names at 0x800C1738; 16 地獄パンツァ, 17 幽霊少女, 18 ブラックマン, 53 結晶光子脳, 54 メガネ, 56 マリアンヌ, 68 影山零士 are strings of their own in `800388E8`.

## Text in the program (SLPS_022.46)
- Two ranges: **0x80010000-0x800168A0**, and short strings in 8-byte slots at **0x800CD4C8-0x800CD8D0** (gate names 疾風 生命 迫撃 鉄壁 幻惑 電光 百獣 氷雪 爆熱, 司令, 秘書, 移動, 行動, 通信, 待機, 会話, 体力, なし, 長, 員, 歩行, 浮遊). A sweep of the rest of the program found no other text.
- Shift-JIS; end mark `||` (some short ones end with 00), new line `__`.
- **verified** (search) Of 197 text runs with three or more Japanese characters in the first range, 196 have a pointer to their first byte; the other one is number data. Shorter strings exist in both ranges: extract by end mark and pointer, not by length. A string starts on a multiple of four; the bytes between its end and the next one can hold leftovers of the compiler.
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

- A technique record has eight cells of 20 bytes (10 characters, padded with full-width spaces), then four zero bytes; no `||`. The last filled cell is the weapon. Records 0-8 are the nine characters, 9-16 the Gate Robo line-ups. **verified** (code, marker build) `800373EC` takes the characters one by one; the English engine gives it the address of a name instead (`lookup_technique`). The status page shows six cells of a name, the technique list ten.
- Save-file titles for the memory card (ゲートキーパーズ, システムブロック, ゲームデータ) are shown by the console's own card screen: Shift-JIS full-width there, no half-width letters.
- Not text: `BISLPS-02246GKSYS` / `GKGAME` (save names: changing them breaks saves), file names, debug strings.

## Text in other archive files
| File | Text |
|---|---|
| 0/9, 0/10 | Name-entry characters: rows of 5 with `||` and CR LF, FF at the end (kana; kanji) |
| 20/2 | Option mode: tables (from 0xA6 the parts of the 8 songs, 50 halfwords each: x, width, first and last moment of the white that follows the singing; `sung_parts` in `gfx/option.py` fits them to the English), then from 0xD5C to the end five title tables, a CR LF between them: 3 disc messages (12 characters), 26 movies (13), 70 pictures (13), 9 names of the album's members (10; the song list is an image, 23/0), 29 chapters (13). Padded with full-width spaces, then `||` CR LF. **verified** (code) `80088534` copies exactly these lengths, so a longer title needs that code changed |
| 0/7, 0/20 | Number tables with the developers' notes. 0/20: **verified** (code) `80018624` turns it into number tables and frees it, the notes are never shown. 0/7: **guess**, the same kind of file |

## script/ (written by `tools/extract.py`, formats in `tools/gktext.py`)
- **verified (test, `tests/test_extract.py`)** 10,071 texts: story 7,074 messages and 131 choices; battles 360 attack names, 356 units, 1,336 talk, 270 retreat, 60 objectives; program 347; titles 137. Encoding `script/` again gives the original bytes, no `||` and no run of kana outside it is left, and every program string has a pointer or code that uses it.
- Not in `script/`: strings of blanks only; the name-entry grids 0/9 and 0/10 (phase 5 gives them Latin letters); the save names below; text drawn as graphics (graphics-text.tsv).
- `story_insert`, `battle_insert` and `option_insert` put texts back; `story_insert` writes every jump address again. The program has no insert yet (phase 5).

## Voice
What is only spoken (movies, partner endings) is in `voice/lines.json`: [voice.md](voice.md).
