# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started. Phases 0 (setup) and 1 (recon) are done.
- **Done in phase 1:** the formats are in `docs/re/` (start at its README) and `tests/test_recon.py` proves them from the dumps: file index, LZSS, story scripts, encoding, chapter-card layout, and a graphics-text survey that accounts for every image and movie. `glossary.md` has the official names. No earlier English patch found.
- **Next:** phase 2, a warp to any scene from a cold boot. Leads:
  - Story: `8006793C` loads script file (halfword at ctx+0x15078) - 1. Battle: map number at ctx+0x15076; `80029CDC` loads its script (group 14), and `80029ADC` its title card (group 15).
  - `BB` in a story script takes two event numbers; `97` sets a flag. Where the flags live is not known yet.
  - `main` at 80019674 copies two lists of eight function pointers from 0x800124A4 and 0x800124C4. Guess: start-up and loop function per game mode (title, story, battle, option), so writing the mode number may be the whole warp.
  - Option mode (album, movies, songs, profiles) asks for a cleared save. Its files are groups 20 and 23-26.
- **Tools added:** `tools/arc.py` (index, `unpack` to `work/arc/`), `scn.py` (story scripts), `lzss.py`, `tim.py` (images), `cards.py` (chapter titles), `movies.py` (movie contact sheets; needs `work/disc1|2/tree` from dumpsxiso and ffmpeg), `disall.py` (program to `work/exe.asm`, same tree).
- **Not known yet, needed later:** heap room (phase 5); buffer sizes in the battle-script parser; the code that cuts technique cells; piece rectangles of the sentence sheets 0/3, 0/12, 0/15, 20/3; glyph sizes of the staff roll. Each is marked "guess" or "not read yet" in `docs/re/`.
- **Seen (disc 1, cold boot):** company logos, disclaimer, opening movie with Japanese credits, title, then name entry (`隊員名登録`, default 浮矢 瞬; start only opens and closes its prompt, which defaults to NO).
- **Open bugs:** none of ours. On the original disc 2, start on NEW GAME stops the emulator at frame 2503 (`emulator paused ... pc 800A7CF0`) while a "DISC..." message fades in. Cause unknown (the game's disc check or the emulator); look at it in phase 2.
- **Waiting on the user:** nothing blocking. Two names have more than one English spelling; phase 6 uses June Thunders and Machine General unless the user prefers Jun Thunders or Kaiser Kikai.
