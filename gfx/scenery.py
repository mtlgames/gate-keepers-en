"""Backgrounds of group 30 (304x216, direct colour).

Parts left in Japanese inside redrawn rows, too small or faint to be read at 1x: the carton in the library (30/7), the
class sign far down the corridor (30/18; 2-B needs nothing), the fine print and the yellow banner of the shop (30/21),
the little red sign by the aircraft (30/25,31), the signature on the club poster and the plate on the ladder box (30/43).
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import gfx

ROWS = ["bg-library", "bg-corridor", "bg-shop", "bg-airport", "bg-hall"]
KEPT = {
    "bg-classrooms": "framed calligraphy, timetables, pinned papers and the date column on the blackboard are strokes "
                     "of 3-6 pixels: none can be read at 1x",
    "bg-tower": "the notice boards at the foot of Tokyo Tower are blurred bars without characters",
    "bg-street": "the shop, wall and rooftop signs are 4-10 pixel blurs (one half hidden by the bus stop): no whole "
                 "word can be read at 1x",
    "movie-scenery": "book spines, a bus's route display and street signs in moving, compressed artwork: they pass in "
                     "a few frames and carry no story (D11)",
}

# -- small letters: rows of bits, top to bottom -------------------------------------------------------------------------
SMALL = {  # 5 rows
    "A": "010 101 111 101 101", "B": "110 101 110 101 110", "D": "110 101 101 101 110", "E": "111 100 110 100 111",
    "H": "101 101 111 101 101", "I": "1 1 1 1 1", "J": "001 001 001 101 010", "L": "100 100 100 100 111",
    "N": "1001 1101 1111 1011 1001", "O": "010 101 101 101 010", "P": "110 101 110 100 100",
    "Q": "0100 1010 1010 1010 0101", "R": "110 101 110 101 101", "S": "011 100 010 001 110",
    "T": "111 010 010 010 010", "U": "101 101 101 101 111", "Y": "101 101 010 010 010",
}
TALL = {  # 7 rows
    "A": "010 101 101 111 101 101 101", "B": "110 101 101 110 101 101 110", "C": "011 100 100 100 100 100 011",
    "D": "110 101 101 101 101 101 110", "E": "111 100 100 110 100 100 111", "G": "011 100 100 101 101 101 011",
    "L": "100 100 100 100 100 100 111", "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "1001 1101 1101 1011 1011 1001 1001", "P": "110 101 101 110 100 100 100",
    "R": "110 101 101 110 101 101 101", "S": "011 100 100 010 001 001 110", "U": "101 101 101 101 101 101 111",
}


def dots(text, font, rise=0):
    """A line in the small letters as a True/False picture; rise: each letter stands this much higher than the last."""
    high = len(next(iter(font.values())).split())
    cells = [None if c == " " else np.array([[b == "1" for b in r] for r in font[c].split()]) for c in text]
    width = sum(2 if c is None else c.shape[1] + 1 for c in cells) - 1
    climb = rise * (len(cells) - 1)
    out, x = np.zeros((high + climb, width), bool), 0
    for n, c in enumerate(cells):
        if c is None:
            x += 2
            continue
        y = climb - rise * n
        out[y:y + high, x:x + c.shape[1]] |= c
        x += c.shape[1] + 1
    return out


# -- painting in colour -------------------------------------------------------------------------------------------------
def colours(p):
    return p.rgb().astype(float)


def commit(p, image, where):
    p.px[where] = gfx.word(np.clip(image, 0, 255))[where]


def grain(where, strength=3):
    """The checkered dither of the paintings."""
    y, x = np.indices(where.shape)
    return (((x + y) & 1) * 2 - 1)[..., None] * strength * where[..., None]


def heal(p, where, strength=3):
    """Fill the pixels `where` from what surrounds them."""
    a = colours(p)
    a[where] = a[~where & grown(where, 2)].mean(0)
    for _ in range(300):
        near = (np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 4
        a[where] = near[where]
    commit(p, a + grain(where, strength), where)


def grown(m, n=1):
    im = Image.fromarray(m.astype(np.uint8) * 255)
    return np.asarray(im.filter(ImageFilter.MaxFilter(2 * n + 1))) > 0


def rect(p, x0, y0, x1, y1):
    """True inside x0 <= x < x1, y0 <= y < y1."""
    m = np.zeros(p.px.shape, bool)
    m[y0:y1, x0:x1] = True
    return m


def ink(p, alpha, colour, keep=None):
    """Blend one colour over the picture; alpha: 0..1 for every pixel; keep: pixels that stand in front."""
    if keep is not None:
        alpha = np.where(keep, 0, alpha)
    a = colours(p)
    a += (np.array(colour, float) - a) * alpha[..., None]
    commit(p, a, alpha > 0.05)


def stamp(p, m, x, y, colour, alpha=1.0, keep=None):
    full = np.zeros(p.px.shape)
    full[y:y + m.shape[0], x:x + m.shape[1]] = m * alpha
    ink(p, full, colour, keep)


def warped(p, text, font, quad, spacing=0.0, gain=1.0):
    """Coverage of a line of TrueType letters stretched into quad: top left, top right, bottom right, bottom left."""
    f = gfx.font(font, 96)
    pen, gap = 0.0, spacing * 96
    length = sum(f.getlength(c) for c in text) + gap * (len(text) - 1)
    top, low = f.getbbox("H")[1], f.getbbox("H")[3]
    src = Image.new("L", (int(length) + 8, low - top), 0)
    d = ImageDraw.Draw(src)
    for c in text:
        d.text((pen, -top), c, font=f, fill=255)
        pen += f.getlength(c) + gap
    src = src.crop((src.getbbox()[0], 0, src.getbbox()[2], src.height))
    w, h = src.size
    rows, values = [], []
    for (x, y), (u, v) in zip(quad, ((0, 0), (w, 0), (w, h), (0, h))):
        x, y = x * 4, y * 4
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        values += [u, v]
    k = np.linalg.solve(np.array(rows, float), np.array(values, float))
    big = src.transform((p.w * 4, p.h * 4), Image.PERSPECTIVE, tuple(k), Image.BICUBIC)
    a = np.asarray(big.resize((p.w, p.h), Image.BOX), float) / 255
    return np.clip(a * gain, 0, 1)


# -- 30/7: library notice -----------------------------------------------------------------------------------------------
def library(p):
    # the paper, 107..127, grows to 103..133 so that LIBRARY fits
    paper = p.jp[113:147].copy()
    inner = [108, 109, 125, 126]
    p.px[113:147, 103] = paper[:, 107]
    for k, x in enumerate(range(104, 133)):
        p.px[113:147, x] = paper[:, inner[(k * 3 + k // 4) % 4]]
    p.px[113:147, 133] = paper[:, 127]
    p.px[146, 103:134] = paper[33, 115]
    for text, y in (("QUIET", 116), ("PLEASE", 123), ("IN THE", 130), ("LIBRARY", 137)):
        m = dots(text, {**SMALL, "I": "111 010 010 010 111"} if text == "IN THE" else SMALL)
        stamp(p, m, 118 - m.shape[1] // 2, y, (14, 4, 4))


# -- 30/18: red box in the corridor -------------------------------------------------------------------------------------
def corridor(p):
    light = colours(p) @ (0.3, 0.6, 0.1)
    im = Image.fromarray(light.astype(np.uint8))
    opened = np.asarray(im.filter(ImageFilter.MinFilter(7)).filter(ImageFilter.MaxFilter(7)), float)
    strokes = (light - opened > 6) & rect(p, 229, 120, 286, 142)
    heal(p, grown(strokes) & rect(p, 228, 120, 287, 143))
    quad = ((234, 122.6), (292, 118.7), (292, 139.4), (234, 140))  # right of the original's: the first E clear of who stands there
    ink(p, warped(p, "EMERGENCY", "SairaExtraCondensed-Bold", quad, spacing=0.05, gain=1.2) * 0.9, (158, 138, 143))


# -- 30/21: shop sign ---------------------------------------------------------------------------------------------------
def shop(p):
    board = Image.new("L", (p.w, p.h), 0)
    ImageDraw.Draw(board).polygon([(159, 105), (210, 97), (210, 111), (159, 117)], fill=255)
    heal(p, np.asarray(board) > 0, 2)
    quad = ((161, 105.5), (208, 98.5), (208, 109.5), (161, 115.5))
    ink(p, warped(p, "MIKAWA SHOP", "SairaExtraCondensed-Bold", quad, spacing=0.04, gain=1.35), (70, 78, 78))


# -- 30/25,31: smoking sign at the airport ------------------------------------------------------------------------------
def airport(p):
    r, g, b = np.moveaxis(colours(p), 2, 0)
    bars = ~((r[157] > 80) & (r[157] - g[157] > 40))  # the railing in front: what isn't red in a bare row of the sign
    front = rect(p, 0, 146, 27, 157) & bars[None, :]
    for x in np.flatnonzero(~bars[:27]):
        for y in range(146, 157):
            p.px[y, x] = p.jp[157 + (y + x) % 2, x]
    # one or two letters between each pair of bars
    thin = {**TALL, "L": "10 10 10 10 10 10 11", "S": "11 10 10 11 01 01 11"}
    for c, x in zip("PLEASE", (0, 4, 7, 12, 16, 22)):
        stamp(p, dots(c, thin), x, 148, (214, 196, 196), keep=front)


# -- 30/43: hall --------------------------------------------------------------------------------------------------------
def hall(p):
    # ladder box: every column between the clean rows above and below the writing
    a = colours(p)
    area = rect(p, 22, 148, 76, 158)
    for y in range(148, 158):
        t = (y - 147) / 11
        a[y, 22:76] = a[147, 22:76] * (1 - t) + a[158, 22:76] * t
    commit(p, a + grain(area), area)
    m = dots("ESCAPE LADDER", TALL)
    stamp(p, m, 49 - m.shape[1] // 2, 149, (148, 134, 150))

    # notice of the brass band
    blue = colours(p)
    area = rect(p, 35, 109, 68, 128)
    writing = area & (blue[..., 2] - blue[..., 0] > 6) & (blue @ (0.3, 0.6, 0.1) < 122)
    writing |= area & (blue @ (0.3, 0.6, 0.1) < 100)
    heal(p, grown(writing) & area, 2)
    for text, y in (("JOIN THE", 110), ("BRASS", 116), ("BAND", 122)):
        m = dots(text, SMALL)
        stamp(p, m, 51 - m.shape[1] // 2, y, (64, 58, 108))

    # poster of the manga club: its title climbs beside the cat's pen
    light = colours(p) @ (0.3, 0.6, 0.1)
    title = Image.new("L", (p.w, p.h), 0)
    ImageDraw.Draw(title).polygon([(43, 70), (70, 68), (70, 76), (59, 80), (56, 84), (49, 84), (49, 78), (43, 78)],
                                  fill=255)
    heal(p, grown((np.asarray(title) > 0) & (light < 128)) & rect(p, 43, 68, 74, 85), 3)
    stamp(p, dots("MANGA", TALL, rise=1), 45, 69, (48, 44, 52))
    stamp(p, dots("CLUB", TALL, rise=1), 58, 78, (48, 44, 52))


def draw(open_):
    library(open_(30, 7))
    corridor(open_(30, 18))
    shop(open_(30, 21))
    airport(open_(30, 25))
    airport(open_(30, 31))
    hall(open_(30, 43))
