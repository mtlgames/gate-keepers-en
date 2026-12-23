"""Speech of the game as WAV files, for transcribing and timing: movies, and single clips of the XA files.

    python -X utf8 tools/voice.py movies [MO02 ...]        -> work/voice/MO02.wav (44.1 kHz as on the disc)
    python -X utf8 tools/voice.py clips DISC [FIRST LAST]  -> work/voice/xa1/0189.wav: the numbers `A9` takes
    python -X utf8 tools/voice.py channels FILE            -> work/voice/OPT_XA/00.wav: each channel of an XA file whole
    python -X utf8 tools/voice.py silent                   story clips that play with no message behind them

A story clip n (`A9 n`, 80067E6C) is entry n - 0xBD of archive file 30/0 (stories 1-26) or 30/1 (27 on), six bytes:
u8 channel, u8 0, u16 start / 32, u16 length / 32, in sectors of XA.XA. Needs ffmpeg and the unpacked discs.
"""
import struct
import subprocess
import sys
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import arc
import scn
from skill import SKILL

sys.path.append(str(Path(SKILL) / "scripts"))
import str2352  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/voice"
SECTOR = 2336
FIRST = 0xBD
MESSAGE = 0xB1


def tree(name):
    for disc in 1, 2:
        p = ROOT / f"work/disc{disc}/tree/{name}"
        if p.exists():
            return p
    raise SystemExit(f"{name}: not unpacked (tools/disc.py)")


def to_wav(sectors, out):
    """`sectors`: 2336-byte sectors of one stream."""
    out.parent.mkdir(parents=True, exist_ok=True)
    raw = out.with_suffix(".2352")
    raw.write_bytes(str2352.convert(sectors))
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "psxstr", "-i", str(raw), "-vn", str(out)], check=True)
    finally:
        raw.unlink()
    with wave.open(str(out)) as w:
        return w.getnframes() / w.getframerate()


def channel(data, n, start=0, end=None):
    end = len(data) // SECTOR if end is None else end
    cut = (data[i * SECTOR:(i + 1) * SECTOR] for i in range(start, end))
    return b"".join(s for s in cut if s[1] == n and s[2] & 4)


def table(disc):
    exe, main, entries = arc.load(disc)
    s, n = next((s, n) for g, i, _, s, n in entries if (g, i) == (30, disc - 1))
    d = arc.payload(main, s, n)
    return [struct.unpack_from("<BxHH", d, k) for k in range(0, len(d) - 5, 6)]


def clips(disc, first, last):
    data = (ROOT / f"work/disc{disc}/tree/XA.XA").read_bytes()
    rows = table(disc)

    def one(n):
        ch, start, length = rows[n - FIRST]
        cut = channel(data, ch, start * 32, (start + length) * 32)
        return n, ch, start * 32, to_wav(cut, OUT / f"xa{disc}/{n:04d}.wav") if cut else 0

    with ThreadPoolExecutor(8) as pool:
        yield from pool.map(one, range(first, min(last + 1, FIRST + len(rows))))


def silent():
    """(story from 1, offset, clip) of every `A9` with no message before the next jump, end or `A9`."""
    _, ops, files = scn.files()
    out = []
    for i, d in files.items():
        code, _ = scn.decode(d, ops)
        for k, (at, op, args) in enumerate(code):
            if op != 0xA9:
                continue
            for _, later, _ in code[k + 1:]:
                if later == MESSAGE:
                    break
                if later in (0xA9, 0x93, 0xFF, 0x81):
                    out.append((i + 1, at, struct.unpack("<H", bytes(args[:2]))[0]))
                    break
    return out


def main(argv):
    if not argv:
        return __doc__
    what, rest = argv[0], argv[1:]
    if what == "movies":
        names = rest or sorted({p.stem for d in (1, 2) for p in (ROOT / f"work/disc{d}/tree").glob("MO*.STR")})
        for n in names:
            print(n, round(to_wav(tree(n + ".STR").read_bytes(), OUT / f"{n}.wav"), 2))
    elif what == "clips":
        lo, hi = (int(x, 0) for x in rest[1:3]) if len(rest) > 2 else (FIRST, 1 << 16)
        for n, ch, start, secs in clips(int(rest[0]), lo, hi):
            print(f"{n:#x} {n} channel {ch} sector {start} {secs:.2f} s")
    elif what == "channels":
        p = tree(rest[0])
        data = p.read_bytes()
        for n in sorted({data[i + 1] for i in range(0, len(data), SECTOR) if data[i + 2] & 4}):
            print(n, round(to_wav(channel(data, n), OUT / f"{p.stem}/{n:02d}.wav"), 2))
    elif what == "silent":
        for story, at, n in silent():
            print(f"story {story} at {at:#x}: clip {n:#x}")
    else:
        return __doc__
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
