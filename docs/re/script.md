# Story scripts (archive group 35)

Tool: `tools/scn.py` (`ops`, `dis N`, `check`). 58 files, 7,074 messages, 131 choices.
**verified (test)** Every file decodes from start to end with these rules, and all 5,199 jumps land on an instruction.

## Format
- A byte stream: opcode, then its arguments. The reader `80065CA0` takes the argument count from 256 pointers at 0x8001543C; `80062A88` runs the command through the table at 0x80014F3C.
- `8006793C` loads the file (index = halfword at ctx+0x15078, minus 1).
- **Addresses are absolute offsets in the file, u16 little-endian**, so a file can't pass 64 KB (the largest is 33,297 bytes). Text can grow freely as long as every address is written again.
- Every file ends `FF FF`, then zeros to the sector end.

| Opcodes | Arguments |
|---|---|
| 81, FE, 00 | none (00 does nothing) |
| 82 83 9D 9E A0 A1 A5 AA AB AD B2 B5 B6 B8 BE BF C0 C1 C2 | 1 byte |
| 84 85 93 97 99 9B 9C 9F A3 A9 B3 BB | 2 |
| A4 | 3 |
| 80 | 4 |
| 86 | 5 if the first byte is 2, else 7 |
| B1 B4 | text up to a 00 |
| B7 | count byte, then that many bytes |
| BC | total length (including itself), then the rest |
| FF | end |

## Commands we know
- **verified** (decode, code) `B1` message, `B4` choice list (options separated by `B1B1`), `86` = count, then one address per choice, `93` goto.
- **verified** (all 356 land on a command; `tests/test_recon.py`; the marker build broke without it) `80` = a row of the talk/move menu: place, person (63 = none), address where that choice goes on. 62 62 is the start of the file, 63 63 what follows when the menu ends or a sequence is over. `B5` opens the menu. `80 86 93 BC` are the only commands with addresses.
- **verified (test)** `BC` branch: length, condition count, conditions, one address per condition. Condition sizes: `BA` 1 byte; `8C 8D 8E` 2; `8F 90` 3; `88 89` 4; `91 92` 2 + a count byte.
- **verified** (decode) `9E` speaker (index into the name pointers at 0x800C489C, 88 entries), `9F` portrait (FFFF = none), `A0` expression, `A9` voice number (u16), `97` set flag, `A4` date, `B7` flag list. `99` clears a flag, `9B 9C` change affection, `9D` movie, `AD` next battle, `C2` staff roll (code). **guess**: the meaning of the others; the build copies them as they are.
- A `B4` shows only together with the `86` behind it (engine.md).
- `BB` takes two event numbers, not an address (80062DF4).

## Traps
- File 3 at 0x192: a `BC` declares six conditions and gives four. An unknown token reads nothing, so the parser stalls on the first address's low byte. **That byte must never become one of the condition tokens above** when the addresses move (`gktext.story_insert` puts a 00 in front of the target when it would; test: 128 positions). Two of its addresses (0x650, 0x6FA) point at a text's 00, which is legal.
- File 28 at 0xAC3 ends in `B1 C0`, a typo for a line break. It draws nothing.

## Text inside messages
- Shift-JIS, two bytes per character, ends with 00. `B1 B1` = new line, `B2 B2` = player's family name, `B3 B3` = given name.
- **verified** (code 80063A5C) The names come from the 8-character name at the pointer in 0x800C489C: the first N characters are the family name, the rest the given name. The expanded text goes to ctx+0x94F0 (0x140 bytes; a second buffer follows at ctx+0x9630), so **a message with its names is at most 319 bytes** until that is widened.
- The name search moves byte by byte, not character by character; the character lookup after it takes two bytes at a time and turns a code without a glyph into FFFF.
- D1 (given name first): 浮矢瞬 is stored family name first; message text picks the part it wants with B2/B3.
