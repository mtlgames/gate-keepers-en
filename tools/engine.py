"""Put the English text engine into the game: asm/text.asm, the letters, and the font sheet with room for drawn cells.

install(exe, long_texts, moved, player, subtitles, one_prompt) -> (program, {(0, 1): font sheet, (0, 2): payload + character table}).
Design: docs/re/font-engine.md.
"""
import re
import struct
import subprocess
import tempfile
from pathlib import Path

import numpy as np

import arc
import entext

ROOT = Path(__file__).resolve().parent.parent
ASM = ROOT / "asm" / "text.asm"
ARMIPS = ROOT / "tools" / "armips" / "armips.exe"
CELLS, FIXED = 1932, 15 * 84  # glyph cells; those in font rows 0-14 keep characters, rows 15-22 are drawn at run time
PIXELS = 20                   # start of the pixels in the font TIM behind the palette block
NO_CHARACTER = 0xFFFF
DEFAULT_NAME = "浮矢瞬"        # in every save of the Japanese game whose player kept it; two of them can't be picked on the name screen
MAP_LABELS = 0x8001326C       # the map plate of a battle: 高度, 進入不可, 移動不可 as glyph numbers, four cells each
LABELS = (("Height", 2), ("No entry", 4), ("Blocked", 4))
HEIGHT = ("#..#.....#.....#....#.", "#..#...........#....#.", "#..#..#..#..##.##..###", "####.#.#.#.#.#.#.#..#.",
          "#..#.###.#.#.#.#.#..#.", "#..#.#...#.#.#.#.#..#.", "#..#.#.#.#.#.#.#.#..#.", "#..#..#..#..##.#.#..##",
          ".............#........", ".............#........", "...........##.........")
PAYLOAD_AT = 0x800EF548      # asm/text.asm: behind the engine's buffers; the moved strings come first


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
    names = re.sub(rb"[\r\n]", b"", files[9] + files[10]).replace(b"||", b"")  # one 7C can be the second byte of a kanji
    keep = {names[k:k + 2] for k in range(0, len(names), 2)} | {c for c in chars if c[0] < 0x88 or c < b"\x88\x9f"}
    keep |= {c.encode("cp932") for c in DEFAULT_NAME}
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
    for k, picture in zip(label_cells(order), _label_pictures()):
        p, x, y = _cell(k)
        for row, col in zip(*picture.nonzero()):
            b = x + int(col)
            tim[start + (y + int(row)) * 128 + b // 2] |= 1 << (b % 2 * 4 + p)
    table = b"".join(c or struct.pack("<H", NO_CHARACTER) for c in order)
    return bytes(tim), table + struct.pack("<H", NO_CHARACTER) * (CELLS - FIXED)


def _label_pictures():
    """The ten cells of LABELS, 11 rows by 12 columns each."""
    out = []
    for text, cells in LABELS:
        strip = np.zeros((11, cells * 12), bool)
        if text == "Height":  # 29 pixels in the game's letters, and the number begins after 24
            m = np.array([[c == "#" for c in row] for row in HEIGHT])
        else:
            m = np.zeros((11, 2000), bool)
            pen = 0
            for c in entext.codes(text):
                advance, rows = entext.font()[c]
                m[:, pen:pen + 8] |= np.array([[bool(bits >> x & 1) for x in range(8)] for bits in rows])
                pen += advance
            m = m[:, :pen]
        strip[:, :m.shape[1]] = m
        out += [strip[:, 12 * k:12 * k + 12] for k in range(cells)]
    return out


def label_cells(order=None):
    """The glyph cells the pictures of LABELS go to: the last ones no character needs."""
    if order is None:
        table = font_sheet()[1]
        order = [None if table[2 * k:2 * k + 2] == struct.pack("<H", NO_CHARACTER) else 1 for k in range(FIXED)]
    return [k for k, c in enumerate(order) if c is None][-sum(n for _, n in LABELS):]


def put_labels(program):
    """The map plate's table: three labels of four glyph numbers (plane, column, row)."""
    numbers = [n % 4 << 10 | n // 4 % 21 << 5 | n // 84 for n in label_cells()]
    height, entry, blocked = numbers[:2], numbers[2:6], numbers[6:]
    old = struct.unpack_from("<12H", program, arc.off(MAP_LABELS))
    if old != (0x40, 0x440, 0, 0, 0x20, 0x420, 0x820, 0xC20, 0x800, 0xC00, 0x820, 0xC20):
        raise RuntimeError("the map plate's table isn't the original")
    out = bytearray(program)
    struct.pack_into("<12H", out, arc.off(MAP_LABELS), *height, 0, 0, *entry, *blocked)  # cell 0 is blank
    return bytes(out)


def install(exe, long_texts, moved, player, subtitles, one_prompt):
    """`moved`: strings with a new place, for PAYLOAD_AT. `player`: entext.stored_name() of the default name.
    `subtitles`: the index of the subtitle files (arc.extra_index). `one_prompt`: insert.ONE_PROMPT in cells."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        paths = {"PROGRAM": exe, "LETTERS_BIN": entext.letters_binary(), "PAIRS_BIN": entext.pairs_binary(),
                 "LONG_BIN": long_texts.binary() or bytes(4), "MOVED_BIN": moved or bytes(4),
                 "NAME_BIN": player[0], "SUBS_BIN": subtitles, "ONE_BIN": one_prompt}
        for name, d in paths.items():
            (tmp / name).write_bytes(d)
        args = [str(ARMIPS), str(ASM), "-erroronwarning", "-equ", "PAYLOAD_AT", hex(PAYLOAD_AT),
                "-equ", "NAME_PAIRS", str(player[1])]
        for name in (*paths, "PROGRAM_OUT", "BIN_OUT"):
            args += ["-strequ", name, (tmp / name).as_posix()]
        r = subprocess.run(args, cwd=ASM.parent, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            raise RuntimeError("armips: " + (r.stdout + r.stderr).strip())
        program, payload = (tmp / "PROGRAM_OUT").read_bytes(), (tmp / "BIN_OUT").read_bytes()
    if len(program) != len(exe):
        raise RuntimeError("the program changed size")
    sheet, table = font_sheet()
    program = put_labels(program)
    return program, {(0, 1): sheet, (0, 2): payload + table}
