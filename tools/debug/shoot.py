"""Boot named scenes side by side and put their last frames on one sheet: a quick look at a build.

    python -X utf8 tools/debug/shoot.py CUE OUT SCENE[:VAR=LUA[,VAR=LUA]]... [--zoom 2] [--cols 2] [--frames 9000]
        e.g. shoot.py build/marker_disc1.cue work/qa/m story_05 status_00 "battle_01:KEYS_AFTER='6 start;60 -'"

Each scene is a cold boot through warp.lua (OUT/<scene>/). Prints what failed; the sheet is OUT/sheet.png. Exit 1 on a miss.
"""
import argparse
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from skill import SKILL  # noqa: E402


def boot(cue, out, spec, frames):
    scene, _, rest = spec.partition(":")
    folder = os.path.join(out, scene)
    args = [sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "emu.py"), cue, "--out", folder,
            "--script", os.path.join(ROOT, "tools", "debug", "warp.lua"), "--var", f"SCENE='{scene}'", "--var", "STOP=1",
            "--frames", str(frames), "--timeout", "55"]
    for v in filter(None, rest.split(",")):
        args += ["--var", v]
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    log = os.path.join(folder, "log.txt")
    text = open(log, encoding="utf-8", errors="replace").read() if os.path.exists(log) else ""
    shots = sorted(f for f in os.listdir(folder) if f.endswith(".png")) if os.path.isdir(folder) else []
    good = r.returncode == 0 and f"SCENE_OK {scene}" in text
    if not good:
        print(f"{scene}: exit {r.returncode}, {'not reached' if text else 'no log'}\n{(r.stdout + r.stderr)[-400:]}")
    shot = "final.png" if "final.png" in shots else shots[-1] if shots else None
    return good, os.path.join(folder, shot) if shot else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cue")
    ap.add_argument("out")
    ap.add_argument("scenes", nargs="+")
    ap.add_argument("--zoom", default="2")
    ap.add_argument("--cols", default="2")
    ap.add_argument("--frames", type=int, default=9000)
    a = ap.parse_args()
    if not os.path.isfile(a.cue):
        sys.exit(f"{a.cue} does not exist: build it first")
    known = {ln.split("\t")[0] for d in (1, 2) for ln in open(os.path.join(ROOT, "tools", "debug", f"scenes_disc{d}.tsv"), encoding="utf-8")}
    unknown = [s for s in (x.partition(":")[0] for x in a.scenes) if s not in known]
    if unknown:
        sys.exit(f"no scene {', '.join(unknown)}: the names are in tools/debug/scenes_disc1.tsv and scenes_disc2.tsv")
    with ThreadPoolExecutor(8) as ex:
        done = list(ex.map(lambda s: boot(a.cue, a.out, s, a.frames), a.scenes))
    shots = [s for _, s in done if s]
    if shots:
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "sheet.py"), *shots, "--cols", a.cols,
                        "--zoom", a.zoom, "--out", os.path.join(a.out, "sheet.png")])
    return 0 if all(g for g, _ in done) else 1


if __name__ == "__main__":
    sys.exit(main())
