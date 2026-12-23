"""String viewer: any text of the game in the game's own message box, by id, from a cold boot (warp.lua, VIEW=1).

    python -X utf8 tools/debug/viewer.py show ID...          # e.g. 1000A10 2010005 800101D4: one shot each
    python -X utf8 tools/debug/viewer.py all [--shots] [--only story_02,battle_01] [--jobs 10]
    python -X utf8 tools/debug/viewer.py ids > strings.tsv   # every id, for textcover.py
        --build   use build/gatekeepers_en_disc1|2.cue (the default is the original discs)

Ids: 1FFOOOO = story file FF (scene story_FF+1), offset OOOO of the message or choice in the file;
     2BB0III = battle BB, line III of its message list; 8001xxxx / 800Cxxxx = address of a string in the program.
`all` plays every story and battle through the viewer, logs each box ("TEXT id") under work/qa/viewer and exits 1 when
an id of the scripts was not shown. A line in tools/debug/viewer_skip.tsv (id, reason) is not expected.
Program strings are drawn in the story box only to read them; their real screens are scenes (scenes_disc1.tsv).
"""
import argparse
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import arc  # noqa: E402
import scn  # noqa: E402
from skill import SKILL  # noqa: E402

OUT = os.path.join(ROOT, "work", "qa", "viewer")
LAST = (26, 29)  # stories and battles 26-29 are played from disc 2


def cue(disc, build):
    name = f"build/gatekeepers_en_disc{disc}.cue" if build else f"rom/Gate Keepers (Japan) (Disc {disc}).cue"
    return os.path.join(ROOT, name)


def battle_lines(d):
    """The battle's message list: numbered talk, then retreat lines, then the two objective texts (docs/re/text.md)."""
    text = re.sub(r"//[^\n]*", "", d.decode("cp932", "replace"))
    return re.findall(r'\d+\s*[.,]\s*\d+\s*[.,]\s*"([^"]*)"', text)


def ids():
    """{scene: [id]}, the messages and choices of every story file and the lines of every battle."""
    exe, table, fs = scn.files()
    out = {}
    for i, d in fs.items():
        got = [p for p, op, _ in scn.decode(d, table)[0] if op in (0xB1, 0xB4)]
        out[f"story_{i + 1:02d}"] = [f"1{i:02X}{p:04X}" for p in got]
    _, main, ents = arc.load()
    for g, i, _, s, n in ents:
        if g == 14:
            lines = battle_lines(main[s * 2048:(s + n) * 2048])
            out[f"battle_{i:02d}"] = [f"2{i:02X}0{k:03X}" for k in range(len(lines))]
    return out


def run(scene, build, *extra, frames=120000, timeout=500, tag=""):
    """Viewer run of one scene. Returns (ids shown, problem or None, output folder)."""
    n = int(scene[-2:])
    out = os.path.join(OUT, scene + tag)
    args = [sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "emu.py"), cue(2 if LAST[0] <= n <= LAST[1] else 1, build),
            "--out", out, "--script", os.path.join(ROOT, "tools", "debug", "warp.lua"), "--var", f"SCENE='{scene}'",
            "--var", "VIEW=1", "--frames", str(frames), "--timeout", str(timeout)]
    for v in extra:
        args += ["--var", v]
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    log = os.path.join(out, "log.txt")
    text = open(log, encoding="utf-8", errors="replace").read() if os.path.exists(log) else ""
    bad = None if "viewer: end" in text else f"exit {r.returncode}, viewer did not reach the end"
    return re.findall(r"^TEXT ([0-9A-F]+)", text, re.M), bad, out


def skips():
    path = os.path.join(ROOT, "tools", "debug", "viewer_skip.tsv")
    rows = [ln.rstrip("\n").split("\t") for ln in open(path, encoding="utf-8") if ln.strip() and ln[0] != "#"]
    out = {}
    for span, reason in rows:
        first, _, last = span.partition("-")
        out.update({f"{x:X}": reason for x in range(int(first, 16), int(last or first, 16) + 1)})
    return out


def show(a):
    def one(x):
        x = x.upper()
        if len(x) == 8:
            got, bad, out = run("story_01", a.build, f"STRINGS='{x}'", "SNAP=1", tag="_" + x)
        else:
            scene = f"story_{int(x[1:3], 16) + 1:02d}" if x[0] == "1" else f"battle_{int(x[1:3], 16):02d}"
            got, bad, out = run(scene, a.build, f"AT={int(x[3:], 16)}", "SNAP=1", tag="_" + x)
        ok = x in got
        print(x, "shown:" if ok else f"NOT SHOWN ({bad})", os.path.relpath(out, ROOT))
        return ok
    with ThreadPoolExecutor(a.jobs) as ex:
        return 0 if all(list(ex.map(one, a.ids))) else 1


def everything(a):
    want = ids()
    skip = skips()
    if a.only:
        want = {k: want[k] for k in a.only.split(",")}
    missing = []

    def one(scene):
        for attempt in (1, 2):  # an emulator that dies under load gets one more try
            got, bad, out = run(scene, a.build, *(["SNAP=1"] if a.shots else []))
            miss = [x for x in want[scene] if x not in got and x not in skip]
            if not miss:
                break
        missing.extend(miss)
        print(f"{scene}: {len(want[scene]) - len(miss)}/{len(want[scene])}" + (f" missing {' '.join(miss[:8])}" if miss else "")
              + (f" ({bad})" if bad else ""), flush=True)

    todo = sorted((s for s in want if want[s]), key=lambda s: -len(want[s]))  # the longest first
    with ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(one, todo))
    total = sum(len(want[s]) for s in todo)
    print(f"{total - len(missing)}/{total} texts shown or listed in viewer_skip.tsv")
    return 1 if missing else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["show", "all", "ids"])
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--shots", action="store_true", help="keep a picture of every box")
    ap.add_argument("--only", help="comma-separated scenes")
    ap.add_argument("--jobs", type=int, default=10)
    a = ap.parse_args()
    if a.cmd == "ids":
        print("\n".join(f"{x}\t{x}" for v in ids().values() for x in v))
        return 0
    return show(a) if a.cmd == "show" else everything(a)


if __name__ == "__main__":
    sys.exit(main())
