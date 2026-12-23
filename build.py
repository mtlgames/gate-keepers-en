"""Build the English discs: `python -X utf8 build.py [1] [2]` -> build/gatekeepers_en_disc<N>.bin + .cue.

The dumps are checked against rom.sha1 first. No edits exist yet, so each output is a plain copy of its dump;
phase 3 replaces copy_disc() with the mkpsxiso unpack/repack.
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import check_rom


def copy_disc(n):
    out = ROOT / "build" / f"gatekeepers_en_disc{n}.bin"
    out.parent.mkdir(exist_ok=True)
    shutil.copyfile(ROOT / "rom" / f"Gate Keepers (Japan) (Disc {n}).bin", out)
    out.with_suffix(".cue").write_text(
        f'FILE "{out.name}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n', encoding="ascii")
    return out


if __name__ == "__main__":
    discs = [int(a) for a in sys.argv[1:]] or [1, 2]
    if not set(discs) <= {1, 2}:
        sys.exit("usage: build.py [1] [2]")
    check_rom.check()
    for n in discs:
        print(copy_disc(n).relative_to(ROOT))
