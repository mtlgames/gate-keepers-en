"""Unpack a dump into work/disc<N>/ and pack a new image from it with some files replaced (mkpsxiso).

    python -X utf8 tools/disc.py unpack [1] [2]     # work/disc<N>/layout.xml + tree/ (kept if already there)

pack() never touches tree/: replaced files go to a folder of their own for the run (work/disc<N>/new_*), and a copy of
layout.xml points at them; so two builds can run side by side.
Every file must keep its size. The program finds MAIN.TIM's files by disc time, so nothing may move.
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROGRAM = {1: "SLPS_022.46", 2: "SLPS_022.47"}


def tool(name):
    found = [p for p in (ROOT / "tools/mkpsxiso").rglob(name + "*") if p.is_file() and p.stem == name]
    if not found:
        sys.exit(f"{name} is missing: run the skill's scripts/fetch_emu.py mkpsxiso")
    return found[0]


def run(args, cwd):
    r = subprocess.run([str(a) for a in args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit(f"{args[0].stem} failed ({r.returncode}):\n{r.stdout[-2000:]}{r.stderr[-2000:]}")


def unpack(n):
    """The folder with disc n's files. dumpsxiso writes layout.xml last, so a folder without it is a broken one."""
    out = ROOT / f"work/disc{n}"
    if not (out / "layout.xml").is_file():
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        # "tree" is copied into the XML as given: relative, so that the XML's own folder decides which files are packed
        run([tool("dumpsxiso"), "-x", "tree", "-s", "layout.xml", ROOT / f"rom/Gate Keepers (Japan) (Disc {n}).cue"], out)
    return out


def pack(n, files, image):
    """Write image (.bin, and the .cue beside it) for disc n with files = {name on the disc: bytes} replaced."""
    home, image = unpack(n), Path(image).resolve()
    xml = (home / "layout.xml").read_text(encoding="utf-8")
    # a folder of its own: a build beside the tests once mixed its files with theirs
    new = Path(tempfile.mkdtemp(prefix="new_", dir=home))
    layout = home / f"{new.name}.xml"
    try:
        for name, data in files.items():
            size = (home / "tree" / name).stat().st_size
            if len(data) != size:
                raise ValueError(f"{name}: {len(data)} bytes, must stay {size}: every later file on the disc would move")
            (new / name).write_bytes(data)
            xml, hits = re.subn(f'<file name="{re.escape(name)}" ', f'<file name="{name}" source="{new.name}/{name}" ', xml)
            if hits != 1:
                raise ValueError(f"{name}: {hits} entries in layout.xml")
        layout.write_text(xml, encoding="utf-8")
        image.parent.mkdir(parents=True, exist_ok=True)
        run([tool("mkpsxiso"), "-y", "-o", image, "-c", image.with_suffix(".cue"), layout.name], home)
    finally:
        shutil.rmtree(new, ignore_errors=True)
        layout.unlink(missing_ok=True)
    return image


if __name__ == "__main__":
    if sys.argv[1:2] != ["unpack"] or not set(sys.argv[2:]) <= {"1", "2"}:
        sys.exit(__doc__)
    for disc in sys.argv[2:] or ["1", "2"]:
        print(unpack(int(disc)))
