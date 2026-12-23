# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build, not started. Phases 0 (setup), 1 (recon) and 2 (debug tool) are done.
- **Next:** phase 3: unpack both discs, rebuild them with no edits, and prove by a test that the images are byte-identical (`docs/re/archive.md` for the disc and `MAIN.TIM` layout; `tools/mkpsxiso/` holds dumpsxiso and mkpsxiso). `work/disc1|2/tree` already holds dumpsxiso's output.
- **Debug tool** (`tools/debug/`, how to use: AGENTS.md and the top of each file; how it works: `docs/re/engine.md`):
  - `scenes.py`: every scene of both discs from a cold boot with a state and a shot, then the edited saves loaded from the title. `--viewer` adds every text. `--build` runs it on our build: the check to repeat after engine, font and graphics changes.
  - `warp.lua`: one scene by name (story, battle, chapter card, every menu and help box, technique lists, status pages, save and load screens, album, songs, movies, endings, staff roll).
  - `viewer.py`: any text by id in the game's own box, or all 8,871. Its ids (`viewer.py ids`) are the ones to use for text coverage in phase 8.
  - `save.py`: edits a save the game wrote (story, levels, name, flags, cleared game).
- **Found in phase 2, for later phases:**
  - Phase 5: battle lines sit in 0x7E-byte blocks (124 bytes of text at most) and story messages in a 0x140-byte buffer. If the heap moves, `CTX` in `warp.lua` and `scenes.py` must follow.
  - Phase 6: the eight partner endings are a voice line over a picture with no text (`A9` 0x176-0x17D, story 29): they need subtitles. Battle 29's lines 0-68 are never shown by the game. The "changed objective" line is real text in ten battles.
  - Phase 8: scenes prove a byte the game sets, not the picture: look at the shots too.
- **Not known yet, needed later:** heap room (phase 5); buffer sizes for unit and attack names; the code that cuts technique cells; piece rectangles of the sentence sheets 0/3, 0/12, 0/15, 20/3; glyph sizes of the staff roll. Each is marked "guess" or "not read yet" in `docs/re/`.
- **Open bugs:** none of ours. On the original disc 2, NEW GAME pauses the emulator while the game checks the disc (`docs/re/engine.md`, Not known). Nothing depends on it: warps and saves reach all of disc 2.
- **Waiting on the user:** nothing blocking. Two names have more than one English spelling; phase 6 uses June Thunders and Machine General unless the user prefers Jun Thunders or Kaiser Kikai.
