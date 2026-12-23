# Text drawn as graphics

The survey is `graphics-text.tsv`: one row per element, and `none` rows for images without writing.
**verified (test)** Its rows account for every archive file that holds an image, and every movie, exactly once.

Kinds: `ui`, `title`, `logo`, `credits`, `lyrics`, `picture`, `tag` (name tags on uniforms), `scenery` (signs in backgrounds
and map textures), `movie`, `copy` (same pixels as another group), `company-logo` (stays), `none`.

## How it was made
- `tools/tim.py sheets OUT [groups]` draws every image (560, LZSS groups unpacked) on contact sheets; all were looked at.
- **Text can hide in a palette.** The first pass used palette 0 and showed 0/12, 0/15 and the foot of 20/3 as black: they hold the save messages, the chapter titles of the file select and the disc-change messages. A second pass drew every image that has several palettes, or whose palette 0 merges colours, with the best palette per 32x32 block. It found nothing else.
- Map textures (group 10) have eight palettes, one per block: `tim.image(t, n)`.
- Images outside the index (archive.md, free space) also have text; nothing loads them, so they are not in the survey.
- `tools/movies.py` samples one frame every 3 seconds. A caption shorter than that could be missed: watch each movie in full when its subtitles are written.
- Rows whose text is given as "too small to read" are blurred in the original too.

## Chapter title cards (group 15)
- **verified (test)**; `tools/cards.py OUT.png` composes all of them. Each sheet is 240x60, 4bpp. The layout is 30 rows of 12 bytes at **0x800130D8**, copied to the stack and drawn by `80032B1C`.
- Byte n: 99 = blank, else a tile at x = n mod 10, y = n / 10 * 20. Tiles are 24x20, except row 0: 12 wide.
- Uploaded to VRAM 832,400 (rectangle at 0x800CD56C). For English, draw each title as one 240x40 picture in rows 1 and 2 and make every layout row 10 to 21 in order: 12 tiles, 288 pixels wide at most.
- 0/15 has the same titles in small type for the file select; its layout is not located yet.

## Staff roll (group 34)
- **verified** (code 80068A00-80068DDC) 34/0 is the layout: u16 values read in order, 0 = end. 34/1 and the sheets after it hold the glyphs.

| Value | Meaning |
|---|---|
| FFF9 n | Left column (x = 12, y = 16); n is stored, **guess**: the display time |
| FFFA n | Right column (x = 152, y = 16); n as above |
| FFFB | End of page |
| FFFC, FFFD | Style 2, style 3 (which glyph sheet, and the spacing) until the line ends; this file never uses FFFD |
| FFFE | New line: y + 40 (36 in style 2) |
| FFF8 | Half space: x + 10 (8 in style 2) |
| FFFF | Space: x + 20 (16 in style 2) |
| 0-9999 | Glyph; the style picks the sheet: `80069B4C`, `80069D44` (2), `80069E30` (3) |
| 10000-19999 | Glyph of the heading set: `80069C4C` |

- **guess** The exact size and sheet of each glyph set; read the four routines above before the redraw.

## Sentence sheets
0/3, 0/12, 0/15 and 20/3 hold pieces of sentences that code puts together, so an English sheet also needs new piece
rectangles. **guess**: they are constants in the drawing code; find them before the redraw.

## Movies
- 256x240, 15 frames a second, 26 different files, opened by name.
- MO32 is the opening without credits, the clean source for an English MO00. MO24 to MO31 are the eight versions of the ending.
