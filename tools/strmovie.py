"""Put changed frames back into a movie (STR, bitstream version 3) without touching the rest of the picture.

    python -X utf8 tools/strmovie.py [MO00 ...]     -> work/movies/str/MOxx.STR for every movie of tools/movietext.py
    python -X utf8 tools/strmovie.py check          the same movies, decoded: is every frame the one that was drawn?

Only 8x8 blocks with a changed pixel are coded again, with the frame's own quantiser: the change of the picture is added to
the coefficients the block had, so nothing else in it moves. All other blocks keep their bits. Behind a changed stretch
the bits are brought back to the place in the 16-bit word they had (a coefficient in its long form takes 22 bits instead
of 3 to 17), so the patch can copy what follows. Every frame keeps its sectors; their EDC and ECC are made again.

The format: a frame is 16 columns of 15 macroblocks, each Cr, Cb and four Y blocks. Header u16 x 4: size of the decoded
codes / 4 (in steps of 32), 0x3800, quantiser, version. DC: difference / 4 to the last block of its kind, MPEG-1 codes.
AC: MPEG-1 codes, `10` = end of block, 000001 + run (6) + level (10) for the rest. Bits run from the top of u16 words.
"""
import functools
import hashlib
import json
import shutil
import struct
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

import movietext
from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/movies/str"
SECTOR, CHUNK = 2336, 2016
VIDEO = b"\x60\x01"
MOST = 8 * CHUNK            # a frame has eight or nine sectors
KINDS = (0, 1, 2, 2, 2, 2)  # Cr, Cb, Y Y Y Y

# MPEG-1 table B.14 as run, level, code without the sign
AC = """0 1 11|1 1 011|0 2 0100|2 1 0101|0 3 00101|3 1 00111|4 1 00110|1 2 000110|5 1 000111|6 1 000101|7 1 000100|0 4 0000110
2 2 0000100|8 1 0000111|9 1 0000101|0 5 00100110|0 6 00100001|1 3 00100101|3 2 00100100|10 1 00100111|11 1 00100011
12 1 00100010|13 1 00100000|0 7 0000001010|1 4 0000001100|2 3 0000001011|4 2 0000001111|5 2 0000001001|14 1 0000001110
15 1 0000001101|16 1 0000001000|0 8 000000011101|0 9 000000011000|0 10 000000010011|0 11 000000010000|1 5 000000011011
2 4 000000010100|3 3 000000011100|4 3 000000010010|6 2 000000011110|7 2 000000010101|8 2 000000010001|17 1 000000011111
18 1 000000011010|19 1 000000011001|20 1 000000010111|21 1 000000010110|0 12 0000000011010|0 13 0000000011001
0 14 0000000011000|0 15 0000000010111|1 6 0000000010110|1 7 0000000010101|2 5 0000000010100|3 4 0000000010011
5 3 0000000010010|9 2 0000000010001|10 2 0000000010000|22 1 0000000011111|23 1 0000000011110|24 1 0000000011101
25 1 0000000011100|26 1 0000000011011|0 16 00000000011111|0 17 00000000011110|0 18 00000000011101|0 19 00000000011100
0 20 00000000011011|0 21 00000000011010|0 22 00000000011001|0 23 00000000011000|0 24 00000000010111|0 25 00000000010110
0 26 00000000010101|0 27 00000000010100|0 28 00000000010011|0 29 00000000010010|0 30 00000000010001|0 31 00000000010000
0 32 000000000011000|0 33 000000000010111|0 34 000000000010110|0 35 000000000010101|0 36 000000000010100
0 37 000000000010011|0 38 000000000010010|0 39 000000000010001|0 40 000000000010000|1 8 000000000011111
1 9 000000000011110|1 10 000000000011101|1 11 000000000011100|1 12 000000000011011|1 13 000000000011010
1 14 000000000011001|1 15 0000000000010011|1 16 0000000000010010|1 17 0000000000010001|1 18 0000000000010000
6 3 0000000000010100|11 2 0000000000011010|12 2 0000000000011001|13 2 0000000000011000|14 2 0000000000010111
15 2 0000000000010110|16 2 0000000000010101|27 1 0000000000011111|28 1 0000000000011110|29 1 0000000000011101
30 1 0000000000011100|31 1 0000000000011011"""
DC = (("00", "01", "10", "110", "1110", "11110", "111110", "1111110", "11111110"),
      ("100", "00", "01", "101", "110", "1110", "11110", "111110", "1111110"))
ZIGZAG = np.array(sorted(range(64), key=lambda k: (k // 8 + k % 8, (k // 8 if (k // 8 + k % 8) % 2 else k % 8))))
QUANT = np.array([2, 16, 19, 22, 26, 27, 29, 34, 16, 16, 22, 24, 27, 29, 34, 37, 19, 22, 26, 27, 29, 34, 34, 38, 22, 22, 26, 27,
                  29, 34, 37, 40, 22, 26, 27, 29, 32, 35, 40, 48, 26, 27, 29, 32, 35, 40, 48, 58, 26, 27, 29, 34, 38, 46, 56, 69,
                  27, 29, 35, 38, 46, 56, 69, 83])[ZIGZAG]
COS = np.array([[np.cos((2 * x + 1) * u * np.pi / 16) * (0.5 if u else np.sqrt(0.125)) for x in range(8)] for u in range(8)])


@functools.cache
def codes():
    """({(run, level): (bits, length)}, [by the next 17 bits: (length, run, level); run -1 = end, -2 = long form])"""
    write, read = {}, [None] * (1 << 17)

    def put(code, what):
        n = int(code, 2) << 17 - len(code)
        read[n:n + (1 << 17 - len(code))] = [(len(code), *what)] * (1 << 17 - len(code))

    for item in AC.replace("\n", "|").split("|"):
        run, size, code = item.split()
        for sign in "01":
            level = -int(size) if sign == "1" else int(size)
            write[int(run), level] = int(code + sign, 2), len(code) + 1
            put(code + sign, (int(run), level))
    put("10", (-1, 0))
    put("000001", (-2, 0))
    return write, read


@functools.cache
def dc_codes():
    """for chroma and luma: ({difference / 4: (bits, length)}, [by the next 16 bits: (length, difference / 4)])"""
    out = []
    for table in DC:
        write, read = {}, [None] * (1 << 16)
        for size, code in enumerate(table):
            for v in range(1 << size):
                value = v if size and v >> size - 1 else v - (1 << size) + 1
                n = len(code) + size
                bits = int(code, 2) << size | v
                write[value] = bits, n
                read[bits << 16 - n:bits + 1 << 16 - n] = [(n, value)] * (1 << 16 - n)
        out.append((write, read))
    return out


class Bits:
    """A bitstream to read from: `whole` is one long number, for cutting out stretches."""

    def __init__(self, data):
        data = np.frombuffer(data[:len(data) & ~1], "<u2").astype(">u2").tobytes()
        self.size = 8 * len(data)
        self.whole = int.from_bytes(data, "big")
        b = np.frombuffer(data + bytes(4), np.uint8).astype(np.uint32)
        self.window = (b[:-3] << 24 | b[1:-2] << 16 | b[2:-1] << 8 | b[3:]).tolist()

    def cut(self, a, b):
        return self.whole >> self.size - b & (1 << b - a) - 1, b - a


def parse(data, blocks=1440):
    """([(start, start of AC, end, kind, DC, [(run, level)])], end of the last block) of a frame behind its header."""
    bits = Bits(data)
    window, (_, ac), dc = bits.window, codes(), dc_codes()
    pos, last, out = 0, [0, 0, 0], []
    for n in range(blocks):
        kind = KINDS[n % 6]
        start = pos
        length, diff = dc[kind == 2][1][window[pos >> 3] >> 16 - (pos & 7) & 0xFFFF]
        pos += length
        last[kind] += 4 * diff
        middle, found = pos, []
        while True:
            length, run, level = ac[window[pos >> 3] >> 15 - (pos & 7) & 0x1FFFF]
            pos += length
            if run == -1:
                break
            if run == -2:
                v = window[pos >> 3] >> 16 - (pos & 7) & 0xFFFF
                pos += 16
                run, level = v >> 10, (v & 0x3FF ^ 0x200) - 0x200
            found.append((run, level))
        out.append((start, middle, pos, kind, last[kind], found))
    return out, pos, bits


def coefficients(block, quantiser):
    """The 64 values of a block, in zigzag order, as an orthonormal transform has them."""
    _, _, _, _, dc, found = block
    out, k = np.zeros(64), 0
    out[0] = dc * 2
    for run, level in found:
        k += run + 1
        out[k] = level * QUANT[k] * quantiser / 8
    return out


def quantised(values, quantiser, dead):
    """(DC, [(run, level)]) of 64 values in zigzag order. dead: levels below it are dropped (0.5 = plain rounding)."""
    dc = int(np.clip(np.round(values[0] / 8), -128, 127)) * 4
    raw = values * 8 / (QUANT * quantiser)
    level = np.where(np.abs(raw) < dead, 0, np.round(raw)).clip(-511, 511).astype(int)
    found, before = [], 0
    for k in np.flatnonzero(level[1:]) + 1:
        found.append((int(k - before - 1), int(level[k])))
        before = k
    return dc, found


def long_form(run, level):
    return 1 << 16 | run << 10 | level & 0x3FF, 22


def aligned(pieces, spots, need):
    """Write some coefficients of `spots` (indexes of pieces: (bits, length, run, level)) in the long form, so that the
    pieces get `need` bits longer, modulo 16. False if there are too few."""
    best = {0: ()}
    for i in spots:
        extra = 22 - pieces[i][1]
        if extra <= 0:
            continue
        for have, used in list(best.items()):
            if (new := (have + extra) % 16) not in best:
                best[new] = (*used, i)
        if need in best:
            for k in best[need]:
                pieces[k] = (*long_form(*pieces[k][2:]), *pieces[k][2:])
            return True
    return False


def encode(data, changes, dead=0.5):
    """The frame `data` (header and all) with `changes` = {block number: 64 values in zigzag order to add}."""
    _, magic, quantiser, version = struct.unpack_from("<4H", data)
    if (magic, version) != (0x3800, 3):
        raise ValueError(f"not a frame of version 3: {magic:X} {version}")
    blocks, end, bits = parse(data[8:])
    write, dc_write = codes()[0], dc_codes()
    pieces, done, last, count = [], 0, [0, 0, 0], 0   # done: bits written
    spots, copied = [], 0                             # long-form candidates since the last long copy; where the copy began

    def put(value, length, *more):
        nonlocal done
        pieces.append((value, length, *more))
        done += length

    def copy(a, b):
        """An unchanged stretch; a long one goes back to its old place in the word first."""
        nonlocal done, spots
        if b > a:
            if b - a > 256 and (need := (a - done) % 16):
                before = sum(p[1] for p in pieces[spots[0]:]) if spots else 0
                if spots and aligned(pieces, spots, need):
                    done += sum(p[1] for p in pieces[spots[0]:]) - before
            if b - a > 256:
                spots = []
            put(*bits.cut(a, b))

    old = [0, 0, 0]
    for n, block in enumerate(blocks):
        start, middle, stop, kind, dc, found = block
        if n in changes:
            copy(copied, start)
            new, found = quantised(coefficients(block, quantiser) + changes[n], quantiser, dead)
            put(*dc_write[kind == 2][0][(new - last[kind]) // 4])
            for run, level in found:
                if (run, level) in write:
                    spots.append(len(pieces))
                    put(*write[run, level], run, level)
                else:
                    put(*long_form(run, level))
            put(2, 2)
            last[kind] = new
            copied = stop
        else:
            if last[kind] != old[kind]:                # the block before it had another DC: only this code changes
                copy(copied, start)
                put(*dc_write[kind == 2][0][(dc - last[kind]) // 4])
                copied = middle
            last[kind] = dc
        old[kind] = dc
        count += len(found) + 2
    tail = min(bits.size, end + 10)                    # ten ones end the frame
    copy(copied, tail)
    room = -done % 16
    whole = 0
    for value, length, *_ in pieces:
        whole = whole << length | value
    raw = (whole << room).to_bytes((done + room) // 8, "big")
    raw = np.frombuffer(raw, ">u2").astype("<u2").tobytes()
    raw += bytes(-len(raw) % 4)                        # the sizes in the original movies are multiples of four
    return struct.pack("<4H", decoded_size(count), magic, quantiser, version) + raw


def decoded_size(count):
    """First word of the header: the decoded codes (u16 each) in units of 4 bytes, up to the next 32."""
    return -(-count // 64) * 32


# ---------------------------------------------------------------------------------------------------- pictures
def changes(old, new):
    """{block number: change of its 64 values} between two pictures (240 x 256 x 3)."""
    diff = new.astype(float) - old.astype(float)
    if not diff.any():
        return {}
    r, g, b = diff[..., 0], diff[..., 1], diff[..., 2]
    y = 0.299 * r + 0.587 * g + 0.114 * b
    cr, cb = (r - y) / 1.402, (b - y) / 1.772
    small = [c.reshape(120, 2, 128, 2).mean((1, 3)) for c in (cr, cb)]
    out = {}
    for m in range(240):
        x, top = m // 15, m % 15
        if not diff[16 * top:16 * top + 16, 16 * x:16 * x + 16].any():
            continue
        parts = [c[8 * top:8 * top + 8, 8 * x:8 * x + 8] for c in small]
        parts += [y[16 * top + 8 * j:16 * top + 8 * j + 8, 16 * x + 8 * i:16 * x + 8 * i + 8] for j in (0, 1) for i in (0, 1)]
        for k, part in enumerate(parts):
            if np.abs(part).max() > 0.25:
                out[6 * m + k] = (COS @ part @ COS.T).reshape(64)[ZIGZAG]
    return out


@functools.cache
def _crc():
    out = []
    for n in range(256):
        for _ in range(8):
            n = n >> 1 ^ (0xD8018001 if n & 1 else 0)
        out.append(n)
    return np.array(out, np.uint32)


@functools.cache
def _double():
    """x -> 2x and the inverse of x -> 3x in the field of the CD's error correction."""
    two = np.array([x << 1 ^ (0x11D if x & 0x80 else 0) for x in range(256)], np.uint8)
    back = np.zeros(256, np.uint8)
    back[np.arange(256) ^ two] = np.arange(256)
    return two, back


def sign(sectors):
    """New EDC and ECC for an array of form 1 sectors, 2336 bytes each (subheader, data, EDC, ECC)."""
    crc, table = np.zeros(len(sectors), np.uint32), _crc()
    for k in range(2056):
        crc = crc >> 8 ^ table[(crc ^ sectors[:, k]) & 0xFF]
    for k in range(4):
        sectors[:, 2056 + k] = crc >> 8 * k & 0xFF
    two, back = _double()
    # the parity runs over header + sector, with the four header bytes as zeros
    whole = np.zeros((len(sectors), 4 + SECTOR), np.uint8)
    whole[:, 4:] = sectors
    for major, minor, step, stride, at in ((86, 24, 2, 86, 2076 - 12), (52, 43, 86, 88, 2248 - 12)):
        size = major * minor
        for m in range(major):
            index = (m >> 1) * step + (m & 1)
            a = b = np.zeros(len(sectors), np.uint8)
            for _ in range(minor):
                v = whole[:, index]
                index += stride
                if index >= size:
                    index -= size
                a = two[a ^ v]
                b = b ^ v
            a = back[two[a] ^ b]
            whole[:, at + m] = a
            whole[:, at + major + m] = a ^ b
    sectors[:] = whole[:, 4:]


# ---------------------------------------------------------------------------------------------------- movies
def frames(data):
    """{frame: [sector numbers]} of a movie file."""
    out = {}
    for i in range(len(data) // SECTOR):
        if data[i * SECTOR + 8:i * SECTOR + 10] == VIDEO:
            out.setdefault(struct.unpack_from("<I", data, i * SECTOR + 16)[0], []).append(i)
    return out


def coded(data, sectors):
    return b"".join(data[i * SECTOR + 40:i * SECTOR + 40 + CHUNK] for i in sectors)


def _one(job):
    n, old, original, drawn = job
    a, b = (np.asarray(Image.open(p).convert("RGB")) for p in (original, drawn))
    what = changes(a, b)
    for dead in (0.5, 0.75, 1, 1.5, 2, 3, 4, 6, 8):
        new = encode(old, what, dead)
        if len(new) <= MOST:
            return n, new, len(what), dead
    raise ValueError(f"frame {n}: {len(new)} bytes, there is room for {MOST}")


def rebuild(movie):
    """The bytes of a movie with the frames of tools/movietext.py in it."""
    data = bytearray(movietext.source(movie).read_bytes())
    drawn = sorted((movietext.OUT / "en" / movie).glob("*.png"))
    where, before = frames(data), movietext.frames(movie)
    jobs = [(int(p.stem), coded(data, where[int(p.stem)]), before / p.name, p) for p in drawn]
    touched, blocks, worst = [], 0, 0.5
    with ProcessPoolExecutor(8) as pool:
        for n, new, count, dead in pool.map(_one, jobs, chunksize=8):
            blocks, worst = blocks + count, max(worst, dead)
            sectors = where[n]
            size, new4 = len(new), new.ljust(len(sectors) * CHUNK, b"\0")
            for k, i in enumerate(sectors):
                at = i * SECTOR + 8
                struct.pack_into("<I", data, at + 12, size)
                data[at + 20:at + 28] = new[:8]
                data[at + 32:at + 32 + CHUNK] = new4[k * CHUNK:k * CHUNK + CHUNK]
                touched.append(i)
    rows = np.frombuffer(data, np.uint8).reshape(-1, SECTOR)
    part = rows[touched]
    sign(part)
    rows[touched] = part
    return bytes(data), f"{movie}: {len(jobs)} frames, {blocks} of {1440 * len(jobs)} blocks coded again, dead zone up to {worst}"


def built(movie, log=print):
    """The path of the finished movie; made again when the original, the titles or this file change."""
    kept = OUT / f"{movie}.STR"
    parts = [Path(__file__), Path(movietext.__file__), ROOT / "tools/gfx.py", *sorted((ROOT / "fonts").glob("*.ttf"))]
    key = hashlib.sha1(b"".join(hashlib.sha1(p.read_bytes()).digest() for p in [*parts, movietext.source(movie)])).hexdigest()
    note = kept.with_suffix(".json")
    if kept.exists() and note.exists() and json.loads(note.read_text())["key"] == key:
        if hashlib.sha1(kept.read_bytes()).hexdigest() == json.loads(note.read_text())["sha1"]:
            return kept
    for m in {"MO32", movie}:
        movietext.frames(m)
    log(movietext.draw(movie))
    data, text = rebuild(movie)
    log(text)
    OUT.mkdir(parents=True, exist_ok=True)
    kept.write_bytes(data)
    note.write_text(json.dumps({"key": key, "sha1": hashlib.sha1(data).hexdigest()}))
    return kept


def movies():
    return sorted(movietext.ROWS.values())


def check(movie):
    """Decode the finished movie with ffmpeg: changed frames against the drawing, the others against the original."""
    folder = OUT / f"{movie}_frames"
    folder.mkdir(parents=True, exist_ok=True)
    raw = folder / "a.2352"
    subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/str2352.py", str(built(movie)), str(raw)], check=True,
                   capture_output=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "psxstr", "-i", str(raw), "-an", "-fps_mode", "passthrough",
                    str(folder / "%04d.png")], check=True)
    raw.unlink()
    drawn = {int(p.stem): p for p in (movietext.OUT / "en" / movie).glob("*.png")}
    bad, worst = [], (0, 0)
    pictures = sorted(folder.glob("*.png"))
    before = movietext.frames(movie)
    if len(pictures) != len(list(before.glob("*.png"))):
        bad.append(f"{movie}: {len(pictures)} frames")
    for p in pictures:
        n = int(p.stem)
        a = np.asarray(Image.open(p).convert("RGB"), int)
        b = np.asarray(Image.open(drawn.get(n, before / p.name)).convert("RGB"), int)
        if n not in drawn:
            if (a != b).any():
                bad.append(f"{movie}: frame {n} was not to change")
            continue
        off = np.abs(a - b)
        same = (np.asarray(Image.open(before / p.name).convert("RGB"), int) == b).all(2)  # not drawn on
        rows = same.reshape(15, 16, 16, 16).all((1, 3)).repeat(16, 0).repeat(16, 1)
        if off[rows].any():
            bad.append(f"{movie}: frame {n} changed outside the text")
        error = float(off[~rows].mean()) if (~rows).any() else 0
        worst = max(worst, (error, n))
        if error > 12:
            bad.append(f"{movie}: frame {n} is {error:.1f} off its drawing")
    shutil.rmtree(folder)
    print("\n".join([*bad[:10], f"{movie}: {len(drawn)} frames, worst {worst[0]:.1f} (frame {worst[1]}); " + (f"{len(bad)} bad" if bad else "ok")]))
    return bad


def main(argv):
    if argv[:1] == ["check"]:
        with ProcessPoolExecutor(5) as pool:
            return int(any(list(pool.map(check, argv[1:] or movies()))))
    for m in argv or movies():
        print(built(m).relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
