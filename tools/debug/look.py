"""Shots of scenes of our build, from a cold boot, joined into one picture: to look at redrawn graphics in the game.

    python -X utf8 tools/debug/look.py save_ask load_files ... [--original] [--disc 2] [--zoom 1.5] [--out work/g/look.png]
                                       [--var LEVEL=60] [--keys 'KEYS_AFTER']
Scene names: `python -X utf8 tools/debug/look.py --list` (the names of warp.lua). Runs up to six emulators side by side.
"""
import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402


def shot(cue, scene, extra, folder):
    out = folder / re.sub(r"\W", "_", scene)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    args = [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), str(cue), "--out", str(out), "--script",
            str(ROOT / "tools/debug/warp.lua"), "--var", f"SCENE='{scene}'", "--var", "STOP=1", "--frames", "9000"]
    for v in extra:
        args += ["--var", v]
    r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    shots = sorted(out.glob("*.png"), key=lambda p: p.stat().st_mtime)
    return scene, shots[-1] if shots else None, (r.stdout + r.stderr)[-400:]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--original", action="store_true")
    ap.add_argument("--disc", type=int, default=1)
    ap.add_argument("--zoom", type=float, default=1.5)
    ap.add_argument("--columns", type=int, default=3)
    ap.add_argument("--var", action="append", default=[])
    ap.add_argument("--out", default=str(ROOT / "work/g/look.png"))
    a = ap.parse_args()
    if a.list:
        rows = (ROOT / f"tools/debug/scenes_disc{a.disc}.tsv").read_text(encoding="utf-8").splitlines()
        print(" ".join(r.split("\t")[0] for r in rows if r and not r.startswith("#")))
        return 0
    cue = (ROOT / f"rom/Gate Keepers (Japan) (Disc {a.disc}).cue" if a.original
           else ROOT / f"build/gatekeepers_en_disc{a.disc}.cue")
    folder = ROOT / "work/qa/look" / ("original" if a.original else "build")
    with ThreadPoolExecutor(6) as pool:
        got = list(pool.map(lambda s: shot(cue, s, a.var, folder), a.scenes))
    w, h = int(320 * a.zoom), int(240 * a.zoom)
    rows = -(-len(got) // a.columns)
    sheet = Image.new("RGB", (min(len(got), a.columns) * (w + 4), rows * (h + 14)), (90, 0, 90))
    for k, (scene, png, log) in enumerate(got):
        x, y = k % a.columns * (w + 4), k // a.columns * (h + 14)
        ImageDraw.Draw(sheet).text((x + 2, y + 1), scene, fill=(255, 255, 255))
        if png:
            sheet.paste(Image.open(png).convert("RGB").resize((w, h), Image.LANCZOS if a.zoom < 2 else Image.NEAREST), (x, y + 13))
        if not png or "SCENE_OK" not in log:
            print(f"{scene}: {log.strip()[-250:]}")
    sheet.save(a.out)
    print(a.out, sheet.size)
    return 0 if all(p for _, p, _ in got) else 1


if __name__ == "__main__":
    sys.exit(main())
