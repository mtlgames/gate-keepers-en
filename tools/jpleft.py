"""Japanese text left on the discs in build/: the program and every file of the archive, unpacked, both discs.

    python -X utf8 tools/jpleft.py [--all]      exit 1 if a run of Japanese is not explained by docs/jp_kept.tsv

A run is two or more characters in a row that the game's font can draw, kana or kanji, and that the original file holds
too, wherever it stood there. In the files that hold text (TEXT) and in the program's text ranges every such run counts;
in code, pictures, sounds and maps only runs of six that read like text, because any data gives short ones.
In the program's text ranges a run is dead when nothing in the built program points to its string any more (the English
stands elsewhere), or when it is the rest behind the end mark of a shorter English text: counted, not shown.
docs/jp_kept.tsv: file <tab> pattern (or *) <tab> why it may stay; the pattern is searched in the run. A line that
explains nothing is an error too. --all prints the explained runs.
Not here: text drawn in pictures (docs/re/graphics-text.tsv, tools/gfx.py) and speech (tools/subs.py).
"""
import bisect
import re
import sys
from pathlib import Path

import arc
import disc
import gktext as gk
import lzss
import ranges
from skill import SKILL

sys.path.append(str(Path(SKILL) / "scripts"))
import jp_left  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
KEPT = ROOT / "docs/jp_kept.tsv"
TEXT = r"14/\d+|35/\d+|20/2|0/(2|7|9|10|20)"  # battles, stories, option titles, tables written as text
DATA = slice(24, 24 + 2048)


def files(program, main):
    """{name: bytes}: the program and each archive file, unpacked."""
    out = {"program": bytes(program)}
    for g, i, _, s, n in arc.entries(program, len(main) // 2048):
        d = main[s * 2048:(s + n) * 2048]
        try:
            parts = [b for _, b in lzss.blocks(d, g)]
        except (ValueError, IndexError):
            sys.exit(f"jpleft: archive file {g}/{i} doesn't unpack")
        out[f"{g}/{i}"] = b"\0\0".join(parts) or d
    return out


def quoted(d):
    """A battle file is source text: only what stands in quotes is shown (docs/re/text.md). The rest becomes zeros."""
    out, at = bytearray(len(d)), 0
    while (a := d.find(b'"', at)) >= 0:
        end = a + 1
        while end < len(d) and d[end] != 0x22:
            end += 2
        out[a + 1:end] = d[a + 1:end]
        at = end + 1
    return bytes(out)


def runs(new, old, known, text, lo=0, hi=None):
    """[(offset, characters)] of the Japanese in new[lo:hi] that `old` has too; known: codes with a glyph."""
    def char(b, i):
        return jp_left.sjis_char(b, i) if b[i:i + 2] in known else 0
    out = []
    for a, b in jp_left.scan(new, char, lo, len(new) if hi is None else hi, 2 if text else 6):
        s = new[a:b].decode("cp932", "replace")
        if new[a:b] in old and (text or jp_left.text_like(s)):
            out.append((a, s))
    return out


def program_runs(new, old, known, strings):
    """(runs in use or outside every string, number of dead ones)."""
    refs, starts = gk.references(new, strings), sorted(strings)
    spans = [(arc.off(lo), arc.off(hi)) for lo, hi in gk.RANGES]
    alive, dead = [], 0
    for lo, hi in spans:
        for a, s in runs(new, old, known, True, lo, hi):
            address = a - arc.HEAD + arc.BASE
            start = starts[max(bisect.bisect_right(starts, address) - 1, 0)]
            inside = start <= address < start + len(strings[start])
            if inside and (not any(refs[start]) or gk.MARK in new[arc.off(start):a]):
                dead += 1
            else:
                alive.append((a, s))
    at = 0
    for lo, hi in sorted(spans) + [(len(new), 0)]:
        alive += runs(new, old, known, False, at, lo)
        at = hi
    return alive, dead


def main(args):
    kept = [ln.split("\t") for ln in KEPT.read_text(encoding="utf-8").splitlines() if ln and ln[0] != "#"]
    used, bad, count, dead = set(), 0, 0, 0
    program, archive, entries = arc.load()
    original, known = files(program, archive), gk.glyphs(archive, entries)
    strings = gk.program_strings(program, known)
    for n in disc.PROGRAM:
        image = ranges.image(ROOT / f"build/gatekeepers_en_disc{n}.bin")
        built = files(*(image[at:at + size, DATA].tobytes()
                        for at, size in ((arc.EXE_LBA[n], arc.EXE_SECTORS), (arc.MAIN_LBA, arc.MAIN_SECTORS))))
        for name, d in built.items():
            old = original.get(name, b"")
            if name == "program":
                found, more = program_runs(d, old, known, strings)
                dead += more
            else:
                found = runs(quoted(d) if name.startswith("14/") else d, old, known, bool(re.fullmatch(TEXT, name)))
            for a, s in found:
                count += 1
                k = next((k for k, (f, pat, _) in enumerate(kept)
                          if re.fullmatch(f, name) and (pat == "*" or re.search(pat, s))), None)
                used.add(k)
                bad += k is None
                if k is None or "--all" in args:
                    print(f"disc {n} {name} {a:06X}  {s[:60]}" + ("" if k is None else f"  ({kept[k][2]})"))
    idle = [k for k in range(len(kept)) if k not in used]
    for k in idle:
        print(f"docs/jp_kept.tsv: nothing matches {kept[k][0]} {kept[k][1]}")
    print(f"jpleft: {len(built)} files on each disc, {count} Japanese runs, {bad} not explained; {dead} dead strings in the program")
    return int(bool(bad or idle))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
