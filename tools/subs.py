"""Subtitles for what is only spoken: voice/lines.json, its rules, the files asm/subs.asm draws from, and their test.

    python -X utf8 tools/subs.py            the list is complete, every line has English that fits its box and its time
    python -X utf8 tools/subs.py --built    also: every line is in the discs in build/ (part of phase 7's check)
    python -X utf8 tools/subs.py show MO05  one source as start, end, speaker, Japanese, English
    python -X utf8 tools/subs.py sheet      work/movies/subs.png: every line as the game gets it

voice/lines.json: `sources` has every movie and every story clip that plays without a message (tools/voice.py silent),
each with the place where the game plays it (`script`, `after`: id of the text before it, "" = the start) or with the
reason why it has no lines (`silent`). `entries`: one per subtitle, seconds from the start of the movie or clip, `end` =
when it leaves the screen. How they were made and how they are drawn: docs/re/voice.md. tools/batches.py checks, reviews
and exports them like the rest of the script. tools/insert.py puts files() into the archive.
"""
import functools
import json
import struct
import sys
from collections import namedtuple
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import arc
import gfx

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "voice/lines.json"
KIND = "voice"
WIDTH, LINES = 240, 2  # tools/batches.py: what to aim at, in pixels of the game's own letters; the test is wrap()
FASTEST = 20           # letters a second; 15 is comfortable
SHORTEST = 0.9         # seconds on the screen
FPS, SECTORS = 15, 150  # frames of a movie and sectors of a disc in a second
RAW, DATA = 2352, 24   # sector of a disc image, where its data starts

# The files, in the order of the index in asm/subs_data.asm: the game's table of movies, then the partner endings
ORDER = [f"MO{n:02d}" for n in (*range(7), *range(14, 33))] + [f"A9-{n:03X}" for n in range(0x176, 0x17E)]
FONT, SPACING = "SairaExtraCondensed-SemiBold", 0.4
ROWS, ROW = 32, 15     # rows of a line's picture (two lines of text, one bit each in a word), from one line to the next
# top: first row on the screen; width: most pixels. A movie has 256 columns on a screen 320 wide; an ending has 304 x 216
# pixels, and its sprite stands in the middle
Style = namedtuple("Style", "top size xscale width")
MOVIE, ENDING = Style(190, 16, 0.92, 220), Style(150, 16, 1.12, 250)


def load():
    return json.loads(FILE.read_text(encoding="utf-8"))


def style(source):
    return MOVIE if source.startswith("MO") else ENDING


def wrap(text, how):
    """The English as at most LINES balanced lines, `[nl]` where the writer forced a break; ValueError if it can't fit."""
    letters = gfx.font(FONT, how.size * 4)

    def width(line):
        return round(sum(letters.getlength(ch) / 4 + SPACING for ch in line) * how.xscale)

    if "[nl]" in text:
        out = text.split("[nl]")
    elif width(text) <= how.width:
        out = [text]
    else:
        words = text.split(" ")
        cuts = [(" ".join(words[:k]), " ".join(words[k:])) for k in range(1, len(words))]
        out = min(cuts, key=lambda c: max(map(width, c)), default=(text,))
    if len(out) > LINES or max(map(width, out)) > how.width:
        raise ValueError(f"{max(map(width, out))} pixels in {len(out)} lines, a subtitle has {LINES} x {how.width}")
    return list(out)


def problem(entry, text):
    """Why this English can't be the subtitle of this line, or None (tools/batches.py asks)."""
    try:
        wrap(text, style(entry["source"]))
    except ValueError as x:
        return str(x)
    speed = len(text.replace("[nl]", " ")) / (entry["end"] - entry["start"])
    return f"{speed:.0f} letters a second, at most {FASTEST}" if speed > FASTEST else None


# ---------------------------------------------------------------------------------------------------- drawing
def letters(line, how):
    """The letters of a line 0..1, ROW rows: 12 above the foot and 3 for tails, all that size 16 needs."""
    f = gfx.font(FONT, how.size * 4)
    im = Image.new("L", (int(sum(f.getlength(ch) + 4 * SPACING for ch in line)) + 8, 8 * how.size), 0)
    pen, d = 4.0, ImageDraw.Draw(im)
    for ch in line:
        d.text((pen, 6 * how.size), ch, font=f, fill=255, anchor="ls")
        pen += f.getlength(ch) + 4 * SPACING
    im = im.crop((0, 6 * how.size - 48, im.width, 6 * how.size + 12))
    return np.asarray(im.resize((round(im.width / 4 * how.xscale), ROW), Image.LANCZOS)) / 255


@functools.cache
def picture(text, how):
    """The lines of a text as ROWS x 256 pixels: 0 nothing, 1 black, 2 grey, 3 white. Letters with a black edge."""
    face = np.zeros((ROWS, 256))
    lines = wrap(text, how)
    for k, line in enumerate(lines):
        m = letters(line, how)
        x, y = 128 - m.shape[1] // 2, 1 + ROW * (k + LINES - len(lines))  # one line stands in the lower place
        face[y:y + m.shape[0], x:x + m.shape[1]] = np.maximum(face[y:y + m.shape[0], x:x + m.shape[1]], m)
    edge = np.zeros_like(face)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            edge = np.maximum(edge, np.roll(face, (dy, dx), (0, 1)))
    return np.select([face > 0.66, face > 0.33, edge > 0.33], [3, 2, 1], 0).astype(np.uint8)


def strips(pic):
    """A picture as asm/subs.asm reads it: 16 strips of 16 columns, each the rows it has as a bit mask, then the rows."""
    out = b""
    for s in range(16):
        words = (pic[:, 16 * s:16 * s + 16].astype(np.uint32) << np.arange(0, 32, 2, dtype=np.uint32)).sum(1)
        used = [r for r in range(ROWS) if words[r]]
        out += struct.pack(f"<{1 + len(used)}I", sum(1 << r for r in used), *(int(words[r]) for r in used))
    return out


def unstrips(d, at):
    pic = np.zeros((ROWS, 256), np.uint8)
    for s in range(16):
        mask, = struct.unpack_from("<I", d, at)
        at += 4
        for r in range(ROWS):
            if mask >> r & 1:
                word, = struct.unpack_from("<I", d, at)
                pic[r, 16 * s:16 * s + 16] = [word >> 2 * k & 3 for k in range(16)]
                at += 4
    return pic


def span(entry, after=None):
    """(first, last) of a line: frames of a movie, counted from 1, or sectors of a clip. `after`: the next line's first."""
    if entry["source"].startswith("MO"):
        first, last = int(entry["start"] * FPS) + 1, round(entry["end"] * FPS)
    else:
        first, last = round(entry["start"] * SECTORS), round(entry["end"] * SECTORS)
    return first, min(last, after - 1) if after else last


def pack(source, entries):
    """The archive file of one source."""
    how, head, body = style(source), [], b""
    for k, e in enumerate(entries):
        after = span(entries[k + 1])[0] if k + 1 < len(entries) else None
        head.append((*span(e, after), 8 + 8 * len(entries) + len(body)))
        body += strips(picture(e["en"], how))
    return struct.pack("<4H", len(entries), ROWS, how.top, 0) + b"".join(struct.pack("<HHI", *h) for h in head) + body


def unpack(d):
    """[(first, last, picture)] of an archive file."""
    n = struct.unpack_from("<H", d)[0]
    return [(a, b, unstrips(d, at)) for a, b, at in (struct.unpack_from("<HHI", d, 8 + 8 * k) for k in range(n))]


@functools.cache
def files():
    """{number in ORDER: archive file} of every source that has lines."""
    entries = load()["entries"]
    mine = {s: [e for e in entries if e["source"] == s] for s in ORDER}
    return {k: pack(s, mine[s]) for k, s in enumerate(ORDER) if mine[s]}


def sheet(out):
    pics = [(s, p) for k, d in files().items() for s in [ORDER[k]] for _, _, p in unpack(d)]
    grey = np.array([110, 0, 128, 240], np.uint8)
    rows = -(-len(pics) // 4)
    big = np.full((rows * (ROWS + 4), 4 * 264), 110, np.uint8)
    for k, (_, p) in enumerate(pics):
        y, x = k // 4 * (ROWS + 4), k % 4 * 264
        big[y:y + ROWS, x:x + 256] = grey[p]
    Image.fromarray(big).save(out)


# ---------------------------------------------------------------------------------------------------- checks
def expected():
    """Every movie of the two discs and every silent story clip."""
    import voice
    movies = {p.stem for d in (1, 2) for p in (ROOT / f"work/disc{d}/tree").glob("MO*.STR")}
    return movies | {f"A9-{n:03X}" for _, _, n in voice.silent()}


def covered(entries):
    """Lines drawn in the same rows and frames as a title that is part of the movie's picture (tools/movietext.py)."""
    import movietext
    out = []
    for source, titles in movietext.TITLES.items():
        mine, how = [e for e in entries if e["source"] == source and e.get("en")], style(source)
        for k, e in enumerate(mine):
            first, last = span(e, span(mine[k + 1])[0] if k + 1 < len(mine) else None)
            for t in titles:
                if first > t[1] or last < t[0]:
                    continue
                ours = {how.top + int(r) for r in np.flatnonzero(picture(e["en"], how).any(1))}
                if ours & set(np.flatnonzero(movietext.lettering(t[6])[1].any(1)).tolist()):
                    out.append(f"{e['id']}: frames {max(first, t[0])}-{min(last, t[1])} have {t[6][-1][3]!r} in the same rows")
    return out


def incomplete(doc):
    out, sources, entries = [], doc["sources"], doc["entries"]
    want = expected()
    out += [f"{s}: not listed" for s in sorted(want - set(sources))] + [f"{s}: not in the game" for s in sorted(set(sources) - want)]
    out += [f"{s}: the engine has no number for it" for s in sorted(want - set(ORDER))]
    if len({e["id"] for e in entries}) != len(entries):
        out.append("an id stands twice")
    for name, s in sources.items():
        mine = [e for e in entries if e["source"] == name]
        if bool(mine) == bool(s.get("silent")):
            out.append(f"{name}: " + ("has lines and a reason to have none" if mine else "no lines and no reason"))
        if mine and "script" not in s:
            out.append(f"{name}: no place in the story")
        for a, b in zip(mine, mine[1:]):
            if b["start"] < a["end"]:
                out.append(f"{b['id']}: starts before {a['id']} ends")
        out += [f"{e['id']}: on the screen for less than {SHORTEST} s" for e in mine if e["end"] - e["start"] < SHORTEST]
        out += [f"{e['id']}: no speaker" for e in mine if not e.get("speaker")]
    out += [f"{e['id']}: source {e['source']} is not listed" for e in entries if e["source"] not in sources]
    for e in entries:
        why = problem(e, e["en"]) if e.get("en") else "no English"
        if why:
            out.append(f"{e['id']}: {why}")
    return out if out else covered(entries)  # a line that doesn't fit has no picture


def stream(image, name):
    """The 2336-byte sectors of a file in the root folder of a disc image."""
    with open(image, "rb") as f:
        def sectors(lba, size):
            f.seek(lba * RAW)
            raw = f.read((size + 2047) // 2048 * RAW)
            return [raw[i + 16:i + RAW] for i in range(0, len(raw), RAW)]

        root = sectors(16, 2048)[0][DATA - 16 + 156:]
        lba, size = struct.unpack_from("<I", root, 2)[0], struct.unpack_from("<I", root, 10)[0]
        for s in sectors(lba, size):
            d, p = s[DATA - 16:DATA - 16 + 2048], 0
            while p < 2048 and d[p]:
                if d[p + 33:p + 33 + d[p + 32]].split(b";")[0].decode("ascii", "replace") == name:
                    return sectors(*(struct.unpack_from("<I", d, p + k)[0] for k in (2, 10)))
                p += d[p]
    raise SystemExit(f"{image}: no {name}")


def pictures(sectors):
    """{frame number from 1: its coded data} of a movie."""
    out = {}
    for s in sectors:
        if s[8:10] == b"\x60\x01":
            out.setdefault(struct.unpack_from("<I", s, 16)[0], []).append(s[40:2056])
    return {n: b"".join(x) for n, x in out.items()}


def untouched(movie, spans):
    """Problems of a movie on the built discs: `spans` = {label: frames, from 1, that must not be the original ones}."""
    out = []
    for d in 1, 2:
        tree, image = ROOT / f"work/disc{d}/tree/{movie}.STR", ROOT / f"build/gatekeepers_en_disc{d}.bin"
        if not tree.exists():
            continue
        if not image.exists():
            return [f"{movie}: no {image.name}"]
        data = tree.read_bytes()
        old = pictures(data[i:i + 2336] for i in range(0, len(data), 2336))
        new = pictures(stream(image, f"{movie}.STR"))
        for label, frames in spans.items():
            if same := sum(n in old and old[n] == new.get(n) for n in frames):
                out.append(f"{label}: disc {d} shows {same} of its {len(frames)} frames without it")
    return out


def not_built(main):
    """Problems of a disc's MAIN.TIM: the index the game reads must lead to a file with every line, its words and times."""
    out, ours = [], files()
    index = arc.extra_index(ours, len(ORDER))
    if index not in main:
        return ["the index of the subtitle files is not in the build"]
    entries = load()["entries"]
    for k, source in enumerate(ORDER):
        mine = [e for e in entries if e["source"] == source]
        if not mine:
            continue
        at, count = arc.lba(index[4 * k:4 * k + 3]) - arc.MAIN_LBA, index[4 * k + 3]
        lines, want = unpack(main[at * 2048:(at + count) * 2048]), unpack(ours[k])
        for n, e in enumerate(mine):
            if n >= len(lines) or lines[n][:2] != want[n][:2] or not np.array_equal(lines[n][2], want[n][2]):
                out.append(f"{e['id']}: not in the build")
    return out


def main(argv):
    doc = load()
    if argv[:1] == ["show"]:
        for e in doc["entries"]:
            if e["source"] in argv[1:]:
                print(f"{e['id']} {e['start']:6.2f} {e['end']:6.2f} {e['speaker']}: {e['jp']}\n{'':24}{e.get('en', '')}")
        return 0
    if argv[:1] == ["sheet"]:
        sheet(ROOT / "work/movies/subs.png")
        return 0
    bad = incomplete(doc)
    if "--built" in argv:
        for d in 1, 2:
            sectors = stream(ROOT / f"build/gatekeepers_en_disc{d}.bin", "MAIN.TIM")
            bad += [f"disc {d}: {x}" for x in not_built(b"".join(s[8:2056] for s in sectors))]
    spoken = {e["source"] for e in doc["entries"]}
    print("\n".join(bad[:40]))
    print(f"subtitles: {len(doc['entries'])} lines in {len(spoken)} of {len(doc['sources'])} sources, "
          f"{sum(len(d) // 2048 + 1 for d in files().values())} sectors; " + (f"{len(bad)} problems" if bad else "ok"))
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
