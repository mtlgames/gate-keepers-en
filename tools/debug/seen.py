"""Which texts stand in which shots: looks for the letters of a text, as the font draws them, in screenshots of the build.

    python -X utf8 tools/debug/seen.py SHOT.png... [--kind command,"turn menu"] [--id 80013534]    # what stands in them

A text counts as seen when every line of it stands in the same shot, in one colour, with none of that colour's pixels
between the letters (at most 2 in 100 of its pixels wrong, for a cursor or a frame that touches a letter). So it proves
that the text was drawn, whole and right, not only that the game read it. tools/tour.py uses it for every text outside
the message boxes; those have tools/debug/boxpixels.py.

Speed: a position is given up at its first wrong pixels, so a line costs a millisecond, not a comparison of the picture.
"""
import argparse
import csv
import functools
import os
import re
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "debug")]
import boxpixels  # noqa: E402
import entext  # noqa: E402
import insert  # noqa: E402

WRONG = 0.02  # share of a line's pixels that may be wrong
FIRST = 24    # pixels that must be right before the rest is counted


@functools.cache
def cells():
    """{group: the box's width in cells} from docs/boxes.tsv."""
    with open(os.path.join(ROOT, "docs", "boxes.tsv"), encoding="utf-8") as f:
        rows = [ln.rstrip("\n").split("\t") for ln in f if ln[0] != "#"]
    return {r[0]: int(r[2]) // entext.CELL for r in rows[1:]}


def entries():
    """[(id, kind, English)] of every text of script/."""
    return [(e["id"], e["kind"], e.get("en") or "") for rows in insert.script().values() for e in rows]


@functools.cache
def lines(kind, text):
    """The lines a box shows, without the blanks around them."""
    out = []
    for part in re.split(r"\[(?:nl|opt)\]|\|", text):
        out += entext.wrap(part.strip(), max(cells().get(kind, 20), 6)) if part.strip() else []
    return [x.strip() for x in out if x.strip()]


@functools.cache
def shape(line):
    """The letters of a line without empty rows, and in which order to look at the pixels: (height, width, [(offset of
    the first ink pixel's row, column, [(row, column, is ink)])] from the left end and from the right end, all ink)."""
    ink = boxpixels.picture(line)
    ink = ink[np.flatnonzero(ink.any(1))[0]:np.flatnonzero(ink.any(1))[-1] + 1]
    ys, xs = np.nonzero(ink)
    ends = []
    for side in (1, -1):
        order = np.argsort(side * xs, kind="stable")
        y0, x0 = int(ys[order[0]]), int(xs[order[0]])
        near = np.argsort(np.abs(np.arange(ink.shape[1]) - x0), kind="stable")[:14]
        spots = [(int(y), int(x), bool(ink[y, x])) for x in near for y in range(ink.shape[0]) if (y, x) != (y0, x0)]
        dark, light = [s for s in spots if s[2]], [s for s in spots if not s[2]]
        ends.append((y0, x0, [s for pair in zip(dark, light) for s in pair][:FIRST]))
    return ink.shape[0], ink.shape[1], ends, ink


def load(path):
    """The shot as one number a pixel."""
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.int32)
    return a[..., 0] << 16 | a[..., 1] << 8 | a[..., 2]


def stands(line, a):
    """Is the line drawn anywhere in the shot?"""
    h, w, ends, ink = shape(line)
    rows, columns = a.shape[0] - h + 1, a.shape[1] - w + 1
    if rows <= 0 or columns <= 0:
        return False
    flat = a.ravel()
    corner = (np.arange(rows)[:, None] * a.shape[1] + np.arange(columns)).ravel()
    for y0, x0, spots in ends:
        at, colour = corner, flat[corner + y0 * a.shape[1] + x0]
        for y, x, dark in spots:
            keep = (flat[at + y * a.shape[1] + x] == colour) == dark
            at, colour = at[keep], colour[keep]
            if not len(at):
                break
        for p, c in zip(at[:200], colour[:200]):
            y, x = divmod(int(p), a.shape[1])
            if ((a[y:y + h, x:x + w] == c) != ink).mean() <= WRONG:
                return True
    return False


def in_shot(path, texts):
    """The ids of `texts` [(id, kind, English)] that stand in the shot."""
    a = load(path)
    known = {}

    def see(line):
        if line not in known:
            known[line] = stands(line, a)
        return known[line]
    return [i for i, kind, text in texts if (ls := lines(kind, text)) and all(see(x) for x in ls)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("shots", nargs="+")
    ap.add_argument("--kind")
    ap.add_argument("--id")
    a = ap.parse_args()
    kinds = next(csv.reader([a.kind])) if a.kind else None
    texts = [e for e in entries() if e[1] not in ("message", "choice", "talk", "retreat") or kinds or a.id]
    texts = [e for e in texts if (not kinds or e[1] in kinds) and (not a.id or e[0] == a.id)]
    by_id = {e[0]: e for e in texts}
    for shot in a.shots:
        got = in_shot(shot, texts)
        print(f"{shot}: {len(got)}")
        for i in got:
            print("  ", *by_id[i])
    return 0


if __name__ == "__main__":
    sys.exit(main())
