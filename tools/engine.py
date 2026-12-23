"""Put the English text engine into the game: asm/text.asm, the letters, and the font sheet with room for drawn cells.

install(exe, long_texts, moved, player) -> (program, {(0, 1): font sheet, (0, 2): payload + character table}).
Design: docs/re/font-engine.md.
"""
import re
import struct
import subprocess
import tempfile
from pathlib import Path

import arc
import entext

ROOT = Path(__file__).resolve().parent.parent
ASM = ROOT / "asm" / "text.asm"
ARMIPS = ROOT / "tools" / "armips" / "armips.exe"
CELLS, FIXED = 1932, 15 * 84  # glyph cells; those in font rows 0-14 keep characters, rows 15-22 are drawn at run time
PIXELS = 20                   # start of the pixels in the font TIM behind the palette block
NO_CHARACTER = 0xFFFF
PAYLOAD_AT = 0x800EF548       # asm/text.asm: behind the engine's buffers; the moved strings come first


def _files():
    _, data, ents = arc.load()
    return {i: arc.payload(data, s, n) for g, i, _, s, n in ents if g == 0 and i in (1, 2, 9, 10)}


def _cell(n):
    """(plane, left, top) of cell n: the table runs over the planes, then the columns, then the rows."""
    return n % 4, n // 4 % 21 * 12, n // 84 * 11


def font_sheet():
    """(font TIM, character table): what names can hold and every sign and kana, moved to rows 0-14; the rest blank."""
    files = _files()
    old = re.sub(rb"[\r\n]", b"", files[2])
    chars = [old[2 * k:2 * k + 2] for k in range(CELLS)]
    names = re.sub(rb"[\r\n|]", b"", files[9] + files[10])
    keep = {names[k:k + 2] for k in range(0, len(names), 2)} | {c for c in chars if c[0] < 0x88 or c < b"\x88\x9f"}
    order = [c if c in keep else None for c in chars[:FIXED]]
    free = [k for k, c in enumerate(order) if c is None]
    for c in chars[FIXED:]:
        if c in keep and c not in order:
            order[free.pop(0)] = c
    where = {c: k for k, c in reversed(list(enumerate(chars)))}

    tim = bytearray(files[1])
    start = 8 + struct.unpack_from("<I", tim, 8)[0] + 12
    source = bytes(tim[start:])
    tim[start:] = bytes(len(source))
    for k, c in enumerate(order):
        if c is None:
            continue
        (p, x, y), (q, u, v) = _cell(where[c]), _cell(k)
        for row in range(11):
            for col in range(12):
                a, b = x + col, u + col
                if source[(y + row) * 128 + a // 2] >> (a % 2 * 4 + p) & 1:
                    tim[start + (v + row) * 128 + b // 2] |= 1 << (b % 2 * 4 + q)
    table = b"".join(c or struct.pack("<H", NO_CHARACTER) for c in order)
    return bytes(tim), table + struct.pack("<H", NO_CHARACTER) * (CELLS - FIXED)


def install(exe, long_texts, moved, player):
    """`moved`: strings with a new place, for PAYLOAD_AT. `player`: entext.stored_name() of the default name."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        paths = {"PROGRAM": exe, "LETTERS_BIN": entext.letters_binary(), "PAIRS_BIN": entext.pairs_binary(),
                 "LONG_BIN": long_texts.binary() or bytes(4), "MOVED_BIN": moved or bytes(4),
                 "NAME_BIN": player[0]}
        for name, d in paths.items():
            (tmp / name).write_bytes(d)
        args = [str(ARMIPS), str(ASM), "-erroronwarning", "-equ", "PAYLOAD_AT", hex(PAYLOAD_AT),
                "-equ", "NAME_PAIRS", str(player[1])]
        for name in (*paths, "PROGRAM_OUT", "BIN_OUT"):
            args += ["-strequ", name, (tmp / name).as_posix()]
        r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            raise RuntimeError("armips: " + (r.stdout + r.stderr).strip())
        program, payload = (tmp / "PROGRAM_OUT").read_bytes(), (tmp / "BIN_OUT").read_bytes()
    if len(program) != len(exe):
        raise RuntimeError("the program changed size")
    sheet, table = font_sheet()
    return program, {(0, 1): sheet, (0, 2): payload + table}
