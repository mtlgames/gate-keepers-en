"""Build the English discs: `python -X utf8 build.py [1] [2] [--marker]` -> build/gatekeepers_en_disc<N>.bin + .cue.

The dumps are checked against rom.sha1, unpacked once (tools/disc.py), and packed again with the program and MAIN.TIM
taken from make(). Both discs hold the same program and archive, so one pair serves both. tools/insert.py puts the
English in with the subtitles (tools/subs.py), tools/gfx.py the redrawn graphics, tools/strmovie.py the five movies with
text in the picture (ffmpeg; about a minute the first time, then kept in work/movies/str). --marker builds
build/marker_disc<N> instead: every text shows its id and fills its box.
build/gatekeepers_en_discs.sha1 names both discs as they are now; tools/qa_all.py ties the visual QA to it.
"""
import hashlib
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
import strmovie


def make(new, exe=None):
    """(program, MAIN.TIM) with the archive files `new` put in. exe = the changed program, else the original."""
    original, data, _ = arc.load()
    return arc.pack(exe or original, data, new)


def write(n, exe, data, image, movies=()):
    """movies: paths of changed MOxx.STR; those this disc doesn't have are left out."""
    tree = disc.unpack(n) / "tree"
    films = {p.name: p.read_bytes() for p in movies if (tree / p.name).exists()}
    return disc.pack(n, {disc.PROGRAM[n]: exe, "MAIN.TIM": data, **films}, image)


def source(marker=False):
    """(program, MAIN.TIM, paths of the changed movies) made from the source as it is now; tools/built.py compares the
    discs in build/ with it. ValueError if something doesn't fit."""
    program, new, problems = insert.edits(marker)
    if problems:
        raise ValueError("\n".join([*problems[:40], f"{len(problems)} texts don't fit; nothing built"]))
    movies = []
    if not marker:
        with ThreadPoolExecutor(2) as ex:
            for n in (1, 2):
                disc.unpack(n)
            strmovie.movietext.frames("MO32")  # the credits of MO00 are drawn on its pictures
            movies = list(ex.map(strmovie.built, strmovie.movies()))
        program = bytearray(program)
        pictures = gfx.edits(program)
        if both := set(pictures) & set(new):
            raise ValueError(f"text and graphics both change {sorted(both)}")
        new |= pictures
    return *make(new, bytes(program)), movies


def sha1(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


def main(args):
    discs = [int(a) for a in args if a in ("1", "2")] or [1, 2]
    marker = "--marker" in args
    if len(args) != len([a for a in args if a in ("1", "2", "--marker")]):
        return "usage: build.py [1] [2] [--marker]"
    check_rom.check()
    try:
        *game, movies = source(marker)
    except ValueError as x:
        return str(x)
    name = "marker" if marker else "gatekeepers_en"
    with ThreadPoolExecutor(2) as ex:
        for image in ex.map(lambda n: write(n, *game, ROOT / f"build/{name}_disc{n}.bin", movies), discs):
            print(image.relative_to(ROOT))
    if not marker:
        images = [p for n in (1, 2) if (p := ROOT / f"build/{name}_disc{n}.bin").exists()]
        lines = [f"{sha1(p)} {p.name}\n" for p in images]
        (ROOT / f"build/{name}_discs.sha1").write_text("".join(lines), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
