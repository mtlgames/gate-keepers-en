# Graphics brief - Gate Keepers (PS1)

You redraw Japanese text drawn as graphics in English for a fan patch. Work only on the groups named in your dispatch, one
at a time in the order given, each finished before the next. Do all the drawing yourself; do not dispatch subagents.

## Read first (in parts: a whole-file read over 4 KB comes back as a stub)
1. Your rows in `docs/re/graphics-text.tsv` (id, files, kind, Japanese, notes).
2. `tools/gfx.py`: the whole drawing kit. `Pic` = one image, `.px` its pixels, `.jp` the original's. Use `fill`, `copy`,
   `tile`, `rows`, `smear`, `heal` to take the Japanese off, then `put`, `shades`, `blend` with `letters(...)` or
   `pixel(...)` (the game's own 11-row letters). Groups 30 and 32 are 304x216 in direct 16-bit colour: `.px` holds
   colour words, `word((r, g, b))` makes one, `rgb()` shows them. Groups 10 and 31 have 256-colour palettes; drawing with
   `paint` and `blend` picks the nearest palette colours. Group 10 has three palettes a map (day, evening...): check
   that the colours you pick work in each.
3. `gfx/option.py` as the example of a group module: `ROWS`, `draw(open_)`. For rows that stay as they are:
   `KEPT = {"row-id": "reason"}`.
4. `glossary.md` (names exactly as there), and ruling D11 in `docs/decisions.md`: redraw every sign that can be read in the
   original; marks too small to read stay; company logos stay.

## You may write only
- `gfx/<name>.py` as named in your dispatch, with the file-edit tool (Write/Edit), and scratch files in `work/gfx/<name>/`.
- Fonts: those in `fonts/`, or one of `work/fonts_dl/`: then copy it and its OFL file into `fonts/` and say so in the report.
Don't edit `tools/`, `build.py`, docs or another group's file. Don't build, start an emulator or commit. A change you need in
shared code goes into your report.

## Style
- Same place, size, colour, slant and outline or glow as the original. The English should look as if it had always been
  there: take the Japanese off with the background restored, not with a flat patch.
- Full words. Narrow the letters (`xscale`, `width`) or use Saira Extra Condensed before shortening; the last resort is a
  shorter wording, never an abbreviation with a dot.
- A tag or sign whose English would be under 5 pixels high: give the shape of writing at that size (short dark strokes where
  the Japanese ones stood) only if the Japanese can be read in the original at 1x; else leave it and list it as kept.
- Change letters only, never the people, clothes or objects round them.

## Check every image, offline
- `python -X utf8 tools/gfx.py show 32/6 --zoom 3 --crop x,y,w,h --out work/gfx/<name>/x.png` (original | English), and read
  the picture: every letter readable, nothing left of the Japanese, no patch visible, no pixel cut off.
- `python -X utf8 tools/gfx.py | grep <row-id>` prints nothing for your rows.

## Report (your final message, short)
Per row: done, or kept and why; the English wording you drew; new names or terms (`JP<TAB>EN`); shared-code changes you need.
