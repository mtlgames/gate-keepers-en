# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started. Phase 0 (setup) is done.
- **Done:** repo wired (pre-commit hook, both dumps pinned in `rom.sha1`), tools fetched, `emu.py --selfcheck` passes on disc 1 (boot, input, Lua), both original discs boot to the title menu, guard hook proven live in the session.
- **Next:** phase 1: earlier patches and official names, disc layout, text encoding, pointers, control codes, graphics-text survey. `build.py` only copies the dumps until phase 3.
- **Seen so far (disc 1, cold boot):** Kadokawa Shoten and ESP logos, a Japanese disclaimer screen, an opening movie with Japanese staff credits in the video, the title (Japanese logo; `©1999 角川書店/ESP`; NEW GAME / LOAD / OPTION / ADJUST already English), then name entry (`隊員名登録`, default 浮矢 瞬, kana keyboard with Japanese buttons drawn as graphics, yes/no prompt with an English YES / NO). In name entry, start only opens and closes the prompt, which defaults to NO.
- **Open bugs:** none of ours. On the original disc 2, start on NEW GAME stops the emulator at frame 2503 (`emulator paused ... pc 800A7CF0`) while a "DISC..." message fades in. Cause unknown (the game's disc check or the emulator); look at it in phase 2, since disc 2 scenes need a save or a warp.
- **Waiting on the user:** nothing.
