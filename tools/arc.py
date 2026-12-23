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
