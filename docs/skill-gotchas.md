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
- SKILL.md Step 0: `doctor.py` takes one `--smoke` command and needs the hook committed first; a two-disc repo wraps it (`tools/doctor_check.py`) and boots the second disc beside it.
