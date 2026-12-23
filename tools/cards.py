"""Chapter title cards: compose the 30 titles from archive group 15 with the tile layout in the EXE.

    python -X utf8 tools/cards.py OUT.png

Layout: 30 x 12 bytes at LAYOUT. 99 = blank; else tile n at x = n % 10, y = n // 10 * 20. Tiles are 24x20;
those in row 0 are 12 wide (x step 12). Drawing code: 80032B1C.
"""
import pathlib
import sys

from PIL import Image

import arc
import tim

ROOT = pathlib.Path(__file__).resolve().parent.parent
LAYOUT = 0x800130D8


def rows(exe):
    o = arc.off(LAYOUT)
    return [list(exe[o + i * 12:o + i * 12 + 12]) for i in range(30)]


def compose(sheet, row):
    im, x = Image.new("RGB", (12 * 24, 20)), 0
    for n in row:
        if n == 99:
            continue
        w = 12 if n < 10 else 24
        im.paste(sheet.crop((n % 10 * w, n // 10 * 20, n % 10 * w + w, n // 10 * 20 + 20)), (x, 0))
        x += w
    return im


def main():
    exe, m, ents = arc.load()
    where = {(g, i): (s, n) for g, i, a, s, n in ents}
    out = Image.new("RGB", (2 * 300, 15 * 24), (60, 0, 60))
    for i, row in enumerate(rows(exe)):
        s, n = where[15, i]
        o, t = tim.scan(m[s * 2048:(s + n) * 2048])[0]
        out.paste(compose(tim.image(t), row), (i // 15 * 300, i % 15 * 24))
    out.save(sys.argv[1])


if __name__ == "__main__":
    main()
