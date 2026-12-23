"""Does the build write only where it may? The discs in build/ against the originals; docs/ranges.tsv says what may change.

    python -X utf8 tools/ranges.py       exit 1 if anything else changed

The discs: only the sectors of the program, of MAIN.TIM and the video sectors of the movies listed. The program: only the
addresses listed. The archive: every file that isn't listed is still found through the index, byte for byte; the index is
read from the built program, so a wrong entry shows here too.
"""
import csv
import re
import struct
import sys
from pathlib import Path

import numpy as np

import arc
import disc
from skill import SKILL

sys.path.append(str(Path(SKILL) / "scripts"))
import romdiff  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LIST = ROOT / "docs/ranges.tsv"
SECTOR = 2352
VIDEO = 0x60, 0x01  # the first two bytes of a video sector's data


def allowed():
    """(ranges of the program file, {(group, number)} of the archive, {movie names})"""
    program, files, movies = [], set(), set()
    with open(LIST, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            if not row["why"]:
                raise ValueError(f"{LIST.name}: {row['where']} has no reason")
            if row["what"] == "program":
                a, b = (int(x, 16) for x in row["where"].split("-"))
                program.append(range(arc.off(a), arc.off(b) + 1))
            elif row["what"] == "archive":
                group, numbers = row["where"].split("/")
                for part in numbers.split(","):
                    a, _, b = part.partition("-")
                    files |= {(int(group), k) for k in range(int(a), int(b or a) + 1)}
            elif row["what"] == "movie":
                movies.add(row["where"])
            else:
                raise ValueError(f"{LIST.name}: {row['what']}")
    return program, files, movies


def image(path):
    return np.memmap(path, np.uint8, "r").reshape(-1, SECTOR)


def movie_sectors(n):
    """{name: (first sector, sectors)} of the movies of disc n, from the root directory."""
    a = image(ROOT / f"rom/Gate Keepers (Japan) (Disc {n}).bin")
    raw = a[16, 24:24 + 2048].tobytes()
    at, size = struct.unpack_from("<I", raw, 158)[0], struct.unpack_from("<I", raw, 166)[0]
    root = a[at:at + size // 2048, 24:24 + 2048].tobytes()
    out = {}
    for m in re.finditer(rb"MO\d\d\.STR;1", root):
        entry = m.start() - 33
        out[m.group()[:4].decode()] = (struct.unpack_from("<I", root, entry + 2)[0],
                                       struct.unpack_from("<I", root, entry + 10)[0] // 2048)
    return out


def check_disc(n, movies):
    """(problems, program, archive) of one built disc."""
    a, b = image(ROOT / f"rom/Gate Keepers (Japan) (Disc {n}).bin"), image(ROOT / f"build/gatekeepers_en_disc{n}.bin")
    if a.shape != b.shape:
        return [f"disc {n}: {len(b)} sectors, was {len(a)}"], b"", b""
    where = {k: v for k, v in movie_sectors(n).items() if k in movies}
    may = np.zeros(len(a), bool)
    may[arc.EXE_LBA[n]:arc.EXE_LBA[n] + arc.EXE_SECTORS] = True
    may[arc.MAIN_LBA:arc.MAIN_LBA + arc.MAIN_SECTORS] = True
    for at, count in where.values():
        may[at:at + count] = (a[at:at + count, 24:26] == VIDEO).all(1)
    bad, touched = [], set()
    for i in range(0, len(a), 4096):
        for k in np.flatnonzero((a[i:i + 4096] != b[i:i + 4096]).any(1)) + i:
            touched |= {m for m, (at, count) in where.items() if at <= k < at + count}
            if not may[k]:
                bad.append(f"disc {n}: sector {k} changed")
            elif (a[k, :24] != b[k, :24]).any():
                bad.append(f"disc {n}: sector {k} has another header")
    bad += [f"disc {n}: {m} is listed but the same as before" for m in sorted(set(where) - touched)]
    program = b[arc.EXE_LBA[n]:arc.EXE_LBA[n] + arc.EXE_SECTORS, 24:24 + 2048].tobytes()
    return bad, program, b[arc.MAIN_LBA:arc.MAIN_LBA + arc.MAIN_SECTORS, 24:24 + 2048].tobytes()


def check_program(old, new, ranges):
    return [f"program: {x}" for x in romdiff.check(old, new, ranges, [])[0]]


def check_archive(old, new, files):
    """old, new: (program, archive)."""
    a, b = ({(g, i): arc.payload(o[1], s, n) for g, i, _, s, n in arc.entries(o[0], len(o[1]) // 2048)} for o in (old, new))
    if a.keys() != b.keys():
        return [f"archive: other files in the index: {sorted(a.keys() ^ b.keys())[:10]}"]
    bad = [f"archive: file {g}/{i} changed" for g, i in a if (g, i) not in files and a[g, i] != b[g, i]]
    return bad + [f"archive: {g}/{i} is listed but the same as before" for g, i in sorted(files) if a.get((g, i)) == b.get((g, i))]


def main():
    program, files, movies = allowed()
    exe, data, _ = arc.load()
    bad, built = [], []
    for n in disc.PROGRAM:
        more, *pair = check_disc(n, movies)
        bad += more
        built.append(pair)
    if built[0] != built[1]:
        bad.append("the two discs hold different programs or archives")
    if len(built[0][0]) == len(exe):
        bad += check_program(exe, built[0][0], program) + check_archive((exe, data), built[0], files)
    print("\n".join([*bad[:20], f"ranges: {len(program)} in the program, {len(files)} archive files, {len(movies)} movies; "
                     + (f"{len(bad)} problems" if bad else "ok, nothing else changed")]))
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
