"""Save editor: PS1 memory cards with a Gate Keepers save at any point of the game. The base card is written by the
game itself (warp scene save_done on the original disc 1), then edited here. There is no checksum: each of the three
records ends in "GATEKEEPERS" and a 16-byte key copied from some of its fields (sign()); a wrong key fails the load.

    python -X utf8 tools/debug/save.py cases                      # the test saves: work/saves/disc1_*.mcd, disc2_*.mcd
    python -X utf8 tools/debug/save.py make OUT.mcd --story 14 [--level 60] [--affection 100] [--name 早乙女慎太郎]
                                            [--family 3] [--flags 145 14A] [--clear] [--build] [--members 01234]

--story N: the save continues with story N (1-58). --family: how many characters of --name are the surname.
Boot one: emu.py CUE --sav OUT.mcd, then title > LOAD. `scenes.py` boots every case and checks it reaches its story.
Layout (offsets in the card file; the save is the card's first block, file 1 of its list):
"""
import argparse
import os
import struct
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from skill import SKILL  # noqa: E402

BLOCK = 0x2000
SYSTEM = BLOCK + 0x200        # ctx+0x11060: battles cleared (bits), +4 clear count, +5 endings, +8 movies, +0xC pictures
LIST_NAME = BLOCK + 0x280     # 16 bytes for each of the 15 files, as the file list shows them
LIST_LEVEL = BLOCK + 0x370    # 1 byte per file, one less than shown
LIST_TIME = BLOCK + 0x37F     # 3 bytes per file: hours, minutes, seconds
LIST_BATTLE = BLOCK + 0x3AC   # last battle per file (0x30: empty file)
GAME = BLOCK + 0x400          # ctx+0x11074: name (16 bytes, ends "||")
FAMILY = GAME + 0x10          # u16, characters of the name that are the surname
NEXT = GAME + 0x12            # next mode (1 story), its number
CHARS = GAME + 0x14           # nine of: level (one less than shown), experience, u16 affection (0: has not joined)
FLAGS = GAME + 0x3A           # story flags, flag n = byte n >> 3, bit n & 7; before it, at 0x38: ending, partner
KEYS = (  # where a record's mark ends, and the fields its key repeats (offsets from the record): 80084464, 800848E8, 80084C1C
    (BLOCK + 0x236, SYSTEM, [0, 1, 2, 3, 8, 9, 10, 11, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 12, 13]),
    (BLOCK + 0x3C8, LIST_BATTLE, list(range(16))),
    (GAME + 0x145, GAME, [0x12, 0x13, 0x38, 0x39, 0x14, 0x15, 0x16, 0x17, *range(1, 16, 2)]),
)


def key_at(d, end):
    """The game puts the key anywhere behind the mark, elsewhere in every save; the byte at the mark's end says where."""
    return end + d[end] - 0x80


__doc__ += "".join(f"  {k:7} {v}\n" for k, v in (
    ("system", f"{SYSTEM:#x}"),
    ("list", f"{LIST_NAME:#x} names, {LIST_LEVEL:#x} levels, {LIST_TIME:#x} times, {LIST_BATTLE:#x} battles"),
    ("game", f"{GAME:#x} name, {FAMILY:#x} surname length, {NEXT:#x} next mode and number, {CHARS:#x} characters, {FLAGS:#x} flags"),
    ("keys", ", ".join(f"{k:#x}" for k, *_ in KEYS) + " hold where the key is (key_at)")))

SAVES = os.path.join(ROOT, "work", "saves")
BASE = os.path.join(SAVES, "base.mcd")
CASES = {  # file name -> edits; disc N in the name is the disc it is loaded on
    "disc1_early": dict(story=2),
    "disc1_middle": dict(story=14, level=25, flags=[0x145]),
    "disc1_late": dict(story=25, level=99, affection=999),
    "disc1_long_name": dict(story=3, name="早乙女慎太郎", family=3),
    "disc2_start": dict(story=26, level=40),
    "disc2_ending": dict(story=29, level=60, flags=[0x14A]),
    "disc2_clear": dict(story=28, level=60, clear=True),
}


def base(build=False):
    """The card the game writes after battle 1, made on first use; build: by our disc 1, which stores the name its way."""
    path = os.path.join(SAVES, "base_en.mcd") if build else BASE
    if not os.path.exists(path):
        out = os.path.join(ROOT, "work", "qa", "save_base")
        cue = "build/gatekeepers_en_disc1.cue" if build else "rom/Gate Keepers (Japan) (Disc 1).cue"
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "emu.py"),
                        os.path.join(ROOT, cue), "--out", out,
                        "--script", os.path.join(ROOT, "tools", "debug", "warp.lua"),
                        "--var", "SCENE='save_done'", "--var", "STOP=1", "--frames", "6000"], check=True)
        os.makedirs(SAVES, exist_ok=True)
        with open(os.path.join(out, "memcard1.mcd"), "rb") as f, open(path, "wb") as g:
            g.write(f.read())
    with open(path, "rb") as f:
        return f.read()


def sign(d):
    """Rewrites each record's key from its fields."""
    for end, record, fields in KEYS:
        at = key_at(d, end)
        d[at:at + 16] = bytes(d[record + f] for f in fields)


def edit(card, story=None, level=None, affection=None, name=None, family=2, flags=(), clear=False, members=None):
    d = bytearray(card)
    if d[BLOCK + 0x22B:BLOCK + 0x236] != b"GATEKEEPERS":
        raise ValueError("no Gate Keepers save in the card's first block")
    if story is not None:
        d[NEXT:NEXT + 2] = bytes((1, story))
        d[LIST_BATTLE] = min(story - 1, 29)
    for i in range(9):
        a = CHARS + 4 * i
        if level is not None:
            d[a] = level - 1
        if affection is not None:
            struct.pack_into("<H", d, a + 2, affection if members is None or i in members else 0)
    if level is not None:
        d[LIST_LEVEL] = level - 1
    if name:
        b = name.encode("cp932")
        if len(b) > 12:
            raise ValueError("a name has at most 6 characters")
        d[GAME:GAME + 16] = (b + b"||").ljust(16, b"\0")
        d[LIST_NAME:LIST_NAME + 14] = b.ljust(12, b"\0")[:12] + b"||" if len(b) == 12 else (b + b"||").ljust(14, b"\0")
        struct.pack_into("<H", d, FAMILY, family)
    for f in flags:
        d[FLAGS + (f >> 3)] |= 1 << (f & 7)
    if clear:  # as warp.lua's UNLOCK: +6 and +7 are the screen position
        d[SYSTEM:SYSTEM + 6] = b"\xff\xff\xff\x3f\x01\xff"
        d[SYSTEM + 8:SYSTEM + 0x14] = b"\xff" * 12
    sign(d)
    return bytes(d)


def cases():
    paths = []
    for name, kw in CASES.items():
        paths.append(os.path.join(SAVES, name + ".mcd"))
        card = edit(base(), **kw)
        with open(paths[-1], "wb") as f:
            f.write(card)
    return paths


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["cases", "make"])
    ap.add_argument("out", nargs="?")
    ap.add_argument("--story", type=int)
    ap.add_argument("--level", type=int)
    ap.add_argument("--affection", type=int)
    ap.add_argument("--name")
    ap.add_argument("--family", type=int, default=2)
    ap.add_argument("--flags", nargs="*", type=lambda s: int(s, 16), default=[])
    ap.add_argument("--clear", action="store_true")
    ap.add_argument("--build", action="store_true", help="start from a card our build wrote, not the original disc")
    ap.add_argument("--members", type=lambda s: {int(c) for c in s}, help="who has joined, like 01234 (order: engine.md)")
    a = ap.parse_args()
    if a.cmd == "cases":
        print("\n".join(cases()))
        return
    if not a.out:
        ap.error("make needs OUT.mcd")
    card = edit(base(a.build), a.story, a.level, a.affection, a.name, a.family, a.flags, a.clear, a.members)
    with open(a.out, "wb") as f:
        f.write(card)


if __name__ == "__main__":
    main()
