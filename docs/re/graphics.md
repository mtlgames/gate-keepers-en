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
- Uploaded to VRAM 832,400 (rectangle at 0x800CD56C). **verified (in game)** The English cards (`gfx/cards.py`) draw a title as one picture cut into tiles 10, 11, 12... Tables: tiles 0x800130D8, their number 0x800C26B4, x of the first 0x800C26D4. Chapters 6, 7, 12, 13 and 16 have two lines.
- 0/15 has the same titles in small type for the file select: `gfx/file_screen.py`.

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

- **verified (in game)** Big glyphs are 20x40 (34/1), small ones 16x32 (34/3); 1 = ink, 15 = paper, 0 = transparent. A page holds 143 sprites at most; the pen starts 8 pixels right of the column.
- The English roll (`gfx/staff.py`, `asm/staff.asm`; preview: `tools/staff.py draw FOLDER --build`) has glyphs of one to four letters, each with its own width, in a table at the end of 34/0. Its pages start one row lower than y = 16: the build writes 56 into the code at 80068A58 and 80068AA0, which costs no layout values (34/0 is full).

## Sentence sheets
0/3, 0/12, 0/15 and 20/3 hold pieces of sentences that code puts together. **verified (in game)** The rectangles are tables in
the program; each module of `gfx/` names the ones it changes: `messages.py` and `asm/title.asm` (0/3: whole lines instead of
pieces), `file_screen.py` (0/12, 0/15), `option.py` (20/0, 20/3 with the disc messages, 23/0), `ui.py` (title, name entry, battle).
`tools/debug/sprites.py` shows which rectangle of an image a scene draws where; `tools/debug/pieces.py` lists what
the file screen's message routines draw.

## Pictures in 16-bit colour (groups 30 and 32)
304x216, no palette; bit 15 is set in every word. The album keeps copies: 24/i = 32/i, 26/0-3 = 31/2, 5, 6, 8.
`tools/gfx.py` (`twins`) writes every copy when one is redrawn.

## Movies
- 256x240, 15 frames a second, 26 different files, opened by name.
- MO32 is the opening without credits, but not a clean copy of MO00: colours differ a little and frames 666-702 show another picture. MO24 to MO31 are the eight versions of the ending.
- `tools/movietext.py` has the frame numbers of every title and draws the English frames.

## Places that stand in the program
- Song titles (23/0): x of each title at 800CDAB8 (one byte each), beside the tables of their widths; the English is centred on x = 152.
- File screen: Yes and No have two pairs of pieces. 1 and 2 stand in a cursor of 24 and 36 pixels (word in the middle), 57 and 58 in lists under the question (word at the left). Both show the same drawing; U and width in the tables 80015DA4 and 80015E44 differ.
- Map textures: the geometry can show a part of a texture twice or cut it (the stadium's wall in 10/33, the band round the pit building in 10/35). Look at a redrawn sign in the map: `tour.py` walks through every map.
