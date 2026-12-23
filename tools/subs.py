"""Subtitles for what is only spoken: voice/lines.json, its rules, and the test that every line is in the build.

    python -X utf8 tools/subs.py            the list is complete, every line has English that fits its box and its time
    python -X utf8 tools/subs.py --built    also: build.py put every line into the discs (part of phase 7's check)
    python -X utf8 tools/subs.py show MO05  one source as start, end, speaker, Japanese, English

voice/lines.json: `sources` has every movie and every story clip that plays without a message (tools/voice.py silent),
each with the place where the game plays it (`script`, `after`: id of the text before it, "" = the start) or with the
reason why it has no lines (`silent`). `entries`: one per subtitle, seconds from the start of the movie or clip, `end` =
when it leaves the screen. How they were made: docs/re/voice.md. tools/batches.py checks, reviews and exports them like the
rest of the script. Whoever draws them calls wrap() for the lines and record() for the list --built compares.
"""
import json
import struct
import sys
from pathlib import Path

import entext

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "voice/lines.json"
RECORD = ROOT / "build/voice.json"  # {id: the English that the build drew}
KIND = "voice"
WIDTH, LINES = 240, 2  # pixels of the 320 the screen has; the game's own letters
FASTEST = 20           # letters a second; 15 is comfortable
SHORTEST = 0.9         # seconds on the screen
FPS = 15
RAW, DATA = 2352, 24   # sector of a disc image, where its data starts


def load():
    return json.loads(FILE.read_text(encoding="utf-8"))


def wrap(text):
    """The English as at most LINES balanced lines, `[nl]` where the writer forced a break; ValueError if it can't fit."""
    if "[nl]" in text:
        out = text.split("[nl]")
    elif entext.width(text) <= WIDTH:
        out = [text]
    else:
        words = text.split(" ")
        cuts = [(" ".join(words[:k]), " ".join(words[k:])) for k in range(1, len(words))]
        out = min(cuts, key=lambda c: max(map(entext.width, c)), default=(text,))
    if len(out) > LINES or max(map(entext.width, out)) > WIDTH:
        raise ValueError(f"{max(map(entext.width, out))} pixels in {len(out)} lines, a subtitle has {LINES} x {WIDTH}")
    return list(out)


def problem(entry, text):
    """Why this English can't be the subtitle of this line, or None (tools/batches.py asks)."""
    try:
        wrap(text)
    except ValueError as x:
        return str(x)
    speed = len(text.replace("[nl]", " ")) / (entry["end"] - entry["start"])
    return f"{speed:.0f} letters a second, at most {FASTEST}" if speed > FASTEST else None


def record(done):
    """build.py calls this with the entries it drew: {id: English}."""
    RECORD.write_text(json.dumps(done, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def expected():
    """Every movie of the two discs and every silent story clip."""
    import voice
    movies = {p.stem for d in (1, 2) for p in (ROOT / f"work/disc{d}/tree").glob("MO*.STR")}
    return movies | {f"A9-{n:03X}" for _, _, n in voice.silent()}


def incomplete(doc):
    out, sources, entries = [], doc["sources"], doc["entries"]
    want = expected()
    out += [f"{s}: not listed" for s in sorted(want - set(sources))] + [f"{s}: not in the game" for s in sorted(set(sources) - want)]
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
    return out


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
        for label, span in spans.items():
            if same := sum(n in old and old[n] == new.get(n) for n in span):
                out.append(f"{label}: disc {d} shows {same} of its {len(span)} frames without it")
    return out


def not_built(doc):
    """Lines the build did not draw, or drew with other words; for movies the pictures on the disc must differ as well."""
    done = json.loads(RECORD.read_text(encoding="utf-8")) if RECORD.exists() else {}
    out = [f"{e['id']}: not in the build" for e in doc["entries"] if e["id"] not in done]
    out += [f"{e['id']}: the build has other words" for e in doc["entries"] if done.get(e["id"], e["en"]) != e["en"]]
    movies = {}
    for e in doc["entries"]:
        if e["id"] in done and e["source"].startswith("MO"):  # the first two frames may still be the old ones: rounding
            movies.setdefault(e["source"], {})[e["id"]] = range(round(e["start"] * FPS) + 3, round(e["end"] * FPS))
    return out + [x for m, spans in movies.items() for x in untouched(m, spans)]


def main(argv):
    doc = load()
    if argv[:1] == ["show"]:
        for e in doc["entries"]:
            if e["source"] in argv[1:]:
                print(f"{e['id']} {e['start']:6.2f} {e['end']:6.2f} {e['speaker']}: {e['jp']}\n{'':24}{e.get('en', '')}")
        return 0
    bad = incomplete(doc) + (not_built(doc) if "--built" in argv else [])
    spoken = {e["source"] for e in doc["entries"]}
    print("\n".join(bad[:40]))
    print(f"subtitles: {len(doc['entries'])} lines in {len(spoken)} of {len(doc['sources'])} sources; "
          + (f"{len(bad)} problems" if bad else "ok"))
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
