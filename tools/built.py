"""Are the discs in build/ made from the source as it is now? Every text, picture, subtitle, movie and the engine.

    python -X utf8 tools/built.py       exit 1 and a list of what differs (part of phase 7's check)

The program, MAIN.TIM and the changed movies are made again in memory, with the build's own code (build.source), and
compared byte by byte with both discs. A difference means a build older than the source, or an error on the way to the
disc: run build.py and look again. Everything else on the discs: tools/ranges.py.
"""
import sys
from pathlib import Path

import numpy as np

import arc
import disc
import ranges
import subs

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
import build  # noqa: E402

DATA = slice(24, 24 + 2048)  # of a sector with a file's data
WHOLE = slice(16, 2352)      # of a movie's sector, as the STR file has it


def runs(want, got, gap=16):
    """[(first, last)] where two byte strings of one length differ; places up to `gap` apart count as one."""
    at = np.flatnonzero(np.frombuffer(want, np.uint8) != np.frombuffer(got, np.uint8))
    return [(int(p[0]), int(p[-1])) for p in np.split(at, np.flatnonzero(np.diff(at) > gap) + 1) if len(p)]


def check_program(want, got):
    if len(want) != len(got):
        return [f"program: {len(got)} bytes, not {len(want)}"]
    return [f"program: {a - arc.HEAD + arc.BASE:08X}-{b - arc.HEAD + arc.BASE:08X} is not what the source gives"
            for a, b in runs(want, got)]


def check_archive(program, want, got, extra=None):
    """`program`: the one made from the source, whose index names the files; `extra`: {number: (sector, sectors)} of ours."""
    if len(want) != len(got):
        return [f"archive: {len(got)} bytes, not {len(want)}"]
    a, b = (np.frombuffer(x, np.uint8).reshape(-1, 2048) for x in (want, got))
    left = set(np.flatnonzero((a != b).any(1)).tolist())
    places = [(g, i, s, n) for g, i, _, s, n in arc.entries(program, len(a))]
    places += [(arc.EXTRA, k, *place) for k, place in (extra or {}).items()]
    bad, named = [], set()
    for g, i, s, n in places:
        if mine := left & set(range(s, s + n)):
            bad.append(f"archive: file {g}/{i} is not what the source gives")
            named |= mine
    return bad + [f"archive: sector {k}, in no file, is not what the source gives" for k in sorted(left - named)]


def check_movie(name, want, got):
    """want: the STR file; got: its sectors on the disc, 2336 bytes each."""
    a = np.frombuffer(want, np.uint8).reshape(-1, got.shape[1])
    if a.shape != got.shape:
        return [f"{name}: {len(got)} sectors, not {len(a)}"]
    count = int((a != got).any(1).sum())
    return [f"{name}: {count} sectors are not what the source gives"] if count else []


def main():
    try:
        program, data, movies = build.source()
    except ValueError as x:
        print(x)
        return 1
    extra, bad, films = arc.extra_places(subs.files()), [], set()
    for n in disc.PROGRAM:
        path = ROOT / f"build/gatekeepers_en_disc{n}.bin"
        if not path.exists():
            bad.append(f"disc {n}: no {path.name}")
            continue
        image, where = ranges.image(path), ranges.movie_sectors(n)
        more = check_program(program, image[arc.EXE_LBA[n]:arc.EXE_LBA[n] + arc.EXE_SECTORS, DATA].tobytes())
        more += check_archive(program, data, image[arc.MAIN_LBA:arc.MAIN_LBA + arc.MAIN_SECTORS, DATA].tobytes(), extra)
        for movie in movies:
            if movie.stem in where:
                at, count = where[movie.stem]
                films.add(movie.stem)
                more += check_movie(movie.stem, movie.read_bytes(), image[at:at + count, WHOLE])
        bad += [f"disc {n}: {x}" for x in more]
    bad += [f"{m.stem}: on neither disc" for m in movies if m.stem not in films]
    print("\n".join([*bad[:20], f"built: program, archive and {len(films)} movies on both discs; "
                     + (f"{len(bad)} differences from the source, run build.py" if bad else "ok, as the source gives them")]))
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
