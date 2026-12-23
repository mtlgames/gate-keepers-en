# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [archive.md](archive.md) | Discs, `MAIN.TIM` file index, LZSS, free space and memory | verified; heap room is a guess |
| [engine.md](engine.md) | Game modes, RAM fields, story and battle state, save layout | verified by the debug tool |
| [script.md](script.md) | Story scripts: commands, addresses, control codes in messages | verified; some command meanings unknown |
| [text.md](text.md) | Encoding, font, battle scripts and their sizes, text and pointers in the program, other text files, what `script/` holds | verified; the code that cuts technique cells is not read yet |
| [font-engine.md](font-engine.md) | The English text engine: drawing, byte codes, names and dates, memory, what stays at six cells | verified in the marker build |
| [graphics.md](graphics.md) | How the graphics-text survey was made, chapter cards, staff roll, 16-bit pictures, movies | verified in the game |
| [voice.md](voice.md) | Voice clips, spoken movies, how the subtitle lines were transcribed | clip table verified; seven words are guesses |
| [graphics-text.tsv](graphics-text.tsv) | The survey: every image and movie, with its Japanese | complete, checked by `tests/test_recon.py` |
