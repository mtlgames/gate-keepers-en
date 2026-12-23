# Discs, file index, compression, free space

Tools: `tools/arc.py` (index, unpack), `tools/lzss.py`, `tools/disall.py` (disassembly of the program).
`tests/test_recon.py` proves the lines marked **verified (test)** again on every check.

## Discs
- **verified (test)** Both discs hold the same program and the same `MAIN.TIM`: one patched program and one rebuilt archive serve both.
- **verified** (ISO directory) Disc 1: `MAIN.TIM` LBA 0x17 (18,418 sectors), `OPT_XA.XA`, `XA.XA` 0x4CC9, `SLPS_022.46` 0x19C8A, `MO01-06`, `MO14-20`, `MO00`. Disc 2: `XA.XA` (its own), `03.XA`, `END.XA`, `SLPS_022.47` 0x1581E, `MO21-32`, `MO00`. `MAIN.TIM`, `OPT_XA.XA`, `MO00.STR` are the same bytes on both.
- **verified** Program: 780,288 bytes with a 0x800 header, loads at 0x80010000, entry 0x8009C350. File offset = address - 0x80010000 + 0x800.
- **verified** (strings at 0x80015894) Movies and XA files are opened by name (`\MO01.STR;1`). Only `MAIN.TIM` files are addressed by disc time.

## File index
- **verified (test)** `8001AF50(group, index)` loads a file. `8001ADA0` picks the group's table through the jump table at 0x800127F0 (42 groups, 22 used). An entry is 4 bytes: BCD minute, second, frame, then the sector count. LBA = time - 150 frames. 851 files.
- Tables lie at 0x800C1968-0x800C26F0. A file is at most 255 sectors (one count byte).
- **verified** (code) The buffer is allocated as sectors * 2048 (`80019C80` malloc, `80019C60` free), so a longer file needs only its entry changed, and heap room. `8001B198` resets the loader; byte ctx+0x1013E is 2 when the load is done.
- Files keep their sector: moving one means writing a new BCD time. If `MAIN.TIM` keeps its size, no other file on the disc moves.
- **verified (test)** Every file is its data, one FF, then zeros to the end of its last sector. 42 of the 795 different files have more than one entry (groups 10 and 11 among them): change one, change all.

## Rebuild
- **verified (test, `tests/test_identity.py`)** `build.py` with every archive file taken out and put back gives both dumps byte for byte. Path: `arc.pack` (files into `MAIN.TIM`, new index entries for longer ones) > `disc.pack` (mkpsxiso with `MAIN.TIM` and the program replaced; refuses a file that changes size).
- **verified (test, `tests/test_archive.py`)** Longer files go into the 259 filler sectors and into the old places of the other files that moved, the largest first, each into the smallest hole it fits. The marker build moves 37 files that need 384 sectors; with their old places there is room for 576, so 192 are left for redrawn graphics and longer text.
- `disc.pack(n, {name: bytes})` also takes movies (`MO01.STR`, 2336 bytes a sector), for subtitles. Each run packs from a folder of its own, so two builds can run side by side.

| Group | Files | Content |
|---|---|---|
| 0 | 21 | System: 0 logo, 1 font, 2 character table, 3 title messages, 4 battle UI, 5-6 sprites, 7 camera script, 8 name-entry UI, 9-10 name-entry characters (kana, kanji), 11 file select UI, 12 save messages, 13 ADJUST, 14 faces, 15 chapter titles, 16 data, 17-18 company logos, 19 disclaimer, 20 effect table |
| 1, 2, 33 | 32, 24, 9 | Music (`hDS`), sound banks (VAB) |
| 10 | 63 | Battle maps: odd = 256x256 8bpp texture with 8 palettes, even = geometry; 58-62 fire and crowd |
| 11, 12, 13 | 75, 57, 68 | Battle sprites, battle faces, small data |
| 14 | 30 | Battle scripts, plain text (text.md) |
| 15 | 30 | Chapter title cards (graphics.md) |
| 20, 23-26 | 4, 2, 68, 8, 9 | Option mode: menu, songs, album pictures, lyrics, character art (23-26 LZSS) |
| 30, 31, 32 | 46, 34, 68 | Backgrounds, character art, event pictures |
| 34 | 5 | Staff roll |
| 35 | 58 | Story scripts (script.md) |
| 40, 41 | 70, 70 | Battle effects: images, data |

## LZSS (groups 23-26)
- **verified (test)** `8009C210(src, dst)`. Header: u32 packed size (with the 8 header bytes), u32 unpacked size. 4 KB window, filled with zeros, writing from 0xFEE. Flag bits low first, 1 = literal. Pair: low 8 bits of the position, then high 4 bits of the position and length - 3. All 87 files unpack to the declared size.
- **verified (test)** The packer was Okumura's `lzss.c`: `lzss.pack` repeats its search tree and gives the original bytes for all 87.
- Groups 23-25: one block at 0. Group 26: two u32 block sizes, then the two blocks at 8 and 8 + size; the first block is filled up to a whole word and its size counts the filling. `lzss.join` writes all of these.

## Free space
- **verified** (search) The program has no free run: every zero run of 200 bytes or more (the longest is 0x800CB599, 4,203 bytes) is a buffer the code refers to.
- **verified (test)** `MAIN.TIM` has sectors no index entry points to. **Sectors 9532-9790 (259 sectors, 530 KB) are filler**: one all-zero sector starting FF, then spaces with a few line breaks. No disc time in the program points there. `arc.pack` puts files that grow here. **verified** (boot test) with 11 files moved to 9532-9657 and their old sectors overwritten (font, character table, title messages, story and battle scripts, songs, two album pictures): title, two stories, a battle, its menu, the option menu and the album draw as on the original.
- Group 3 has no table in the original. The build gives it one for the subtitles (`arc.EXTRA`): 31 files, 109 sectors at the end of the filler.
- Sectors 0-37 and 10128-10158 hold unused pictures (the A.E.G.I.S. emblem, the licence card, a dashboard with ロード中です / セーブ終了 text). No disc time in the program points at them (**guess**: never shown; the emblem's sectors would be next to use).
- Story scripts use 453,685 of 520,192 bytes in their sectors, battle scripts 431,670 of 462,848.
- **verified** (start-up code) Memory: zeroed data 0x800CDB70-0x800EB0C8, heap from 0x800EB0C8 up to the stack (40 KB below 0x80200000), about 1 MB. New code and an English font can sit after 0x800EB0C8 if the heap start (the lui/addiu pair at 0x8009C38C) moves up by the same amount. **guess**: how much the heap can spare; measure its peak in phase 5.
