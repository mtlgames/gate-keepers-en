# Engine: modes, RAM, battle, saves

What `tools/debug/warp.lua`, `viewer.py` and `save.py` stand on. **Verified** = the debug tool uses it and its scene comes up (`tools/debug/scenes.py`), unless a line says otherwise. Find code with `tools/asmgrep.py` (needs `work/exe.asm` from `tools/disall.py`).

## Memory
- `ctx` = **0x801E0EC0**, the first block malloc cuts from the top of the heap (0x800EB180, size 0x10AE80, set at 80019774). A mode's work area is cut right under it: `ctx - (floor((size + 7) / 8) + 1) * 8`. Its first word points back to ctx (not in story mode).
- **If phase 5 moves or shrinks the heap, ctx moves**: change `CTX` in `warp.lua` and `scenes.py`.
- Code that has run is cached by the emulator's recompiler: patch a routine from Lua only before its first call.

## Modes
`main` (80019674) calls init / loop / end from the tables at 0x800124A4 / C4 / E4, by mode (ctx+0x1013C) and step (ctx+0x1013D: 0, 1, 2).

| Mode | Screen | Work size | Init, loop, end |
|---|---|---|---|
| 0 | logos | | 8001B25C 8001BD34 8001BFE4 |
| 1 | title menu, ADJUST | 0x588 | 8001C024 8001CEF0 8001EDF4 |
| 2 | battle | 0x6C9C4 | 8002CDA0 8002A470 8002C97C |
| 3 | name entry | 0x6F94 | 8006AC2C 8006BB98 80070574 |
| 4, 7 | file screen (save, load, delete) | 0x5AB0 | 80074B94 80074CD8 800750A0 |
| 5 | option: movies, album, songs, chronicle | 0xEDD8 | 8008C29C 8008C328 8008C358 |
| 6 | card and disc check after the title menu, system messages | 0x1758 | 80070714 80072474 80074ACC |
| 8 | story | 0x9ED0 | 8005F7F0, called once; it runs its own loop, **step stays 0** |

- A new mode may only be written when the file loader is idle (ctx+0x1013E: 0 idle, 1 loading, 2 done); else the next load returns nothing and screens stay empty.
- Mode 6: work +0xC state, +0xD accepted (1 = go on to the chosen screen), +0xF message number 1-12 (no card, too few blocks, unformatted, no card to load, no save, option needs a cleared game, accessing disc, accessing card, wrong disc, accessing disc, no system block, no disc).

## Fields of ctx
| Offset | Meaning |
|---|---|
| 0x04 | title timer; 0 before the title's init = menu without the opening movie |
| 0x1013F | disc number |
| 0x11060 | u32 battles cleared; 64 clear count; 65 endings; 66, 67 screen position; 68-6B movies seen; 6C-73 pictures seen |
| 0x11074 | player's name, 16 bytes; 0x11084 u16 characters of the surname |
| 0x11086, 87 | next mode (1 = story) and its number, as saved |
| 0x11088 + 4i | member i (0 Ukiya ... 8 Francine): level - 1, experience, u16 affection. **Affection 0 = has not joined**: with nobody to choose, the sortie screen never ends |
| 0x110AC, AD | ending, partner |
| 0x110AE | story flags: flag n is bit n & 7 of byte n >> 3 (`97` sets, `99` clears, `BC` tests) |
| 0x111C0, C1 | title menu choice (0 new, 1 load, 2 save, 3 option); battle number for the file list |
| 0x15076 | battle number (map); 0x15078 story number, from 1 (script file = number - 1) |

Order of play: battles 0-5 lead to story b + 1; most stories end on the save screen (mode 7), story 27 goes straight to its battle, battle 27 straight to a story. Battle 0 is a movie and a talk; battle 29 a talk that ends on the save screen. Stories and battles 26-29 are on disc 2 (songs too).

## Story mode
- Script pointer at work+0x128, program counter (absolute pointer) at +0x12C, current opcode at +0x9BD4. While a `B1` or `B4` box is open the counter already stands on the next command, so writing it there moves the script anywhere, once a button closes the box.
- **The choice box is drawn by `B4` but opened by the `86` behind it.** A `B4` without its `86` never shows.
- **The eight partner endings are voice only** (`A9` 0x176-0x17D over a sunset, no text): their English is in `voice/lines.json`, to be drawn while the clip plays. Other `A9` lines come with a message ([voice.md](voice.md)).
- Movies: `9D n`. Which script plays which number: the `movie_NN` scenes in `warp.lua`; 17-24 are the partner endings, chosen at 0xA5F of file 28 by the same flags as the epilogue.
- Ending: script file 28 at 0xAB8 is the narration; `BC` at 0xC0A picks the partner by flags 0x145-0x14C, else the group ending; 0xC8B is the staff roll (`C2`), which runs about 25,000 frames and ends on the save screen.

## Battle mode
- Work +4 state: 200-202 choose who goes, 1-11 loading, chapter card, banner; 0x1E playing; 0x3C-0x3E won or lost; 0x5A end.
- **Talk:** +0x61C8C u8 line now, +0x61C8E u8 last line, +0x61C90 pointers to the lines. Each line is a 0x7E-byte block: face, speaker, text to `||`. **So a battle line has at most 124 bytes with its end mark until that block is widened** (phase 5). It is freed once shown. Order: numbered talk, the retreat lines, the objective, then one behind "last line" the changed objective (real text in ten battles).
- +0x61F0E/0F event row and action, +0x61F10 u16 its first number: actions 1-3 talk up to that line, 5 drops lines up to it. Battle 29 drops its lines 0-68 at the start: the game never shows them.
- Windows: +0x5F03C talk (2 = waits for a button), +0x5CF28 unit (2 = the player has control), +0x606B4 help box (2 = open), +0x5A8F4 how many command menus are open.
- Units: +0x36E60 + 0x3A8 i: +0x0B has acted, +0x10 who (0-8 members, 9 and 0xB-0x10 their Gate Robos, 0x12 up enemies), +0x12 u16 commands offered (0x8000 first-aid kits), +0x14 u16 attacks offered, +0x1C HP (FFFF = no unit), +0x28 gate energy (at 0 ゲート技 is greyed out), +0x29 gate open (else the technique list only holds オープン). ロボ召喚 appears for the hero from battle 13 on (not 18) when another member's gate is open too.
- Controls: circle on a unit = 移動 / 行動 / 待機 / ステータス; start = 作戦目的 / メンバー確認 / フェイズ終了; select = help for the marked entry. Presses closer than about 40 frames get lost.
- Leftover debug: 8002A56C wins the battle (state 0x3C) when controller 2 holds select, start, L1 and R1 (the upper half of the word at ctx+0x100F8). `cheat.lua` does the same with L2 and R2 of controller 1, whose first byte is ctx+0x100F4 (a bit is 0 while its button is down).

## Saves
- One card block, `BISLPS-02246GKSYS`, with 15 files. Offsets and an editor: `tools/debug/save.py`. **verified**: the seven edited cards load to their story (`scenes.py`), and its `sign()` gives back the keys of game-written cards.
- No checksum. Each of three records (system, file list, game) ends in "GATEKEEPERS" and a 16-byte key repeating some fields. The key's place changes from save to save: the byte behind the mark is 0x80 + its distance from there (**verified** on cards written by the original and by our build). A wrong key gives ロードに失敗しました (80083A7C).
- The name field in a save is Shift-JIS, six characters at most. A build that stores names another way still has to read old saves.

## Not known
- NEW GAME on the original disc 2: the emulator pauses in libetc's VSync wait (800A7C80) while the game checks the disc. Which CD command it dislikes is not known; warps skip that check, and mode 6's messages all show.
