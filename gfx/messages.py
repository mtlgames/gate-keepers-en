"""Title screen sheet 0/3: its twelve messages, Yes / No and the copyright line. asm/title.asm places the lines.

The screen is 640x480 there: a pixel of the sheet is two pixels wide and one high.
"""
import functools
import struct

import gfx

ROWS = ["title-messages"]
BLOB_AT, HOOK, SKIP = 0x80072BFC, 0x800738A4, 0x80072BF4

FONT, SIZE, XSCALE, HIGH = "SairaExtraCondensed-SemiBold", 21, 0.66, 20
RAMP = range(1, 16)
ANYWAY = ["You won't be able to save during the game.", "Start the game anyway?"]
INSERT = "Please insert DISC  1."  # one space of this narrow font is hardly seen before a 1
# message: its lines, and the pieces (quads) the game links into the frame for it
MESSAGES = {
    1: (["There is no memory card in slot 1.", *ANYWAY], [3, 4, 8, 9, 16, 18]),
    2: (["There aren't enough free blocks to save.", *ANYWAY], [0, 3, 4, 9, 15, 16]),
    3: (["The memory card is not formatted."], [13, 14, 16, 18]),
    4: (["There is no memory card in slot 1."], [8, 18]),
    5: (["No save data found."], [10]),
    6: (["To use Option mode, you need save data", "from a game cleared at least once."], [2, 23]),
    7: (["Accessing the disc."], [29, 30]),
    8: (["Accessing the memory card.", "Please don't remove it."], [5, 18, 19, 21]),
    9: (["This is the wrong disc.", INSERT], [24, 25, 26, 27, 28, 34, 35, 36, 37]),
    10: (["Accessing the disc."], [29, 30]),
    11: (["No system data found."], [31, 32, 33]),
    12: (["There is no disc.", INSERT], [24, 27, 28, *range(38, 47)]),
    13: (["Accessing the memory card.", "Please don't remove it."], [5, 18, 19, 21]),  # 7 on the way to option mode
}
TOP = {1: [158], 2: [146, 170], 3: [121, 145, 169]}  # y of the lines, by their number
MIDDLE = 305
# Yes and No: piece, width, place on the sheet. u and v of the pieces stand in two tables, in the order of the pieces.
# The strip of the line (C)1998 GONZO reaches from y 216 to x 206: nothing else may stand there.
CHOICE = {"Yes": (6, 24, 208, 192), "No": (20, 32, 224, 216)}
PIECE_U, PIECE_V = 0x80015C24, 0x80015C54


@functools.cache
def cells():
    widths = {t: gfx.letters(t, FONT, SIZE, xscale=XSCALE, smooth=True).shape[1] + 2 for text, _ in MESSAGES.values() for t in text}
    return widths, gfx.shelves(widths, [(0, 48 + 21 * k, 255) for k in range(8)])


def draw(open_):
    p = open_(0, 3)
    p.fill((0, 48, 256, 168), 0)
    p.fill((202, 24, 54, 24), 0)                      # DISC and one character of the Japanese messages
    p.fill((204, 216, 52, 24), 0)
    widths, at = cells()
    for text, (x, y) in at.items():
        p.shades(text, (x, y, widths[text], HIGH), FONT, SIZE, RAMP, xscale=XSCALE, valign="top")
    for text, (_, w, x, y) in CHOICE.items():
        p.fill((x, y, w, 24), 0)
        p.shades(text, (x, y + 4, w, 20), FONT, SIZE, RAMP, xscale=XSCALE, valign="top")
    # © 1999 角川書店/ESP
    p.fill((98, 235, 58, 20), 0)
    p.shades("KADOKAWA", (99, 237, 56, 15), "SairaExtraCondensed-Bold", 21, RAMP, width=56)


def table():
    widths, at = cells()
    out = b""
    for number, (lines, pieces) in MESSAGES.items():
        for k, piece in enumerate(pieces):
            if k < len(lines):
                (u, v), w = at[lines[k]], widths[lines[k]]
                out += struct.pack("<6Bh", number, piece, u, v, w, TOP[len(lines)][k], MIDDLE - w)
            else:
                out += struct.pack("<6Bh", number, piece, 0, 0, 0, 0, 0)
    return out


def patch(program):
    gfx.replace(program, SKIP, (0x8C8300EC, 0x240400A0), (gfx.jump(0x8007326C), 0x00008021))  # j; move s0,zero (addu)
    gfx.replace(program, HOOK, (0x24130110, 0x00009021), (gfx.jump(BLOB_AT), 0x00009021))  # a loop comes back to the second
    gfx.poke(program, BLOB_AT, gfx.assemble("title.asm", files={"TABLE_BIN": table()}))
    for piece, _, x, y in CHOICE.values():
        gfx.poke(program, PIECE_U + piece, [x])
        gfx.poke(program, PIECE_V + piece, [y])
