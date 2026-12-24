"""Textures of the battle maps, group 10 (256x256, 256 colours, eight palettes; a map uses only some of them).

Parts left in Japanese inside redrawn rows: the upright platform sign (10/7, 4-pixel characters), the
vending machine fronts (10/7), the round bus stop and its timetable and the destination boards of the buses (10/31).
"""
import numpy as np
from PIL import Image, ImageFilter

import gfx
import tim

ROWS = ["map-shops", "map-station", "map-roads", "map-stadium", "map-circuit"]
KEPT = {
    "map-street": "the plate over the tunnel and the post by it carry 3-5 pixel strokes: not readable at 1x",
    "map-crowd": "the crowd's banners are dashes 3 pixels high: not readable at 1x",
}
PALETTES = {3: range(1, 8), 29: range(1, 7), 7: range(1, 5), 31: range(0, 7), 33: (0, 1), 35: (0,)}

# -- small letters: rows of bits, top to bottom -------------------------------------------------------------------------
SMALL = {  # 5 rows
    "A": "010 101 111 101 101", "B": "110 101 110 101 110", "C": "011 100 100 100 011", "D": "110 101 101 101 110",
    "E": "111 100 110 100 111", "F": "111 100 110 100 100", "G": "011 100 101 101 011", "I": "1 1 1 1 1",
    "K": "101 101 110 101 101", "L": "100 100 100 100 111", "M": "10001 11011 10101 10001 10001",
    "O": "010 101 101 101 010", "R": "110 101 110 101 101", "S": "011 100 010 001 110", "T": "111 010 010 010 010",
    "U": "101 101 101 101 111", "W": "10001 10001 10101 10101 01010", "!": "1 1 1 0 1",
    "0": "111 101 101 101 111", "1": "1 1 1 1 1", "2": "110 001 010 100 111", "3": "110 001 010 001 110",
    "4": "101 101 111 001 001", "5": "111 100 110 001 110", "6": "011 100 111 101 111", "7": "111 001 010 010 010",
    "8": "111 101 111 101 111", "9": "111 101 111 001 110",
}
TALL = {  # 7 rows
    "A": "010 101 101 111 101 101 101", "B": "110 101 101 110 101 101 110", "C": "011 100 100 100 100 100 011",
    "D": "110 101 101 101 101 101 110", "E": "111 100 100 110 100 100 111", "G": "011 100 100 101 101 101 011",
    "I": "111 010 010 010 010 010 111", "J": "001 001 001 001 101 101 010", "K": "101 101 110 100 110 101 101",
    "L": "100 100 100 100 100 100 111", "N": "1001 1101 1101 1011 1011 1001 1001", "O": "010 101 101 101 101 101 010",
    "P": "110 101 101 110 100 100 100", "Q": "0100 1010 1010 1010 1010 1100 0110", "R": "110 101 101 110 101 101 101",
    "S": "011 100 100 010 001 001 110", "T": "111 010 010 010 010 010 010", "U": "101 101 101 101 101 101 111",
    "V": "10001 10001 10001 01010 01010 00100 00100", "Z": "111 001 001 010 100 100 111",
    "-": "00 00 00 11 00 00 00",
}


def dots(text, font, gap=1, space=2):
    """A line in the small letters as a True/False picture."""
    cells = [None if c == " " else np.array([[b == "1" for b in r] for r in font[c].split()]) for c in text]
    width = sum(space if c is None else c.shape[1] + gap for c in cells) - gap
    out, x = np.zeros((len(next(iter(font.values())).split()), width), bool), 0
    for c in cells:
        if c is None:
            x += space
        else:
            out[:, x:x + c.shape[1]] |= c
            x += c.shape[1] + gap
    return out


# -- signs on a paletted texture ----------------------------------------------------------------------------------------
class Sheet:
    def __init__(self, p):
        self.p, self.i = p, p.key[1]
        self.rgb = np.stack([np.array([tim.rgb(c) for c in p.cluts[k]], float) for k in PALETTES[self.i]])
        self.light = (self.rgb @ (0.3, 0.6, 0.1)).mean(0)
        warm = self.rgb[..., 0] - (self.rgb[..., 1] + self.rgb[..., 2]) / 2
        self.red = warm.mean(0)

    def sign(self, box, polarity=-1, step=35, ink=None, keep=None, down=False):
        """A sign in box (x, y, w, h): takes the writing off and returns what paint() needs. polarity: -1 dark letters,
        1 light ones; step: how far in brightness a letter pixel is from the paper; keep: pixels that stand in front;
        down: fill from the clean pixels above and below instead of those beside."""
        x, y, w, h = box
        cut = slice(y, y + h), slice(x, x + w)
        old = self.p.jp[cut]
        light = self.light[old]
        paper = np.percentile(light, 50)
        writing = (light - paper) * polarity > step
        if ink is not None:
            writing = ink(old)
        front = np.zeros(old.shape, bool) if keep is None else keep[cut]
        writing &= ~front
        colours = np.unique(old[~front])
        core = old[writing] if writing.any() else old.ravel()
        order = np.argsort(self.light[core] * -polarity)
        colour = self.rgb[:, core[order[:max(1, len(order) // 2)]]].mean(1)  # palette, rgb
        grown = np.asarray(Image.fromarray(writing.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3))) > 0
        grown &= ~front
        new = self.p.px[cut]
        rng = np.random.default_rng(x * 251 + y)
        plain = np.abs(light - paper) < 30
        for r in range(h):
            clean = np.flatnonzero(~grown[r] & ~front[r] & plain[r])
            for c in np.flatnonzero(grown[r]):
                above = np.flatnonzero(~grown[:, c] & ~front[:, c])
                if down and len(above):
                    new[r, c] = old[rng.choice(above[np.argsort(np.abs(above - r), kind="stable")[:2]]), c]
                elif len(clean) >= 4:
                    near = clean[np.argsort(np.abs(clean - c), kind="stable")[:6]]
                    new[r, c] = old[r, rng.choice(near)]
                else:
                    new[r, c] = rng.choice(old[~grown & ~front & plain])
        return box, colour, colours, front

    def paint(self, sign, m, x=None, y=None, colour=None):
        """A picture of letters (True/False or 0..255 coverage) at x, y; default: the middle of the sign."""
        (bx, by, bw, bh), own, colours, front = sign
        colour = own if colour is None else colour
        h, w = m.shape
        x = bx + (bw - w) // 2 if x is None else x
        y = by + (bh - h) // 2 if y is None else y
        a = m.astype(float) / (1 if m.dtype == bool else 255)
        choice = self.rgb[:, colours]  # palette, colour, rgb
        for r in range(h):
            for c in range(w):
                Y, X = y + r, x + c
                if a[r, c] < 0.15 or (by <= Y < by + bh and bx <= X < bx + bw and front[Y - by, X - bx]):
                    continue
                under = self.rgb[:, self.p.px[Y, X]]
                want = under + (colour - under) * min(1.0, a[r, c])
                self.p.px[Y, X] = colours[((choice - want[:, None]) ** 2).sum((0, 2)).argmin()]

    def paper(self, box, source):
        """Widen a plate: repeat its blank column `source` over box."""
        x, y, w, h = box
        for k in range(w):
            self.p.px[y:y + h, x + k] = self.p.jp[y:y + h, source[k % len(source)]]


def smooth(text, size, width, spacing=0.5):
    m = gfx.letters(text, "SairaExtraCondensed-Bold", size, smooth=True, width=width, spacing=spacing)
    return np.where(m < 80, 0, m)  # no haze above round letters


# -- the maps -----------------------------------------------------------------------------------------------------------
def shops(open_):
    for i in (3, 29):
        s = Sheet(open_(10, i))
        s.paper((134, 50, 4, 12), [139, 140])
        sign = s.sign((137, 52, 39, 9))
        narrow = {**TALL, "N": "110 101 101 101 101 101 101"}  # the board ends at 175: a column stays free on both sides
        s.paint(sign, dots("GONZO BOOKS", narrow, space=1), 135, 52)
    sign = s.sign((193, 3, 51, 8))  # s: 10/29
    s.paint(sign, dots("SADO LIQUORS", TALL), y=3)


def station(open_):
    s = Sheet(open_(10, 7))
    word = dots("KIOSK", SMALL)
    for box in ((28, 1, 19, 6), (86, 49, 19, 5), (28, 146, 19, 5), (152, 75, 21, 7)):
        s.paint(s.sign(box, step=28), word)


def roads(open_):
    s = Sheet(open_(10, 31))
    mark = s.sign((164, 33, 10, 27), polarity=1, step=30)
    for k, c in enumerate("STOP"):
        s.paint(mark, dots(c, {"S": "0111 1000 0110 0001 1110", "T": "11111 00100 00100 00100 00100",
                               "O": "0110 1001 1001 1001 0110", "P": "1110 1001 1110 1000 1000"}), y=35 + 6 * k)
    for y in (198, 238):
        side = s.sign((159, y - 3, 31, 11), polarity=1, step=16, down=True)
        s.paint(side, dots("TAMA BUS", {**SMALL, "A": "010 101 111 101 101"}), y=y + 1)


def stadium(open_):
    s = Sheet(open_(10, 33))
    clock = s.sign((129, 0, 40, 7), ink=lambda old: s.red[old] > 25)
    s.paper((129, 0, 40, 7), [136])
    s.paint(clock, dots("WORLD TIME", SMALL), y=1)

    innings = s.sign((139, 37, 79, 8), polarity=1, step=30)
    for n, x in enumerate((143, 149, 155, 162, 168, 174, 180, 186, 193, 199, 205, 212), 1):
        m = dots(str(n), SMALL)
        s.paint(innings, m, x - m.shape[1] // 2, 39)

    strip = s.sign((133, 71, 84, 11), polarity=1, step=22, down=True)
    s.paint(strip, dots("GO FOR IT!", SMALL), 134, 75)
    s.paint(strip, dots("SPOVITAN D", TALL), 174, 73)

    # one blurred character each beside two name boxes, read as 主 and 塁 (a guess): the plate umpire, the base umpires
    for y, text in ((8, "PU"), (22, "BU")):
        s.paint(s.sign((128, y, 8, 11), polarity=1, step=30), dots(text, TALL), 128, y + 2)

    # the game draws the strip left of x = 142 twice: no letter may stand there (it read "SA SAKURA COLOR")
    s.paint(s.sign((130, 85, 62, 14), polarity=1, step=24), smooth("SAKURA COLOR", 11, 48), 143, 88)
    s.paint(s.sign((128, 110, 64, 13), polarity=1, step=24), smooth("CHOCOLATE", 11, 60, 1.2), y=111)
    s.paint(s.sign((202, 139, 22, 10), polarity=1, step=30), dots("GATE", TALL), y=140)
    s.paint(s.sign((128, 219, 106, 11), polarity=1, step=30), smooth("KEEPERS VS INVADER ARMY", 11, 103))

    for box, text in (((242, 5, 12, 67), "WHITE LYAN"), ((227, 85, 11, 67), "TOBACCO LYAN")):
        sign = s.sign(box, ink=lambda old: s.light[old] < 120, down=True)
        m = smooth(text, 11, 62)
        s.paint(sign, np.rot90(m, -1).copy())  # read from the top down


def circuit(open_):
    s = Sheet(open_(10, 35))
    p = s.p

    # the rings hanging in front of the motor company's board
    y, x = np.indices(p.px.shape)
    rings = (((x - 202) ** 2 + (y - 176) ** 2 <= 36) | ((x - 223) ** 2 + (y - 180) ** 2 <= 42))
    rings &= (s.light[p.jp] < 75) & (s.red[p.jp] < 20)
    motor = s.sign((182, 178, 74, 14), ink=lambda old: s.red[old] > 11, keep=rings)
    s.paint(motor, smooth("GONZO MOTOR", 12, 68, 0.8), y=180)

    blue = s.rgb[0][:, 2] - s.rgb[0][:, 0]
    jell = s.sign((23, 225, 39, 12),ink=lambda old: blue[old] > 14)
    s.paint(jell, dots("SUPER JELL", {**TALL, "L": "10 10 10 10 10 10 11"}), 25, 228)
    burnt = (s.light[p.jp] < 45) & (blue[p.jp] < 14)
    second = s.sign((23, 241, 39, 12),ink=lambda old: blue[old] > 14, keep=burnt)
    s.paint(second, dots("SUPER", TALL), 25, 244, colour=jell[1])

    coke = s.sign((92, 225, 34, 13), step=22)
    s.paint(coke, dots("KOKE-COLA", {**TALL, "L": "10 10 10 10 10 10 11"}), y=229)

    # the plate that repeats round the pit building; by its strokes デンソープラグ, best guess
    plate = s.sign((1, 183, 22, 8), ink=lambda old: s.red[old] > 14)
    s.paint(plate, dots("DENSO", TALL), y=183, colour=np.array([[136.0, 8.0, 16.0]]))  # the strokes' darkest red: thin letters

    # the script on the red label, in two lines
    red = s.sign((75, 227, 16, 13), ink=lambda old: s.light[old] > 75)
    white = np.array([[205.0, 190.0, 190.0]])
    for text, row in (("KOKE", 228), ("COLA", 234)):
        s.paint(red, dots(text, SMALL), y=row, colour=white)


def draw(open_):
    shops(open_)
    station(open_)
    roads(open_)
    stadium(open_)
    circuit(open_)
