"""Title logo (0/0), battle sheet (0/4), name screen (0/8), screen adjustment (0/13), disclaimer (0/19), end card (34/4)."""
import random

import gfx
import numpy as np

ROWS = ["title-logo", "battle-ui", "name-entry-ui", "adjust-screen", "disclaimer", "end-card", "school-ui"]


def grow(m, left=1, right=1, up=1, down=1):
    """The letters with a border of so many pixels; the picture grows by the same."""
    h, w = m.shape
    out = np.zeros((h + up + down, w + left + right), bool)
    for dx in range(left + right + 1):
        for dy in range(up + down + 1):
            out[dy:dy + h, dx:dx + w] |= m
    return out


def logo(p):
    """GATE KEEPERS as one strip of 605 x 47 (a pixel is two screen lines high), cut into the sheet's three pieces."""
    c = gfx.Canvas(605, 47)
    m = gfx.letters("GATE KEEPERS", "RacingSansOne-Regular", 38, xscale=2.35, slant=0.9, width=560)
    h, w = m.shape
    x, y = 26 + (575 - w) // 2, 3
    for k in range(18, 0, -1):         # the red block goes back to the lower left
        c.mask(grow(m), x - 1 - k, y - 1 + k * 5 // 18, 9 if k == 18 else 10)
    c.mask(grow(m), x - 1, y - 1, 9)
    c.mask(m, x, y, 15)
    edge = m & ~np.roll(m, -1, 0)      # a darker line along the lower edges, as on the original
    c.mask(edge, x, y, 13)
    p.fill((0, 0, 248, 96), 0)
    p.fill((144, 96, 112, 48), 0)
    c.paste((0, 0, 248, 47), p, 0, 0)
    c.paste((248, 0, 248, 47), p, 0, 48)
    c.paste((496, 0, 109, 47), p, 144, 96)


def banner(p, text, box, face, soft, edge=7, size=22):
    """Slanted letters with an edge and lines of wind to the left, fading out. The wind stays inside the box."""
    x, y, w, h = box
    pick = random.Random(text)
    m = gfx.letters(text, "RacingSansOne-Regular", size, xscale=0.8, slant=0.25, width=w - 6)
    mh, mw = m.shape
    c = gfx.Canvas(w, h)
    left, top = w - mw - 3, (h - mh) // 2  # the edge needs two pixels: with one, its end stood alone behind the word
    c.mask(grow(m), left - 1, top - 1, edge)
    around = c.px == edge
    c.mask(m, left, top, face)
    c.mask(m & ~np.roll(m, 1, 1), left, top, soft)
    for row in range(h):
        ends = [k for k in range(1, w) if around[row, k] and not c.px[row, k - 1]]
        for k in ends:
            fade = [7] * pick.randint(0, 3) + [6, 5, 4, 3, 2, 1][pick.randint(0, 2):]
            for n, index in enumerate(fade):
                if k - 1 - n < 0 or c.px[row, k - 1 - n]:
                    break
                c.px[row, k - 1 - n] = index
    c.paste((0, 0, w, h), p, x, y)


def battle(p):
    p.fill((0, 192, 212, 49), 0)
    banner(p, "EARTH  DEFENSE", (0, 192, 114, 24), 13, 12)
    banner(p, "START", (114, 192, 68, 24), 13, 12)
    banner(p, "!!", (182, 192, 22, 24), 13, 12)
    banner(p, "COMPLETE", (0, 217, 68, 24), 11, 10)
    banner(p, "FAILED", (72, 217, 68, 24), 15, 14)
    banner(p, "CONTINUES", (144, 217, 68, 24), 9, 8)
    dark = 1
    p.rows((168, 53, 38, 14), [52, 53, 54, 67])                       # ターン
    p.mask(gfx.pixel("Turn"), 170, 56, dark)                          # on one line with the number
    p.rows((160, 129, 72, 11), [128, 140])                            # はい　いいえ
    p.mask(gfx.pixel("Yes"), 165, 130, dark)
    p.mask(gfx.pixel("No"), 202, 130, dark)


BUTTONS = [("Delete", (216, 89, 30, 12)), ("Next", (216, 105, 30, 12)), ("Back", (176, 121, 30, 12)), ("OK", (208, 121, 30, 12))]


def names(p):
    p.fill((23, 19, 97, 16), 13)
    p.shades("NAME ENTRY", (23, 19, 97, 16), "SairaExtraCondensed-Bold", 20, [14, 15, 15], xscale=1.3, width=94)
    p.fill((40, 44, 16, 12), 13)
    p.fill((160, 44, 16, 12), 13)
    for text, right in (("Last:", 55), ("First:", 175)):
        m = gfx.pixel(text)
        p.mask(m, right - m.shape[1], 46, 15)
    for text, box in BUTTONS:
        p.fill(box, 9)
        p.put(gfx.letters(text, "SairaExtraCondensed-Bold", 13, xscale=1.1, width=26), box, 5)
    p.fill((58, 138, 28, 11), 8)        # red, unlike the others
    p.put(gfx.letters("Cancel", "SairaExtraCondensed-Bold", 13, width=27), (58, 138, 28, 11), 5)
    for x in (98, 138, 178, 218):       # カナ, 英数, 漢字, かな: every page shows the same letters now
        p.fill((x - 4, 139, 26, 10), 7)
        p.put(gfx.pixel("ABC"), (x, 139, 22, 11), 5)


def adjust(p):
    p.copy((17, 141, 112, 24), 17, 112)
    p.copy((18, 112, 11, 11), 18, 112)                                # ×
    p.copy((18, 124, 47, 11), 18, 124)                                # START/○
    for x, y, text in ((32, 113, "button: default"), (67, 125, "button: OK")):
        p.mask(gfx.pixel(text), x, y, 12)
    writing = np.zeros(p.px.shape, bool)
    writing[184:203, 192:287] = grow(np.isin(p.jp[184:203, 192:287], (4, 6)))[1:-1, 1:-1]
    writing[:, 270:] &= np.isin(p.jp[:, 270:], (4, 6))                # the lines of the corner frame stay
    p.px[writing] = np.roll(p.jp, 22, 0)[writing]
    p.put(gfx.letters("GATE KEEPERS", "RacingSansOne-Regular", 15, slant=0.25, width=74), (195, 186, 78, 14), 4)
    # カラー in its bubble, whose outline stands at 38..41 and 65..68
    for y in range(181, 192):
        p.px[y, 42:65 if y < 188 else 61] = [(2, 1, 1, 2, 1, 2, 2)[(x * 3 + y * 5) % 7] for x in range(42, 65 if y < 188 else 61)]
    word = [".##.......#.........",     # narrower than the game's font, whose r ran into the outline
            "#..#......#.........",
            "#.....##..#..##..#.#",
            "#....#..#.#.#..#.##.",
            "#....#..#.#.#..#.#..",
            "#..#.#..#.#.#..#.#..",
            ".##...##..#..##..#.."]
    p.mask(np.array([[c == "#" for c in row] for row in word]), 43, 182, 14)


def disclaimer(p):
    ramp = list(range(2, 16))
    c = gfx.Canvas(496, 256)
    for y, text in ((16, "This game is a work of fiction."), (82, "Any names of persons or organizations in it"),
                    (150, "bear no relation to real ones.")):
        c.shades(text, (0, y - 12, 496, 44), "CrimsonText-SemiBold", 30, ramp, xscale=1.0, width=480)
    p.fill((0, 0, 512, 256), 0)
    c.paste((0, 0, 248, 256), p, 0, 0)
    c.paste((248, 0, 248, 256), p, 256, 0)


def draw(open_):
    logo(open_(0, 0))
    battle(open_(0, 4))
    names(open_(0, 8))
    adjust(open_(0, 13))
    disclaimer(open_(0, 19))
    open_(30, 2).fill((90, 106, 97, 12), 0)          # 昭和 年 月 日: a leftover, the date is text (asm/text.asm, story_date)
    p = open_(34, 4)
    p.fill((0, 0, 60, 120), 15)
    for y, text in ((16, "The"), (62, "End")):
        p.shades(text, (0, y, 60, 44), "CrimsonText-SemiBold", 34, list(range(14, 0, -1)), width=52)
