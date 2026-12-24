"""Event pictures (32): licence card (1), blueprint sheets (6, 11, 28, 40), world map (35), plan photo (49)."""
import numpy as np

import gfx

ROWS = ["licence", "car-sheet", "jet-sheet", "robot-sheet", "battleship-sheet", "plan-photo", "world-map"]

# -- tiny capitals: rows of one glyph split by blanks ------------------------------------------------------------------
FIVE = """A .#. #.# ### #.# #.#
B ##. #.# ##. #.# ##.
C .## #.. #.. #.. .##
D ##. #.# #.# #.# ##.
E ### #.. ##. #.. ###
F ### #.. ##. #.. #..
G .## #.. #.# #.# .##
H #.# #.# ### #.# #.#
I ### .#. .#. .#. ###
J ..# ..# ..# #.# .#.
K #.# #.# ##. #.# #.#
L #.. #.. #.. #.. ###
M #...# ##.## #.#.# #...# #...#
N #..# ##.# #.## #..# #..#
O .#. #.# #.# #.# .#.
P ##. #.# ##. #.. #..
R ##. #.# ##. #.# #.#
S .## #.. .#. ..# ##.
T ### .#. .#. .#. .#.
U #.# #.# #.# #.# ###
V #.# #.# #.# #.# .#.
W #...# #...# #.#.# #.#.# .#.#.
X #.# #.# .#. #.# #.#
Y #.# #.# .#. .#. .#.
0 ### #.# #.# #.# ###
1 .#. ##. .#. .#. ###
2 ##. ..# .#. #.. ###
4 #.# #.# ### ..# ..#
5 ### #.. ##. ..# ##.
6 .## #.. ### #.# ###
7 ### ..# .#. .#. .#.
9 ### #.# ### ..# ##.
. . . . . #
, .. .. .. .# #.
: . # . # .
! # # # . #
' # # . . .
- ... ... ### ... ...
/ ..# ..# .#. #.. #..
_ ... ... ... ... ###"""

FOUR = """A .#. #.# ### #.#
B ##. ### #.# ##.
C .## #.. #.. .##
D ##. #.# #.# ##.
E ### ##. #.. ###
F ### #.. ##. #..
G .## #.. #.# .##
H #.# ### #.# #.#
I ### .#. .#. ###
K #.# ##. ##. #.#
L #.. #.. #.. ###
M #...# ##.## #.#.# #...#
N #..# ##.# #.## #..#
O .#. #.# #.# .#.
P ##. #.# ##. #..
Q .#. #.# #.# .##
R ##. #.# ##. #.#
S .## ##. ..# ##.
T ### .#. .#. .#.
U #.# #.# #.# ###
V #...# #...# .#.#. ..#..
W #...# #.#.# #.#.# .#.#.
X #.# .#. .#. #.#
Y #.# #.# .#. .#.
1 .#. ##. .#. ###
2 ##. ..# #.. ###
4 #.# #.# ### ..#
5 ### ##. ..# ##.
6 .## ##. #.# .#.
. . . . #
, .. .. .# #.
: # . . #
! # # . #
' # # . .
( .# #. #. .#
) #. .# .# #.
- ... ### ... ...
/ ..# .#. .#. #.."""


def alphabet(table):
    out = {}
    for line in table.split("\n"):
        char, *rows = line.split(" ")
        out[char] = np.array([[c == "#" for c in r] for r in rows])
    return out


FONT = {5: alphabet(FIVE), 4: alphabet(FOUR)}


def tiny(text, rows=5):
    parts = []
    for c in text:
        parts.append(np.zeros((rows, 2), bool) if c == " " else FONT[rows][c])
        parts.append(np.zeros((rows, 1), bool))
    return np.concatenate(parts[:-1], 1)


def write(p, text, x, y, colour, rows=5, align="left"):
    m = tiny(text, rows)
    x -= {"left": 0, "center": m.shape[1] // 2, "right": m.shape[1]}[align]
    p.mask(m, x, y, gfx.word(colour))
    return x + m.shape[1]


def grey(a):
    return a @ np.array([3, 6, 1]) // 10


# -- blueprint sheets --------------------------------------------------------------------------------------------------
INK, VALUE, DOT = (32, 48, 72), (56, 72, 88), (80, 96, 104)


def paper(p, box):
    p.fill(box, p.jp[202, 200] if p.key != (32, 40) else p.jp[203, 8])


def logo(p):
    paper(p, (222, 206, 75, 6))
    m = gfx.letters("GATE KEEPERS", "RacingSansOne-Regular", 8, slant=0.3, smooth=True, width=66)
    p.blend(np.minimum(m[:6].astype(int) * 3 // 2, 255).astype(np.uint8), 296 - m.shape[1], 206, INK)


def table(p, side, rows):
    """rows: (label, x where the value of that row starts, the row's middle in the original)."""
    x0, x1, tops = ((8, 147, (182, 187, 192, 197, 202, 207)) if side == "left" else
                    (160, 297, (173, 178, 183, 188, 193, 198)))
    if side == "left":
        p.copy((6, 174, 142, 8), 6, 173)  # the heading and its rule one row up: a gap over the first row
        paper(p, (6, 181, 142, 1))
    paper(p, (x0 - 2, tops[0], x1 - x0 + 2, tops[-1] - tops[0] + 5 - (side == "left")))
    for (label, value, middle), top in zip(rows, tops):
        end = write(p, label, x0, top, INK, rows=4)
        if isinstance(value, str):  # a value that was Japanese
            stop = x1 - 1 - tiny(value, 4).shape[1]
            write(p, value, x1 - 1, top, VALUE, rows=4, align="right")
        else:
            stop = value
            h = min(5, 212 - top) if side == "left" else 5
            p.copy((value, middle - 2, x1 - value, h), value, top)
        for x in range(end + 3, stop - 2, 3):
            p.px[top + 2, x] = gfx.word(DOT)


def car(p):
    table(p, "left", [("LENGTH", 133, 184), ("WIDTH", 133, 189), ("HEIGHT", 133, 193), ("WHEELBASE", 133, 198),
                      ("TREAD (F/R)", 125, 203), ("CURB WEIGHT", 136, 207)])
    table(p, "right", [("ENGINE", "2U AIR-COOLED FLAT-2 OHV", 175), ("BORE X STROKE", 281, 180),
                       ("DISPLACEMENT", 287, 184), ("MAX POWER", 276, 189), ("MAX TORQUE", 273, 194),
                       ("FUEL TANK", 290, 198)])
    logo(p)


def wipe_callout(p, box):
    """Take light grey writing off the green grid: a grid line is carried on along itself, the field along its row."""
    x, y, w, h = box
    a = p.rgb(px=p.jp).astype(int)
    light = a[:, :, 0] > 52
    g = a[:, :, 1]
    blank = g[8:200, 290:300]  # nothing is drawn at the right edge: rows of the grid
    across = {8 + k for k, v in enumerate(np.median(blank, 1)) if v > np.median(blank) + 8}
    for r in range(y, y + h):
        for c in range(x, x + w):
            if not light[r, c]:
                continue
            column = g[max(0, y - 14):y - 2, c]
            upright = np.median(column) > np.median(g[max(0, y - 14):y - 2, x:x + w]) + 8
            steps = [k for d in range(2, 60, 2) for k in (-d, d)]
            if upright and r not in across:
                p.px[r, c] = next(p.jp[r + d, c] for d in steps if not light[r + d, c] and r + d not in across)
            else:
                p.px[r, c] = next(p.jp[r, c + d] for d in steps
                                  if x - 40 < c + d < p.w and not light[r, c + d] and (c + d < x or c + d >= x + w))


def jet(p):
    table(p, "left", [("LENGTH", 135, 185), ("WINGSPAN", 135, 189), ("HEIGHT", 135, 194), ("WING AREA", 135, 198),
                      ("EMPTY WEIGHT", 134, 203), ("MAX TAKEOFF WEIGHT", 133, 208)])
    table(p, "right", [("ENGINE", 280, 176), ("THRUST", 281, 180), ("FUEL", 273, 185), ("MAX SPEED", 289, 189),
                       ("SERVICE CEILING", 285, 194), ("RANGE", 285, 198)])
    logo(p)
    light = (150, 156, 150)
    for box, text, x, y, align in (
            ((69, 19, 33, 5), "ENERGY DEVICE", 86, 19, "center"),
            ((47, 60, 30, 5), "M61 20MM VULCAN", 62, 60, "center"),
            ((203, 60, 28, 5), "70MM ROCKETS", 214, 60, "center"),
            ((255, 89, 18, 5), "FUEL DUMP", 264, 89, "center"),
            ((43, 124, 36, 5), "CANOPY RELEASE", 61, 124, "center"),
            ((156, 134, 24, 5), "A.E.G.I.S. EMBLEM", 157, 134, "left"),
            ((153, 64, 12, 5), "AILERON", 154, 64, "left"),
            ((161, 71, 11, 5), "FLAP", 162, 71, "left")):
        wipe_callout(p, box)
        write(p, text, x, y, light, align=align)


def battleship(p):
    table(p, "left", [("OVERALL LENGTH", 137, 185), ("WATERLINE LENGTH", 138, 189), ("FULL BEAM", 139, 194),
                      ("WATERLINE BEAM", 139, 198), ("DEPTH", 135, 203), ("NORMAL DISPLACEMENT", 135, 207)])
    paper(p, (159, 171, 138, 33))
    for k, line in enumerate(("NOTE: CREWMEN SAVED THE COLD DRIPS",
                              "FROM A COOLING DUCT UNDER A LADDER",
                              "IN TUBS AND BASINS, TO DO LAUNDRY",
                              "AND TO WIPE THEMSELVES DOWN.",
                              "'HUGE! WOW!' SUMS UP YAMATO: 256 M",
                              "AT WATERLINE, 246 FRAMES 1 M APART.")):
        write(p, line, 160, 173 + 5 * k, INK, rows=4)
    logo(p)


# -- licence card ------------------------------------------------------------------------------------------------------
def dark_on_cream(limit):
    return lambda a: grey(a) < limit


def pistol_edge(p):
    """For rows of the card: the first column of the pistol, which lies over the writing."""
    dark = grey(p.rgb(px=p.jp).astype(int)) < 50
    return {y: next((x for x in range(120, 158) if dark[y, x:x + 8].all()), 158) - 1 for y in range(35, 71)}


def licence(p):
    edge = pistol_edge(p)
    p.heal((89, 25, 66, 9), ink=dark_on_cream(200))
    title = gfx.letters("EARTH DEFENSE LICENSE", "SairaExtraCondensed-SemiBold", 11, smooth=True, spacing=0.3, width=65)
    p.blend(np.minimum(title.astype(int) * 5 // 4, 255).astype(np.uint8), 90, 30 - title.shape[0] // 2, (24, 20, 16))
    ink = (48, 40, 32)
    p.heal((89, 48, 34, 7), ink=dark_on_cream(200))
    p.heal((89, 54, 35, 7), ink=dark_on_cream(200))
    write(p, "BORN", 90, 49, ink)
    p.fill((109, 53, 15, 1), gfx.word(ink))  # the line to write on runs under the pistol
    write(p, "TYPE", write(p, "BLOOD", 89, 55, ink) + 2, 55, ink)  # a narrower gap: the pistol is close
    # expiry and the branch's name, under the pistol's shadow
    for y in range(60, 71):  # the pistol's shadow darkens the card: paper = a brighter pixel close by in the same light
        for x in range(116, min(156, edge[y])):
            near = [p.jp[r, c] for r in range(y - 2, y + 3) for c in range(x - 3, x + 4) if c < edge.get(r, 158)]
            light = grey(p.rgb(px=np.array([near]))[0].astype(int))
            p.px[y, x] = near[np.argsort(light)[len(near) * 4 // 5]]
    write(p, "TO 1971", 116, 65, (16, 16, 8))
    for y, x in edge.items():  # the pistol as it was
        p.px[y, x:158] = p.jp[y, x:158]
    p.heal((124, 71, 32, 5), ink=lambda a: a[:, :, 0] - a[:, :, 1] > 40)
    red = gfx.letters("AEGIS FAR EAST", "SairaExtraCondensed-Bold", 7, smooth=True, width=39)
    p.blend(np.minimum(red.astype(int) * 4 // 3, 255).astype(np.uint8), 156 - red.shape[1], 72, (192, 40, 24))
    # photo box
    p.heal((90, 71, 25, 9), ink=dark_on_cream(225))
    for k, word in enumerate(("PASTE", "PHOTO", "HERE!!")):
        write(p, word, 102, 62 + 6 * k, (112, 104, 88), align="center")


# -- world map ---------------------------------------------------------------------------------------------------------
def world_map(p):
    """The plate over the lower left creature. The other writing is 3 pixels high and stays (see the survey)."""
    p.fill((51, 94, 55, 7), p.jp[95, 58])
    write(p, "WE MADE THIS", 78, 95, (168, 152, 144), align="center")


def plan_photo(p):
    p.heal((108, 10, 49, 12), ink=lambda a: grey(a) > 45, grow=1)
    m = gfx.letters("ARTIST'S IMPRESSION", "SairaExtraCondensed-SemiBold", 12, smooth=True, spacing=0)
    p.blend(m, 133 - m.shape[1] // 2, 16 - m.shape[0] // 2, (208, 208, 208))


def draw(open_):
    licence(open_(32, 1))
    car(open_(32, 6))
    jet(open_(32, 11))
    logo(open_(32, 28))
    battleship(open_(32, 40))
    world_map(open_(32, 35))
    plan_photo(open_(32, 49))
