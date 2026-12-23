"""Compare the viewer's shots with what the font should have drawn: every line of every message, pixel by pixel.

    python -X utf8 tools/debug/boxpixels.py --marker | --build [--only story_05,battle_01] [--show 5]

Needs the shots of `viewer.py all --marker|--build --shots` (work/qa/viewer). Both message boxes write in rows of 12
pixels from the same corner. A line is right when its letters are dark and every pixel between them is not. Prints the
lines that no shot shows like that and exits 1 when there are any. Lines with a battle counter are left out: the value
isn't known here. So is insert.NARRATION: the narration of an ending, which the viewer can only show in a box. Scene
epilogue_alone has it: 13 lines from (46, 42), grey; compared once by hand, all right.
"""
import argparse
import glob
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "debug"))
import entext  # noqa: E402
import insert  # noqa: E402
import viewer  # noqa: E402

LEFT, TOP, ROW, ROWS = 68, 188, 12, 3  # where both boxes start to write
DARK = 80                              # ink is darker than this, both boxes are lighter
RIGHT = 0.995                          # share of pixels: the box's page mark may touch a letter

def picture(line):
    """The letters of one line as rows of True (ink)."""
    out, pen = np.zeros((11, 400), bool), 0
    for name, plain in entext.pieces(line):
        for c in entext.codes(entext.NAMES[name] if name else plain):
            advance, rows = entext.font()[c]
            for y, bits in enumerate(rows):
                for x in range(8):
                    out[y, pen + x] |= bool(bits >> x & 1)
            pen += advance
    return out[:, :max(pen - 1, 1)]


def scene(args):
    """(scene, lines checked, [(id, row, best share, line)] of those not seen)."""
    name, texts, original = args
    found = {}
    for f in glob.glob(os.path.join(ROOT, "work", "qa", "viewer", name, "t_*.png")):
        id_ = re.match(r"t_([0-9A-F]+)", os.path.basename(f))[1]
        if name.startswith("battle"):  # taken when the next line starts, with this one still in the box
            ids = [f"{int(id_, 16) - 1:07X}", id_]
        else:
            ids = [original.get(id_, id_)]
        ink = None
        for i in ids:
            rows = [x for x in re.split(r"\[(?:nl|opt)\]", texts.get(i, ""))]
            for k, line in enumerate(rows):
                if not line.strip() or re.search(r"\[w\d\]", line):
                    continue
                if ink is None:
                    ink = np.asarray(Image.open(f).convert("L")) < DARK
                want = picture(line)
                for row in range(ROWS):
                    part = ink[TOP + ROW * row:TOP + ROW * row + 11, LEFT:LEFT + want.shape[1]]
                    if part.shape == want.shape:
                        found[i, k] = max(found.get((i, k), 0), float((part == want).mean()))
    want = [(i, k, line) for i, t in texts.items() for k, line in enumerate(re.split(r"\[(?:nl|opt)\]", t))
            if line.strip() and not re.search(r"\[w\d\]", line)]
    return name, len(want), [(i, k, round(found.get((i, k), 0), 3), line) for i, k, line in want if found.get((i, k), 0) < RIGHT]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build", action="store_const", const="build", dest="image")
    ap.add_argument("--marker", action="store_const", const="marker", dest="image")
    ap.add_argument("--only")
    ap.add_argument("--show", type=int, default=5)
    a = ap.parse_args()
    if not a.image:
        ap.error("--marker or --build")
    texts = insert.messages(a.image == "marker")
    original = {v: k for k, v in viewer.moved_ids(a.image).items()}
    skip = {insert.NARRATION,*viewer.skips()}
    jobs = [(name, {i: t for i, t in d.items() if i not in skip}, original) for name, d in texts.items()
            if d and (not a.only or name in a.only.split(","))]
    lines = missing = 0
    with ProcessPoolExecutor(min(10, os.cpu_count() or 4)) as ex:
        for name, total, left in ex.map(scene, sorted(jobs, key=lambda j: -len(j[1]))):
            lines += total
            missing += len(left)
            if left:
                print(f"{name}: {len(left)} of {total} lines not seen")
                for i, k, share, line in left[:a.show]:
                    print(f"   {i} line {k + 1} {share} {line!r}")
    print(f"{lines - missing}/{lines} lines drawn as they should be")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
