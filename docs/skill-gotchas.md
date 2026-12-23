# Skill gotchas

One line each: the skill file it belongs in, then the fact.

- SKILL.md Step 0: `setup_repo.py --rom` pins one file; on a multi-disc game add the other discs' lines to `rom.sha1` by hand.
- graphics.md §Survey: draw a TIM with every palette, not only the first: three UI sheets here were black in palette 0 and held the save messages, chapter titles and disc-change text. Best palette per 32x32 block (highest contrast) shows them all on one sheet.
- graphics.md §Survey: keep the survey as a TSV with `none` rows, and test that its rows cover every image file once. It caught what a prose list had missed.
- pipeline.md §Recon: short strings (one or two kanji) sit in the PS1 small-data area ($gp, end of the data segment), far from the other text. Follow the pointer tables there; a sweep with a minimum length misses them.
- platform-ps1.md: `ffmpeg -f psxstr` after `str2352.py` plus `fps=1/3,tile` makes a contact sheet of every movie in seconds, without an emulator.
- emulator-qa.md §Debug tool: `scene_states.py` passes only the scene name, so a scene's keys and options must live in warp.lua's table; it takes one ROM, so a two-disc game needs two scene lists and a wrapper that runs both (`tools/debug/scenes.py`).
- emulator-qa.md §Debug tool: let the warp call `L.stop()` once the scene is proven. The frame column is then only a cap, and 340 cold boots fit in minutes.
- emulator-qa.md §Debug tool: a coarse flag (battle number, story number) passed dozens of menu and movie scenes whose menu or movie never opened. Give each kind of screen its own state byte (help box open, menu depth, running script command) and look at every proof sheet once before trusting the list.
- emulator-qa.md §Debug tool: write a new game mode only when the file loader is idle; mid-load the next screen came up empty.
- emulator-qa.md §String viewer: with no exec hook (PCSX-Redux without `--debugger`), rewrite the loaded script in RAM to messages only and set the interpreter's program counter to its start while the first box waits. Take the counter only after it held still for some frames: before that it is the last scene's.
- emulator-qa.md §String viewer: compare the viewer's ids with the extractor's per scene. It found the choice box needing its branch command, and a text one behind the game's own "last line".
- emulator-qa.md §Save editor: a save without a checksum can still hold a copy of some fields as a key. Test one edit per record, not only a card whose edits change nothing.
- platform-ps1.md: on PCSX-Redux `L.press` queues; keys queued from a condition that turns true twice play twice. Guard with a flag.
- pipeline.md §Identity: an LZSS with a 4 KB window written from 0xFEE is usually Okumura's `lzss.c`. Greedy search is not enough: port its binary tree, and the ring bytes it still reads past the end of the data. All 87 files matched on the first run, at 2.5 s per MB in plain Python (compare the 18-byte keys as integers).
- platform-ps1.md §Disc rebuild: `<file name="X" source="new/X">` in a copy of `layout.xml` replaces a file without touching the unpacked tree. mkpsxiso accepts a file of another size and moves every later one, so refuse that in the build when the game loads by disc time.
- pipeline.md §Identity: test the relocation path in the game too: move files to the free area, overwrite their old sectors, and compare scenes with the original.
- pipeline.md §Checks: run one pytest process per test file side by side; the pre-commit check here takes 11 s with two 600 MB rebuilds in it.
- SKILL.md Step 0: `doctor.py` takes one `--smoke` command and needs the hook committed first; a two-disc repo wraps it (`tools/doctor_check.py`) and boots the second disc beside it.
- pipeline.md §Extract: when a script file is parsed by the game itself (numbers and quoted strings in plain text), read that loader first and let the extractor follow it: count, order and end rule prove that every string is read, and the copy loop gives the buffer sizes. A regex on the line shape took two unit names for talk lines.
- pipeline.md §Extract: check `||` or 00 end marks backwards too (a mark behind a glyph must close a known string): it finds strings a forward scan missed, whatever their alignment.
- pipeline.md §Extract: a loader that copies two bytes at a time to a closing quote runs past it when the English has an odd number of half-width letters: pad in the encoder and refuse odd lengths in the insert.
- pipeline.md §Marker: give every marker text different words. With one filler sentence everywhere the VWF cells repeat, no cache slot is ever replaced, and a date box that turns to garbage late in a long scene stays hidden until the real English is in.
- pipeline.md §Marker: compare marker shots with the font pixel by pixel instead of by eye: 1 wrong option in 131 choices and 1 lost pair in 2,634 lines were found that way. Delete the old shots first, wait by text length, and count a text as shown only when a shot proves it.
- pipeline.md §Extract: find hidden script addresses by testing every byte pair against the list of command starts: a menu command here held one that no jump list had, and only the staff roll failed to finish.
- platform-ps1.md: a VWF that hooks a two-bytes-to-glyph routine must know when a new text starts in the same buffer: compare the address only and it goes on with the old text. Forget older states at that address, and end a line at its code, not one byte behind it (branch delay slot).
- platform-ps1.md: PCSX-Redux with `-fastboot` can't show the console's own memory card screen; read the save title back from the .mcd instead.
- emulator-qa.md §Hooks: PCSX-Redux Lua is LuaJIT (5.1): no `//`, use math.floor.
- pipeline.md §Identity: a build that packs from one fixed folder breaks the identity test when both run at once; give each run its own folder.
- graphics.md §Edit: labels drawn by glyph number (not by text) escape every text scan; look for leftover Japanese in menus with a RAM dump of the sprite list, not only with string searches.
- graphics.md §Edit: a 4bpp glyph sheet can run from ink (1) to paper (15) with 0 transparent; count the values of an original glyph before drawing, or the letters come out hollow in the game while every offline preview looks right.
- graphics.md §Edit: 16-bit direct-colour pictures keep bit 15 set in every word; write new pixels with it, or they turn transparent.
- graphics.md §Movies: a "clean" version of a movie (opening without credits) can differ in brightness and in whole shots: take only the letters' pixels from it and shift the colours, never a rectangle.
- platform-ps1.md: before putting a jump over an instruction, check whether the next one is a branch target: its delay slot then runs in both paths, so the word there must stay.
- emulator-qa.md §Debug tool: a name-entry screen needs a scene that types a name: confirming the default name skips the game's store routine, and a wrong offset there stored garbage while every other scene passed.
