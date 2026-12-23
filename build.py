"""Build the English discs: `python -X utf8 build.py [1] [2] [--marker]` -> build/gatekeepers_en_disc<N>.bin + .cue.

The dumps are checked against rom.sha1, unpacked once (tools/disc.py), and packed again with the program and MAIN.TIM
taken from make(). Both discs hold the same program and archive, so one pair serves both. tools/insert.py puts the
English in, tools/gfx.py the redrawn graphics. --marker builds build/marker_disc<N> instead: every text shows its id and fills its box.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import arc
import check_rom
import disc
import gfx
import insert


def make(new, exe=None):
    """(program, MAIN.TIM) with the archive files `new` put in. exe = the changed program, else the original."""
    original, data, _ = arc.load()
    return arc.pack(exe or original, data, new)


def write(n, exe, data, image):
    return disc.pack(n, {disc.PROGRAM[n]: exe, "MAIN.TIM": data}, image)


def main(args):
    discs = [int(a) for a in args if a in ("1", "2")] or [1, 2]
    marker = "--marker" in args
    if len(args) != len([a for a in args if a in ("1", "2", "--marker")]):
        return "usage: build.py [1] [2] [--marker]"
    check_rom.check()
    program, new, problems = insert.edits(marker)
    if problems:
        return "\n".join([*problems[:40], f"{len(problems)} texts don't fit; nothing built"])
    if not marker:
        program = bytearray(program)
        pictures = gfx.edits(program)
        if both := set(pictures) & set(new):
            return f"text and graphics both change {sorted(both)}"
        new |= pictures
    game = make(new, bytes(program))
    name = "marker" if marker else "gatekeepers_en"
    with ThreadPoolExecutor(2) as ex:
        for image in ex.map(lambda n: write(n, *game, ROOT / f"build/{name}_disc{n}.bin"), discs):
            print(image.relative_to(ROOT))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
