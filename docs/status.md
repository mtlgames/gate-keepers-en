# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build, not started. Phases 0 (setup), 1 (recon), 2 (debug tool), 3 (identity build) and 4 (extract) are done.
- **Next:** phase 5: an English font with proportional drawing (`docs/re/text.md`, Encoding and font), the marker build (every line shows its id), and a measured box for every text group (`boxes.py`).
- **Script** (`tools/extract.py`, `tools/gktext.py`; what it holds and what not: `docs/re/text.md`): 10,071 texts in 90 JSON files, `kind` names the text group. The story, battle and title inserts exist and are tested on the data (jumps, other lengths), not in the emulator yet; the build does not call them: `edits()` is still empty.
- **Build path** (`build.py`; `docs/re/archive.md`, Rebuild): `edits()` returns the changed archive files as {(group, index): payload}; `arc.pack` puts them in `MAIN.TIM` and moves a file that grew to the 259 filler sectors; `disc.pack` runs mkpsxiso. `lzss.join` packs groups 23-26. Changes to the program itself have no step yet: they go into `make()`, after `arc.pack`.
- **Debug tool** (`tools/debug/`, how to use: AGENTS.md and the top of each file; how it works: `docs/re/engine.md`):
  - `scenes.py`: every scene of both discs from a cold boot with a state and a shot, then the edited saves loaded from the title. `--viewer` adds every text. `--build` runs it on our build: the check to repeat after engine, font and graphics changes.
  - `warp.lua`: one scene by name (story, battle, chapter card, every menu and help box, technique lists, status pages, save and load screens, album, songs, movies, endings, staff roll).
  - `viewer.py`: any text by id in the game's own box, or all 8,871. Its ids (`viewer.py ids`) are the ones to use for text coverage in phase 8.
  - `save.py`: edits a save the game wrote (story, levels, name, flags, cleared game).
- **Found in phase 2, for later phases:**
  - Phase 5: sizes to widen: battle talk 122 bytes, unit names 12, attack names 20 (table in `docs/re/text.md`), story messages 319 with the names filled in, option titles fixed by code. If the heap moves, `CTX` in `warp.lua` and `scenes.py` must follow.
  - Phase 5: battle strings must have an even number of bytes, or the loader runs past the closing quote. The name-entry grids 0/9 and 0/10 need Latin rows. Program strings need an insert that moves them: `ptr` and `code` in `script/program.json` list the places to change that a linear scan of the program finds (every string has at least one; a second use behind a branch could be missing, the marker build will show it).
  - Phase 6: the eight partner endings are a voice line over a picture with no text (`A9` 0x176-0x17D, story 29): they need subtitles. Battle 29's lines 0-68 are never shown by the game. The "changed objective" line is real text in ten battles.
  - Phase 8: scenes prove a byte the game sets, not the picture: look at the shots too.
- **Not known yet, needed later:** heap room (phase 5); the code that cuts technique cells and the status page's one long string (80013438); piece rectangles of the sentence sheets 0/3, 0/12, 0/15, 20/3; glyph sizes of the staff roll. Each is marked "guess" or "not read yet" in `docs/re/`.
- **Open bugs:** none of ours. On the original disc 2, NEW GAME pauses the emulator while the game checks the disc (`docs/re/engine.md`, Not known). Nothing depends on it: warps and saves reach all of disc 2.
- **Waiting on the user:** nothing blocking. Two names have more than one English spelling; phase 6 uses June Thunders and Machine General unless the user prefers Jun Thunders or Kaiser Kikai.
