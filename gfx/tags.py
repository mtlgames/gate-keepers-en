"""Name tags and the surnames on gym shirts: conversation art (31, copies in 26) and event pictures (32).

Only the surname changes; the class lines ("2-A") are Latin already. A surname that does not fit a tag of 5-6 px
Japanese letters, unreadable in the original at 1x, is left as it is:
  31/2, 31/28 生沢 and 31/8, 31/30 朝霧 (IKUSAWA, ASAGIRI are wider than the tag); 31/10, 31/31 (Thunders), 31/11, 31/32
  (Feng), 31/15, 31/33 (Allumage): tag too narrow for the name; 31/13 (Hojo): hair covers the tag; 31/24: no readable
  name. 31/1 (torn jacket) and 31/6 (book in front) show no tag.
  32/12, 32/15, 32/17, 32/18, 32/25, 32/33, 32/46, 32/47 and the small tags of 32/2: marks of a few pixels, unreadable at
  1x, covered or too narrow for a surname.
  26/0, 26/2, 26/3, 26/4, 26/6, 26/7 copy tags kept above; 26/1 is written by the build from 31/5.
"""
import numpy as np
from PIL import Image, ImageFilter

import gfx

ROWS = ["event-name-tags", "art-name-tags", "option-name-tags"]

TINY = {
    "A": "010101111101101", "E": "111100110100111", "I": "11111", "K": "101101110101101",
    "N": "10011101101110011001", "O": "010101101101010", "U": "101101101101111", "Y": "101101010010010",
}  # 5 rows each; I is one pixel wide, N four


def tag(p, name, x, top, bottom, width, drop):
    """A surname in 3x5 letters on a small tag: the rows top..bottom of the tag are cleared, x.. width; drop[k] = how
    many pixels lower the tag stands at the k-th letter."""
    paper, ink = (244, 244, 244), (38, 34, 40)
    for k in range(width):
        d = round(drop[-1] * k / (width - 1))
        p.paint(Image.new("RGB", (1, bottom - top), paper), x + k, top + d)
    glyphs = [np.array([c == "1" for c in TINY[ch]]).reshape(5, -1) for ch in name]
    pen = x + (width - sum(m.shape[1] + 1 for m in glyphs) + 1) // 2
    for m, d in zip(glyphs, drop):
        p.blend(m.astype(np.uint8) * 255, pen, top + 1 + d, ink)
        pen += m.shape[1] + 1


def surname(p, name, centre, size, width, erase, angle=0.0, colour=(34, 30, 38), font="SairaExtraCondensed-Bold",
            spacing=0, weight=0.0, keep=None):
    """A surname lettered on cloth. erase = boxes holding the Japanese: thin dark strokes there are healed away. The
    English is turned by `angle` degrees (clockwise) round `centre` and stays off skin, hair and whatever is coloured."""
    for box in erase:
        x, y, w, h = box
        rgb = p.rgb()[y - 4:y + h + 4, x - 4:x + w + 4].astype(int)
        light = Image.fromarray((rgb.sum(2) // 3).astype(np.uint8))
        ground = light.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
        thin = (np.asarray(ground).astype(int) - np.asarray(light).astype(int) > 22)[4:-4, 4:-4]
        cloth = np.ptp(rgb[4:-4, 4:-4], axis=2) < 48
        mine = thin & cloth
        if keep:  # keep(x, y) is False on the outlines of arms and sleeves, which are thin and dark too
            mine &= keep(*np.meshgrid(np.arange(x, x + w), np.arange(y, y + h)))
        p.heal(box, ink=lambda a, m=mine: m, grow=0 if keep else 1)
    grey = gfx.letters(name, font, size, smooth=True, width=width, spacing=spacing)
    im = Image.fromarray(grey)
    if angle:
        im = im.rotate(-angle, Image.BICUBIC, expand=True)
    grey = np.asarray(im).astype(float)
    h, w = grey.shape
    x, y = round(centre[0] - w / 2), round(centre[1] - h / 2)
    rgb = p.rgb()[y:y + h, x:x + w].astype(int)
    grey = (grey * (np.ptp(rgb, axis=2) < 48) * (rgb.sum(2) > 250)).astype(np.uint8)  # arms, braid, hair in front
    p.blend(grey, x, y, colour)
    if weight:
        p.blend(grey, x, y, colour, strength=weight)


def ukiya(p):
    tag(p, "UKIYA", 81, 112, 118, 18, (0, 0, 0, 0, 0))


def konoe(p):
    tag(p, "KONOE", 73, 110, 116, 20, (0, 0, 1, 1, 2))


def draw(open_):
    ukiya(open_(31, 0))
    konoe(open_(31, 4))
    konoe(open_(31, 29))

    # gym shirts of the conversation art
    surname(open_(31, 3), "IKUSAWA", (105, 118.5), 14, 40, [(85, 112, 15, 13), (107, 112, 19, 13)], weight=0.3)
    surname(open_(31, 5), "KONOE", (71, 119.5), 16, 38, [(50, 111, 20, 14), (72, 112, 18, 15)], angle=3, weight=0.3)
    surname(open_(31, 7), "SAKIMORI", (74, 120.5), 13, 24, [(56, 112, 16, 16), (71, 115, 14, 13)], angle=3, weight=0.2,
            keep=lambda x, y: x > 65 - (y - 112) * 0.6)
    surname(open_(31, 9), "ASAGIRI", (105, 115), 15, 32, [(90, 108, 16, 14), (111, 104, 15, 19)], weight=0.3,
            keep=lambda x, y: x < 126 - (y - 112) * 0.4)

    # event pictures
    p = open_(32, 2)
    for y in (126, 129, 132):  # the left stroke of 近 beside the hand, too faint for the healing below
        p.copy((111, 121, 3, 3), 104, y)
    surname(p, "KONOE", (119.5, 129.5), 13, 28, [(103, 123, 17, 13), (120, 124, 14, 11)], angle=2,
            colour=(70, 66, 74), weight=0.4, keep=lambda x, y: x > 102.5 + (y - 123) * 0.5)
    p = open_(32, 37)
    surname(p, "IKUSAWA", (74.5, 98), 10, 24, [(64, 90, 22, 15)], angle=29, colour=(84, 80, 92), weight=0.5)
    surname(p, "SAKIMORI", (189, 104), 13, 30, [(176, 94, 15, 17), (188, 100, 13, 17)], angle=30,
            colour=(84, 80, 92), weight=0.5)
    surname(open_(32, 45), "SAKIMORI", (220.5, 158.5), 10, 22, [(214, 151, 17, 13)], angle=28, colour=(56, 52, 62),
            weight=0.15)
