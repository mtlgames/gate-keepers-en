"""The game's file index: tables in the EXE that point into MAIN.TIM by disc time (see docs/re/archive.md).

Loader 8001AF50(group, index): 8001ADA0 picks the table for the group (jump table 800127F0, 42 groups), then
entry = table + index*4 = BCD minute, second, frame, sector count. LBA = msf - 150; MAIN.TIM starts at LBA 0x17.

    python -X utf8 tools/arc.py list            # group, index, entry address, LBA, sectors, first bytes, kind
    python -X utf8 tools/arc.py unpack [OUT]    # every file to work/arc/<group>/<index>.bin
"""
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXE_LBA, EXE_SECTORS = {1: 0x19C8A, 2: 0x1581E}, 381  # SLPS_022.46 / SLPS_022.47, the same bytes
MAIN_SECTORS = 18418
BASE, HEAD = 0x80010000, 0x800
JUMP, GROUPS, DEFAULT = 0x800127F0, 42, 0x8001AF2C
TABLES_END = 0x800C2790  # upper bound; tables() stops at the first entry that is not a time inside MAIN.TIM
MAIN_LBA = 0x17
FREE = 9532, 9791  # first and last + 1 of the filler sectors no index entry points to


def off(addr):
    return addr - BASE + HEAD


def bcd(b):
    return (b >> 4) * 10 + (b & 15) if b >> 4 < 10 and b & 15 < 10 else None


def lba(entry):
    m, s, f = (bcd(x) for x in entry[:3])
    if None in (m, s, f) or s > 59 or f > 74:
        return None
    return (m * 60 + s) * 75 + f - 150


def tables(exe):
    """group -> address of its entry table, read out of the switch in 8001ADA0."""
    out = {}
    for g in range(GROUPS):
        case, = struct.unpack_from("<I", exe, off(JUMP) + g * 4)
        if case == DEFAULT:
            continue
        w = struct.unpack_from("<4I", exe, off(case))
        lui = next(x for x in w if x >> 16 == 0x3C02)
        add = next(x for x in w if x >> 16 == 0x2442)
        lo = add & 0xFFFF
        out[g] = ((lui & 0xFFFF) << 16) + (lo - 0x10000 if lo & 0x8000 else lo)
    return out


def entries(exe, main_sectors):
    """[(group, index, entry address, sector in MAIN.TIM, sectors)] in table order."""
    t = tables(exe)
    starts = sorted(set(t.values())) + [TABLES_END]
    out = []
    for g, a in sorted(t.items()):
        end = starts[starts.index(a) + 1]
        for i in range((end - a) // 4):
            e = exe[off(a) + i * 4:off(a) + i * 4 + 4]
            n = lba(e)
            if n is None or not MAIN_LBA <= n < MAIN_LBA + main_sectors or not e[3]:
                break
            out.append((g, i, a + i * 4, n - MAIN_LBA, e[3]))
    return out


def read(disc, start, count):
    """Data of `count` Mode 2 Form 1 sectors from a dump (2352-byte sectors, 2048 data bytes after a 24-byte header)."""
    with open(ROOT / f"rom/Gate Keepers (Japan) (Disc {disc}).bin", "rb") as f:
        f.seek(start * 2352)
        raw = f.read(count * 2352)
    return b"".join(raw[i + 24:i + 2072] for i in range(0, len(raw), 2352))


def load(disc=1):
    exe, main = read(disc, EXE_LBA[disc], EXE_SECTORS), read(disc, MAIN_LBA, MAIN_SECTORS)
    return exe, main, entries(exe, MAIN_SECTORS)


def msf(sector):
    """Index time (3 BCD bytes) of a sector of MAIN.TIM: the inverse of lba()."""
    n = sector + MAIN_LBA + 150
    return bytes(x // 10 << 4 | x % 10 for x in (n // 4500, n // 75 % 60, n % 75))


def payload(data, start, count):
    """A file without its trailer: every file is its data, one FF, then zeros to the end of its last sector."""
    d = data[start * 2048:(start + count) * 2048].rstrip(b"\0")
    if d[-1:] != b"\xff":
        raise ValueError(f"sector {start}: no FF after the data")
    return d[:-1]


def pack(exe, data, new):
    """(program, MAIN.TIM) with the files `new` = {(group, index): payload} put in.

    A file that still fits stays where it is. A longer one moves to the filler (FREE) and gets a new index entry. Some
    entries share one file (42 of 795): a change to one is a change for all of them.
    """
    ents = entries(exe, len(data) // 2048)
    where = {(g, i): (s, n) for g, i, _, s, n in ents}
    files = {}
    for key, d in new.items():
        if files.setdefault(where[key], d) != d:
            raise ValueError(f"file {key} shares its sectors with another entry that got different data")
    exe, out, (free, end) = bytearray(exe), bytearray(data), FREE
    for (start, count), d in sorted(files.items()):
        need = len(d) // 2048 + 1  # the FF always fits in the last sector
        at, size = start, count
        if need > count:
            names = [k for k, v in where.items() if v == (start, count)]
            if need > 255:
                raise ValueError(f"file {names} needs {need} sectors, the index can hold 255")
            if free + need > end:
                raise ValueError(f"file {names} needs {need} sectors, {end - free} are free")
            at, size, free = free, need, free + need
            for g, i, a, s, n in ents:
                if (s, n) == (start, count):
                    exe[off(a):off(a) + 4] = msf(at) + bytes((size,))
        out[at * 2048:(at + size) * 2048] = (d + b"\xff").ljust(size * 2048, b"\0")
    return bytes(exe), bytes(out)


def main(argv):
    exe, data, ents = load()
    if argv[:1] == ["unpack"]:
        out = pathlib.Path(argv[1] if len(argv) > 1 else ROOT / "work/arc")
        for g, i, _, s, n in ents:
            p = out / f"{g:02d}" / f"{i:03d}.bin"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data[s * 2048:(s + n) * 2048])
        print(len(ents), "files")
        return
    for g, i, a, s, n in ents:
        print(f"{g:2d} {i:3d} {a:08x} sec {s:5d} n {n:3d} {data[s * 2048:s * 2048 + 16].hex(' ')}")
    # coverage of MAIN.TIM
    seen = bytearray(len(data) // 2048)
    for *_, s, n in ents:
        seen[s:s + n] = b"\1" * n
    gaps, i = [], 0
    while i < len(seen):
        if seen[i]:
            i += 1
            continue
        j = i
        while j < len(seen) and not seen[j]:
            j += 1
        gaps.append((i, j - i, any(data[i * 2048:j * 2048])))
        i = j
    print("tables", {g: hex(a) for g, a in tables(exe).items()})
    print("entries", len(ents), "gaps", gaps)


if __name__ == "__main__":
    main(sys.argv[1:])
