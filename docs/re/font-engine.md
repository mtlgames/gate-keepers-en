# English text engine

Source: `asm/text.asm` (engine and program patches), `tools/entext.py` (encoder), `tools/engine.py` (assembles and installs), `tools/insert.py` (puts the texts in), `fonts/gk_letters.txt` (letters). Boxes and limits: `docs/boxes.tsv`, checked by `tools/boxcheck.py`. State: everything below is **verified** in the marker build unless marked.

## How it draws
- The game turns every two bytes of text into a 12x11 glyph with `80019A7C(ctx, code)` and shows it as a sprite; 33 calls. That routine now jumps to `lookup`, which reads ASCII, draws proportional letters into a line of pixels and hands out the line in cells of 12 pixels. Callers, sprites and their number stay as they were: **a box of n Japanese characters is a line of 12 n pixels**, 14-17 letters for six cells.
- The routine only gets the two bytes, not their address, so the table `sites` gives for each return address the register that points at the string. A return address that is missing there gets blank cells: a new call needs a row.
- Four lines are followed at a time (`states`). Drawing a pair forgets any older line that stopped at the same address: a second text in the same buffer once continued the first one's pixels (choice boxes showed "10(0294"). For the same reason the pair right behind a story code always starts a line, and a line's end is the address of the code that ended it: one byte more, and a second line that began where the last text's first line had ended lost its first pair.
- Cells drawn at run time live in font rows 15-22: 672 slots in four bit planes, found again by a hash of their pixels, sent to VRAM with `LoadImage`. A slot used within the last 450 lookups is not replaced. **The game asks for a label once and then shows it while any number of texts pass** (ACTION menu, name plates, sortie prompt, unit window), so every label's call site is pinned (`F_PIN` in the table `sites`): its cells stay until the mode changes. A new cell takes a free or old text slot, else the oldest text of at least 200 lookups (`KEEP_TEXT`), and only then the oldest label. Measured with `tools/debug/pins.lua`: at most 92 pinned in 40 rounds of a story, 239 in battle menus, 290 after paging the choice of members, no label ever taken. A new call site that draws a label needs the flag; `tools/debug/textcalls.lua` shows who asks how often. The date box of the story is looked up once too and stays for hundreds of messages: `keep_cells` marks its eleven cells as just used in every frame (without it the box turned to garbage in long scenes; `tools/debug/datebox.py` checks it). Rows 0-14 keep the Japanese characters that names can hold, signs and kana.
- All text sprites were 11 pixels wide and are 12 now (17 places, `wide`); `tools/debug/sizes.py` lists the code that sets text sprite sizes.
- Typing speed is a pair in four frames, as in the original.

## Bytes
| Byte | Meaning |
|---|---|
| 00 | end |
| 01 | padding: end of what is drawn |
| 02-05 nn | a text of the list `long_texts`, for a field whose bytes are too few. nn is 20-7E without `"`, `_` and `\|`, which the game looks for |
| 06 nn | move on nn pixels (centred attack names, gaps in dates); nn is never one of those bytes, 0A or 0D |
| 07 | mark at a name: a space where the marks of given name and surname meet, else nothing |
| 08-1F without 0A, 0D | a pair or triple of letters (`PAIRS`), used only when a line would need too many bytes |
| 20-7E | a letter; `"` is stored as 60. Signs stand on keys the text never has: ○ #, ♪ @, △ [, □ ], × \, ♥ ^, ° { |
| 7F | filler without width, to make a number of bytes even |

Control codes of the game stay pairs of their own (`[nl]`, `[given]`, `[family]`, `[w0]`-`[w7]`). A battle counter is part of the line now, not a row of digits.

## Texts written by the engine
- **Story date:** `story_date` writes "Apr 21, 1969" into the five cells of 昭和年月日 and hides the digit sprites. Year = Shōwa + 1925. The gaps are 2 pixels in March and May, else 3: the widest date of the scripts, "May 30, 1969", is exactly 60.
- **Birthday on the status page:** `status_date`, the same routine in six cells; an unknown one shows the year only.
- **Name:** given name first (D1), stored as `given 07 | 07 surname`, each filled to whole pairs, at most five letters a part; ctx+0x11084 = pairs of the given name. Story code B2 = `[given]`, B3 = `[family]`, battle `$$` = `[family]`. `store_name` writes it after the name screen, `copy_default_name` for a new game. The name screen shows one letter a cell (`F_SINGLE`); it has two pages, A-Z and a-z (the page of kanji by reading is cut off), and five letters for each part (the original: six for both). A save of the Japanese game shows its name as it is stored, surname first; the font keeps the characters of 浮矢瞬 and all the old name screen offered.
- **Memory card titles** stay full-width Shift-JIS because the console's own screen shows them: nine characters, then up to 21 (two of the 32 are the file number).

## Memory
- The heap started at 0x800EB180. Now: buffers (17,352 bytes, cleared by `init`), then the payload at 0x800EF548 (moved strings, engine, letters, long texts), then the heap. The payload travels in archive file 0/2 in front of the character table, 0 bytes of the program file are added.
- Room: at the load peak of the original 39,552 bytes stayed free. Payload + table: 14.0 KB in English, 19.1 KB in the marker build. `warp.lua` `HEAP=1` logs the lowest byte ever allocated: 0x800F4400 with the heap from 0x800F2270 in the marker build, so 8,592 bytes were never used in any scene of both discs. Scripts lie in the heap too: longer ones take from that room (the marker's are as long as the boxes allow). **verified (in game)** the finished English with subtitles: heap from 0x800F1CD0, lowest byte 0x800F4C00 (battle 25, the same as in the original), so 12,080 bytes were never used in any scene. `tests/test_engine.py` keeps 4 KB of that for the players' build, 2 KB for the marker build, whose scripts take more. After more code, letters or long texts: `scenes.py --build --var HEAP=1`.
- Program strings that need more room than the Japanese stand in the payload; `insert.Moved` changes their pointers and `lui`/`addiu` pairs (`ptr` and `code` in `script/program.json`), and `check_references` reads them all back.

## Still six cells (72 pixels)
Speakers, places, commands, unit names and techniques. The story's sprites for them stand between others without a gap, so more cells mean moving those work areas. Measured with likely English names: 16 of 17 characters fit ("Machine General" is 78, "Kaiser Kikai" fits), and so do most places and techniques; the others need another wording, not an abbreviation (D13).
