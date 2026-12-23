# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check, not started. Phases 0 to 5 and 6 (translate; check: `tools/check_translation.py`) are done.
- **Next (phase 7):** the build already inserts the whole script and all pictures. What is missing:
  1. The movies. `tools/movietext.py` draws every changed frame of MO00, MO01, MO05, MO19 and MO32 in English into `work/movies/en/MOxx/` (frame numbers from 1). They are **not in the build yet**: encode them back into the STR files (skill: `platform-ps1.md`, FMV) and give the files to `disc.pack`.
  2. Subtitles for what is only spoken: 265 lines, timed, translated and reviewed, in `voice/lines.json` (`docs/re/voice.md`, D24). They are **not in the build yet**: the movies' lines go into the frames of step 1; the eight partner endings (`A9` 0x176-0x17D over a picture, story 29) need drawing at run time. `build.py` must call `subs.record({id: words drawn})`. The transcript comes from speech recognition; nobody has listened to it.
  3. The one open line of `docs/polish.md`, the `ranges` part of the check (romdiff), then the tour with `--var HEAP=1`.
  - Check: `tools/check_insert.py` (parts: lint, story, boxes, pictures, speech, titles, ranges, polish). It fails now on speech, titles, ranges and polish. After a change to a text or a spoken line: `batches.py chapters`, then the story pass again for that chapter.
- **Script:** all 10,071 texts are in English, each batch reviewed, and all 31 chapters passed the story pass (`work/qa/story/`, run again for a chapter whose text changes: `qa_gate.py check` names it).
- **Pictures** (`tools/gfx.py`, one module per group in `gfx/`; `docs/re/graphics.md`): 47 rows of the survey are in English, 6 kept with a reason. Looked at in the game: title, messages, file screen, name entry, battle, option mode, chapter cards, album pages, staff roll (two of 76 pages; all drawn offline by `tools/staff.py`), the bookshop, station and circuit maps. **Only looked at offline:** the stadium and road maps, the backgrounds, most album pictures, the disc messages, the end card.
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
  - Texts have three lines in a story or talk box, and 72 pixels for names, places, commands and most techniques (D13); the build refuses more. Battle 29's lines 0-68 are never shown by the game.
  - Phase 7: with the finished English repeat the tour with `--var HEAP=1`: long scripts take from the same memory; 8,592 bytes were left with the marker text.
  - Phase 8: scenes prove a byte the game sets, not the picture: look at the shots too. `card_11` is shot while it fades (its English title is shorter): lower `hold` for the cards in `warp.lua`. Battle, "End this phase?": look at "No", its left edge touches the cursor.
  - Phase 9: README: the player's name has at most five letters in each part; a save of the Japanese game has the surname stored first, so its name shows in the wrong order.
- **Open bugs:** none of ours. On the original disc 2, NEW GAME pauses the emulator while the game checks the disc (`docs/re/engine.md`, Not known). Nothing depends on it: warps and saves reach all of disc 2.
- **Waiting on the user:** nothing blocking. Worth a look when there is time: June Thunders and Kaiser Kikai as the only spellings (D17), and ten staff names whose reading is a guess (D20).
