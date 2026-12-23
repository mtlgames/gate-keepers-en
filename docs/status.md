# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate, not started. Phases 0 (setup), 1 (recon), 2 (debug tool), 3 (identity build), 4 (extract) and 5 (engine and marker build) are done.
- **Next:** phase 6: copy `batches.py` into `tools/`, make batches from `script/` (put the English in `en`; the build inserts it by itself), limits per text group from `docs/boxes.tsv`; beside it the graphics of `docs/re/graphics-text.tsv`.
- **English engine** (`docs/re/font-engine.md`): proportional letters, a box of n Japanese characters is a line of 12 n pixels. `insert.py` refuses a text that doesn't fit its box or bytes, and `build.py` then builds nothing and lists them. A text without `en` stays Japanese in the story, battles and option mode; program strings of a fixed size show "?".
- **Script** (`tools/extract.py`, `tools/gktext.py`; what it holds and what not: `docs/re/text.md`): 10,071 texts in 90 JSON files, `kind` names the text group. Five entries of `program.json` have English already: default names and memory card titles.
- **Build path** (`build.py`; `docs/re/archive.md`, Rebuild): `insert.edits()` returns the changed program and archive files; `arc.pack` puts them in `MAIN.TIM`; `disc.pack` runs mkpsxiso. 192 sectors were left over with the marker text.
- **Debug tool** (`tools/debug/`, how to use: AGENTS.md and the top of each file; how it works: `docs/re/engine.md`):
  - `scenes.py`: every scene of both discs from a cold boot with a state and a shot, then the edited saves loaded from the title. `--viewer` adds every text. `--build` runs it on our build, `--marker` on the marker discs: the check to repeat after engine, font and graphics changes.
  - `warp.lua`: one scene by name (story, battle, chapter card, every menu and help box, technique lists, status pages, save and load screens, album, songs, movies, endings, staff roll, a name typed by hand).
  - `viewer.py`: any text by id in the game's own box, or all 8,871. Its ids (`viewer.py ids`) are the ones to use for text coverage in phase 8.
  - `boxpixels.py` compares the viewer's shots with the font, pixel by pixel; `datebox.py` checks that the box with date and place stays the same through each scene. Run both after `viewer.py all --build --shots`.
  - `save.py`: edits a save the game wrote (story, levels, name, flags, cleared game).
- **For later phases:**
  - Phase 6: the eight partner endings are a voice line over a picture with no text (`A9` 0x176-0x17D, story 29): they need subtitles. Battle 29's lines 0-68 are never shown by the game. The "changed objective" line is real text in ten battles.
  - Phase 6: a story or talk box shows three lines; the build refuses more. Message 1102CA8 has four in the Japanese, and the original game never shows the last one: put all of it into three.
  - Phase 6: names, places, commands and most techniques have 72 pixels, about 14-17 letters; reword what is longer (D13). "Machine General" is 78 and doesn't fit an enemy's plate, "Kaiser Kikai" does.
  - Phase 6 and 7: with the finished English repeat the tour with `--var HEAP=1`: long scripts take from the same memory; 8,592 bytes were left with the marker text.
  - Phase 8: scenes prove a byte the game sets, not the picture: look at the shots too.
  - Phase 9: README: the player's name has at most five letters in each part; a save of the Japanese game has the surname stored first, so its name shows in the wrong order.
- **Not known yet, needed later:** piece rectangles of the sentence sheets 0/3, 0/12, 0/15, 20/3; glyph sizes of the staff roll. Each is marked "guess" or "not read yet" in `docs/re/`.
- **Open bugs:** none of ours. On the original disc 2, NEW GAME pauses the emulator while the game checks the disc (`docs/re/engine.md`, Not known). Nothing depends on it: warps and saves reach all of disc 2.
- **Waiting on the user:** nothing blocking. Two names have more than one English spelling; phase 6 uses June Thunders and Machine General (Kaiser Kikai where 72 pixels are the limit) unless the user prefers Jun Thunders or Kaiser Kikai everywhere.
