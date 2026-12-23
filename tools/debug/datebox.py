"""Does the box with date and place stay the same through each whole story scene?

    python -X utf8 tools/debug/datebox.py [--only story_24]

Its cells are looked up once and shown for hundreds of messages; when their slots are used for other letters, it turns to
garbage late in a long scene. Reads the shots of `viewer.py all --marker|--build --shots`: the viewer changes neither date
nor place, so every shot of a scene that has the box must show the same letters. Exit 1 when one differs.
"""
import argparse
import collections
import glob
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATE, PLACE = (22, 33, 19, 79), (39, 50, 19, 91)  # top, bottom, left, right
DARK, PAPER = 80, 140


def scene(folder):
    """(scene, shots with the box, [names of the shots that differ from most])."""
    seen = {}
    for f in sorted(glob.glob(os.path.join(folder, "t_*.png"))):
        im = np.asarray(Image.open(f).convert("L"))
        parts = [im[a:b, c:d] for a, b, c, d in (DATE, PLACE)]
        if all(((p < DARK) | (p > PAPER)).mean() > 0.98 for p in parts):  # the paper is there: not fading, not hidden
            seen[os.path.basename(f)] = b"".join((p < DARK).tobytes() for p in parts)
    if not seen:
        return os.path.basename(folder), 0, []
    usual = collections.Counter(seen.values()).most_common(1)[0][0]
    return os.path.basename(folder), len(seen), [n for n, p in seen.items() if p != usual]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only")
    a = ap.parse_args()
    folders = [f for f in sorted(glob.glob(os.path.join(ROOT, "work", "qa", "viewer", "story_??")))
               if not a.only or os.path.basename(f) in a.only.split(",")]
    with ProcessPoolExecutor(min(10, os.cpu_count() or 4)) as ex:
        rows = list(ex.map(scene, folders))
    for name, n, bad in rows:
        if bad:
            print(f"{name}: {len(bad)} of {n} shots differ, the first is {bad[0]}")
    wrong = sum(len(r[2]) for r in rows)
    print(f"{sum(r[1] for r in rows)} shots with the box in {sum(r[1] > 0 for r in rows)} scenes, {wrong} differ")
    return 1 if wrong or not rows else 0


if __name__ == "__main__":
    sys.exit(main())
