"""Build the English discs: `python -X utf8 build.py [1] [2]` -> build/gatekeepers_en_disc<N>.bin + .cue.

The dumps are checked against rom.sha1, unpacked once (tools/disc.py), and packed again with the program and MAIN.TIM
taken from make(). Both discs hold the same program and archive, so one pair serves both. No edits exist yet: the output
is byte-identical to the dumps, and tests/test_identity.py keeps the path without edits that way.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import arc
import check_rom
import disc


def edits():
    """The English archive files, {(group, index): payload}."""
    return {}


def make(new):
    """(program, MAIN.TIM) with the archive files `new` put in."""
    exe, data, _ = arc.load()
    return arc.pack(exe, data, new)


def write(n, exe, data, image):
    return disc.pack(n, {disc.PROGRAM[n]: exe, "MAIN.TIM": data}, image)


if __name__ == "__main__":
    discs = [int(a) for a in sys.argv[1:] if a in ("1", "2")]
    if len(discs) != len(sys.argv) - 1:
        sys.exit("usage: build.py [1] [2]")
    check_rom.check()
    game = make(edits())
    for n in discs or [1, 2]:
        print(write(n, *game, ROOT / f"build/gatekeepers_en_disc{n}.bin").relative_to(ROOT))
