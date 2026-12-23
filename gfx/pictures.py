"""Lettering inside event pictures (32): the health poster, the child's drawing, the magazine, the all-clear card."""
import numpy as np

import gfx

ROWS = ["health-poster", "doodle", "magazine", "all-clear"]

# 3x5 capitals for the poster's small lines, row by row.
SMALL = {
    "A": "010101111101101", "B": "110101110101110", "D": "110101101101110", "E": "111100110100111",
    "F": "111100110100100", "H": "101101111101101", "L": "100100100100111", "M": "101111111101101",
    "N": "110101101101101", "O": "010101101101010", "R": "110101110101101", "S": "011100010001110",
    "U": "101101101101111", "W": "101101111111101", "Y": "101101010010010",
}


def small(text):
    glyphs = [np.array([c == "1" for c in SMALL[ch]]).reshape(5, 3) if ch != " " else np.zeros((5, 1), bool)
              for ch in text]
    out = np.zeros((5, sum(g.shape[1] + 1 for g in glyphs) - 1), bool)
    x = 0
    for g in glyphs:
        out[:, x:x + g.shape[1]] = g
        x += g.shape[1] + 1
    return out


def write(p, text, cx, y, name, size, colour, weight=0, **how):
    """Smooth letters centred on cx, their top at y; weight = strength of a second stroke one pixel to the right."""
    grey = gfx.letters(text, name, size, smooth=True, **how)
    x = cx - grey.shape[1] // 2
    p.blend(grey, x, y, colour)
    if weight:
        p.blend(grey, x + 1, y, colour, strength=weight)


def health_poster(p):
    p.heal((112, 33, 35, 46), grain=3.0)
    ink = (62, 54, 38)
    for text, y in (("HEALTH", 34), ("WEEK", 44)):
        write(p, text, 129, y, "CrimsonText-SemiBold", 12, ink, weight=0.35, width=34)
    for k, text in enumerate(("WASH YOUR", "HANDS", "BEFORE", "MEALS")):
        m = small(text)
        p.blend(m.astype(np.uint8) * 255, 129 - m.shape[1] // 2, 55 + 6 * k, ink, strength=0.85)


def doodle(p):
    # white paper: the child's writing is brown; the bubble's olive rim and the blue plane stay
    # (the boxes of the second one step round the boy's hair)
    for x, y, w, h in ((168, 11, 36, 20), (277, 63, 27, 18), (282, 81, 4, 3), (286, 81, 18, 17)):
        a = p.rgb()[y:y + h, x:x + w].astype(int)
        ink = (a.sum(2) < 712) & (a[:, :, 0] > a[:, :, 1])
        wide = np.pad(ink, 1)
        ink |= wide[:-2, 1:-1] | wide[2:, 1:-1] | wide[1:-1, :-2] | wide[1:-1, 2:]
        ink &= a[:, :, 2] - a[:, :, 0] < 16  # not the plane
        p.px[y:y + h, x:x + w][ink] = gfx.word((240, 240, 240))
    ink = (78, 50, 42)
    write(p, "Airplane", 186, 13, "PatrickHand-Regular", 13, ink, weight=0.3, width=35)
    write(p, "Captain", 283, 68, "PatrickHand-Regular", 14, ink, weight=0.3, width=36)


def magazine(p):
    # the title only; the 6 stays
    p.heal((104, 129, 57, 12), ink=lambda a: (a[:, :, 2] < 170) & (a.sum(2) < 560), grow=1, grain=2.0)
    grey = gfx.letters("MOTOR GRAPHIC", "SairaExtraCondensed-Bold", 12, slant=0.2, smooth=True, width=54)
    p.blend(grey, 105, 130, (88, 98, 34))
    p.blend(grey, 105, 130, (88, 98, 34), strength=0.4)


def all_clear(p):
    brown = lambda a: (a.sum(2) < 420) & (a[:, :, 0] >= a[:, :, 2])
    p.heal((24, 8, 106, 27), ink=brown, grow=2, grain=2.0)
    p.heal((153, 13, 142, 31), ink=brown, grow=2, grain=2.0)
    ink = (70, 42, 8)
    write(p, "All Cleared!", 77, 11, "PatrickHand-Regular", 23, ink, weight=0.8, width=100)
    write(p, "Congratulations!", 223, 17, "PatrickHand-Regular", 25, ink, weight=0.8, width=136)


def draw(open_):
    health_poster(open_(32, 8))
    doodle(open_(32, 23))
    magazine(open_(32, 32))
    all_clear(open_(32, 67))
