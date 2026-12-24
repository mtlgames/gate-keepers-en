"""Every subtitle in the game: plays each movie and partner ending of the built discs from a cold boot, takes a shot of every
line (subs.lua) and compares it with the line's picture, pixel by pixel.

    python -X utf8 tools/debug/subcheck.py [MO05 A9-17B ...] [--jobs 8]   shots in work/qa/subs/<source>/, a sheet of
                                                                          each beside them; exit 1 if a line is missing
"""
import argparse
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools")]
import subs  # noqa: E402
from skill import SKILL  # noqa: E402

OUT = ROOT / "work/qa/subs"
GREY = {1: 0, 2: 128, 3: 240}


def scene(source):
    """(disc, scene of warp.lua) that plays it."""
    if source.startswith("A9"):
        return 2, f"epilogue_{int(source[3:], 16) - 0x176}"
    n = int(source[2:])
    if n < 2:
        return 1, ("option_movie_play", "battle_00")[n]
    return 1 if n < 21 else 2, f"movie_{n if n < 7 else n - 7:02d}"


def differs(shot, pic, source):
    """Part of the line's pixels that have another colour in the shot."""
    x, y = (0, subs.MOVIE.top) if source.startswith("MO") else (8 + 24, 12 + subs.ENDING.top)
    a = np.asarray(Image.open(shot).convert("RGB"), int)[y:y + subs.ROWS, x:x + 256]
    want = np.vectorize(lambda v: GREY.get(v, 0))(pic)
    return float((np.abs(a - want[..., None]).max(2) > 24)[pic > 0].mean())


def play(source, data, discs):
    disc, name = scene(source)
    out = OUT / source
    shutil.rmtree(out, ignore_errors=True)
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"),
                        str(ROOT / discs / f"gatekeepers_en_disc{disc}.cue"), "--out", str(out),
                        "--script", str(ROOT / "tools/debug/warp.lua"), "--script", str(ROOT / "tools/debug/subs.lua"),
                        "--var", f"SCENE='{name}'", "--var", f"HEAD={int.from_bytes(data[8:12], 'little')}",
                        "--frames", "18000"], capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    bad, shots = [], []
    if r.returncode:
        bad.append(f"{source}: emulator {r.returncode} {(r.stdout + r.stderr)[-200:]}")
    for k, (_, _, pic) in enumerate(subs.unpack(data)):
        shot = out / f"line_{k:02d}.png"
        if not shot.exists():
            bad.append(f"{source}: line {k + 1} never shown")
            continue
        shots.append(shot)
        if (part := differs(shot, pic, source)) > 0.01:
            bad.append(f"{source}: line {k + 1}: {part:.0%} of its pixels differ")
    if shots:
        big = Image.new("RGB", (4 * 324, -(-len(shots) // 4) * 244), (255, 0, 255))
        for k, s in enumerate(shots):
            big.paste(Image.open(s).convert("RGB").resize((320, 240), Image.LANCZOS), (k % 4 * 324, k // 4 * 244))
        big.save(OUT / f"{source}.png")
    log = (out / "log.txt").read_text(encoding="utf-8", errors="replace") if (out / "log.txt").exists() else ""
    end = re.search(r"SUBS (all|end).*", log)
    return bad, f"{source}: {len(shots)} lines shown; {end.group(0) if end else 'the file was never loaded'}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sources", nargs="*")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--discs", default="build", help="folder of the discs, e.g. build/next while build/ is being played")
    a = ap.parse_args()
    todo = {subs.ORDER[k]: d for k, d in subs.files().items() if not a.sources or subs.ORDER[k] in a.sources}
    if set(a.sources) - set(todo):
        return f"no lines: {sorted(set(a.sources) - set(todo))}"
    problems = []
    longest_first = sorted(todo, key=lambda s: -subs.unpack(todo[s])[-1][1] * (4 if s.startswith("MO") else 0.4))
    with ThreadPoolExecutor(a.jobs) as pool:
        for bad, text in pool.map(lambda s: play(s, todo[s], a.discs), longest_first):
            print("\n".join([text, *bad]), flush=True)
            problems += bad
    print(f"subtitles in the game: {len(problems)} problems" if problems else "subtitles in the game: ok")
    return int(bool(problems))


if __name__ == "__main__":
    sys.exit(main())
