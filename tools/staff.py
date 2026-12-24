"""Staff roll: the layout stream of archive file 34/0 with the glyphs of 34/1-3, page by page.

    python -X utf8 tools/staff.py list                     # each page: wait, side, lines with their kind and glyph numbers
    python -X utf8 tools/staff.py draw OUT_FOLDER [--build]  # pages as pictures, eight a sheet

The stream is u16 (reader: 80068A00-80068DDC). A page is one or two columns and ends at FFFB:
  FFF9 n  column at x 12, y 16; n = how long the page stands       FFFA n  the same at x 152
  FFFC    the line is in small letters (34/3, 16x32)               FFFD    a sheet of 60x120 (34/4)
  FFFE    next line, 40 rows down                                  FFFF    a space (20)   FFF8  half a space (10)
  1..     glyph (34/1, 20x40; number 1 is the first)               10001.. narrow glyph (34/2, 12x40)       0  end
The screen has 320x480 pixels, the program adds 8 to every x. A page holds 143 glyphs at most: the sprites end there.
"""
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import arc
import gfx

SIZES = {"big": (1, 20, 40), "narrow": (2, 12, 40), "small": (3, 16, 32), "sheet": (4, 60, 120)}


def pages(data):
    """[[(side, wait, [(kind, [code or minus the width of a space])])]]"""
    codes = [v for v, in struct.iter_unpack("<H", data[:len(data) & ~1])]
    out, page, k, lines = [], [], 0, None
    while k < len(codes) and codes[k]:
        c = codes[k]
        if c in (0xFFF9, 0xFFFA):
            lines = [[lines[-1][0] if lines else "big", []]]  # only FFFE ends the small letters, a new column doesn't
            page.append((c == 0xFFFA, codes[k + 1], lines))
            k += 1
        elif c == 0xFFFB:
            out.append(page)
            page, lines = [], None
        elif c == 0xFFFC:
            lines[-1][0] = "small"
        elif c == 0xFFFD:
            lines[-1][0] = "sheet"
        elif c == 0xFFFE:
            lines.append(["big", []])
        else:
            wide = 16 if lines[-1][0] == "small" else 20  # spaces are kept as minus their pixels
            lines[-1][1].append(-wide if c == 0xFFFF else -wide // 2 if c == 0xFFF8 else c)
        k += 1
    if page:
        out.append(page)
    return out, k


def picture(page, sheets, widths=None):
    im = np.zeros((480, 320), np.uint8)
    for side, _, lines in page:
        y = 56 if widths else 16  # ours starts one line down by code (gfx/staff.py, TOP), the original by an empty line
        for kind, codes in lines:
            x = 160 if side else 20
            low = y + 4 if kind == "small" else y
            for c in codes:
                if c < 0:
                    x -= c
                    continue
                sort = "narrow" if 10000 < c < 20000 else kind
                g, w, h = SIZES[sort]
                n = c - 10001 if sort == "narrow" else c - 1
                part = sheets[g][n * h:n * h + h, :w]     # 1 = ink, 15 = paper, 0 = transparent
                part = np.where(part, 15 - part, 0).astype(np.uint8)
                view = im[low:low + h, x:x + w]
                np.maximum(view, part[:view.shape[0], :view.shape[1]], out=view)
                x += widths[sort][n] if widths else w  # noqa: the end card has its own width
            y += 40
    return im


def main():
    _, main_, where = gfx.loaded()
    layout, _ = pages(arc.payload(main_, *where[34, 0]))
    if sys.argv[1:2] == ["list"]:
        for k, page in enumerate(layout):
            for side, wait, lines in page:
                print(k, "R" if side else "L", wait, " / ".join(f"{kind[0]}{codes}" for kind, codes in lines))
        return
    sheets, widths = {g: gfx.Pic(34, g).px for g, _, _ in SIZES.values()}, None
    if "--build" in sys.argv:
        module = gfx.groups()["staff"]
        layout, _ = pages(module.layout())
        sheets, widths = module.sheets()
    folder = Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    for k in range(0, len(layout), 6):
        o = Image.new("L", (3 * 484, 2 * 364), 90)
        for n, page in enumerate(layout[k:k + 6]):
            im = Image.fromarray(255 - picture(page, sheets, widths) * 17).resize((480, 360), Image.LANCZOS)
            o.paste(im, (n % 3 * 484, n // 3 * 364))
        o.save(folder / f"{k:03d}.png")
    print(len(layout), "pages")


if __name__ == "__main__":
    main()
