"""The staff roll in the game: every page of the built disc 2 against the page gfx/staff.py means to show.

    python -X utf8 tools/debug/rollcheck.py [--keep]      shots in work/qa/roll/ (--keep = judge the ones that are there);
                                                          exit 1 if a page never looked right
The roll runs about 25,000 frames; a page stands two seconds or more.
"""
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools")]
import gfx  # noqa: E402
import staff  # noqa: E402
from skill import SKILL  # noqa: E402

OUT = ROOT / "work/qa/roll"
SHIFT = 24            # rows the game's picture stands lower than tools/staff.py's
EVERY, CARD = 40, 75  # frames between shots; the last page is the end card, a picture that fades in


def ink(path):
    """How dark each pixel is against the page, 0..1."""
    a = np.asarray(Image.open(path).convert("L"), float)
    if a.shape != (480, 320):
        return None
    paper = np.median(a)
    return np.roll((paper - a) / paper, -SHIFT, 0).clip(0, 1) if paper > 60 else None


def main(argv):
    if "--keep" not in argv:
        shutil.rmtree(OUT, ignore_errors=True)
        r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"),
                            str(ROOT / "build/gatekeepers_en_disc2.cue"), "--out", str(OUT), "--script",
                            str(ROOT / "tools/debug/warp.lua"), "--var", "SCENE='staff_roll_end'", "--var", "STOP=1",
                            "--frames", "32000", "--shot-every", str(EVERY)], capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            return f"emulator: {r.returncode} {(r.stdout + r.stderr)[-300:]}"
    module = gfx.groups()["staff"]
    layout, _ = staff.pages(module.layout())
    sheets, widths = module.sheets()
    shots = [(p, a) for p in sorted(OUT.glob("f0*.png")) if (a := ink(p)) is not None]
    small = np.stack([a.reshape(120, 4, 80, 4).mean((1, 3)) for _, a in shots])
    bad, worst, at = [], 0, 0
    for n, page in enumerate(layout[:CARD]):
        want = staff.picture(page, sheets, widths) / 15
        if not want.any():
            continue
        far = np.abs(small[at:] - want.reshape(120, 4, 80, 4).mean((1, 3))).sum((1, 2))
        best = at + int(far.argmin())
        shot = shots[best][1]
        used = np.maximum(want, shot) > 0.3
        off = float(np.abs(want - shot)[used].mean())
        worst = max(worst, off)
        if off > 0.25:
            bad.append(f"page {n}: {off:.2f} off in the closest shot, {shots[best][0].name}")
        else:
            at = best
    print("\n".join([*bad, f"staff roll in the game: {len(shots)} shots, worst page {worst:.2f}; "
                     + (f"{len(bad)} pages wrong" if bad else "ok")]))
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
