"""Chapter title cards (15/0-28).

The game puts a title together from tiles of a 240x60 sheet: tile n >= 10 is 24x20 pixels at column n % 10 of row n // 10
(tools/cards.py). The letters slide in from the right, one tile after the other (80032D74). An English title is one long
picture cut into tiles 10, 11, 12... and three tables follow it: tiles, their number, and x where the first one stops.
Five cards have two lines; the program knows them by chapter: tiles of the first line and x of the second.
"""
import json
import pathlib

import arc
import cards as sheet
import gfx

ROWS = ["chapter-cards"]

LAYOUT, COUNT, LEFT = sheet.LAYOUT, 0x800C26B4, 0x800C26D4
FIRST = 0x3140219D0                                  # the titles of the chronicle, 30 bytes each
TWO = {6: 7, 7: 7, 12: 7, 13: 7, 16: 5}              # chapter: tiles of its first line
TILE = 24
GAPS = 0x800331C0, 0x80033418                        # one empty pixel between two tiles, in each line
RAMP = [15, 13, 11, 9, 7, 5, 3, 1]                   # faintest edge .. full ink
SIZE = 21


def titles():
    path = pathlib.Path(__file__).resolve().parent.parent / "script" / "option.json"
    text = {e["id"]: e["en"] for e in json.loads(path.read_text(encoding="utf8"))}
    return [text[f"{FIRST + 30 * i:X}"] for i in range(29)]


def lines(chapter, title):
    """[(text, tiles)] of a card."""
    if chapter not in TWO:
        width = gfx.letters(title, "CrimsonText-SemiBold", SIZE, smooth=True).shape[1]
        tiles = -(-(width + 2) // TILE)
        if tiles > 12:
            tiles = 12
        return [(title, tiles)]
    if " (" in title:
        a, b = title.split(" (")
        return [(a, TWO[chapter]), ("(" + b, 4)]
    a, b = title.split(" Out ")
    return [(a, TWO[chapter]), ("Out " + b, 7)]


def draw(open_):
    for chapter, title in enumerate(titles()):
        p = open_(15, chapter)
        p.fill((0, 0, p.w, p.h), 0)
        n = 0
        for text, tiles in lines(chapter, title):
            line = gfx.Canvas(tiles * TILE, 20)
            squeeze = min(1.0, (tiles * TILE - 1) / gfx.letters(text, "CrimsonText-SemiBold", SIZE, smooth=True).shape[1])
            line.shades(text, (0, 0, tiles * TILE, 20), "CrimsonText-SemiBold", SIZE, RAMP, xscale=squeeze)
            for k in range(tiles):
                line.paste((k * TILE, 0, TILE, 20), p, n % 10 * TILE, 20 + n // 10 * 20)
                n += 1


def patch(program):
    for address in GAPS:                             # addiu v0,v0,1 -> addiu v0,v0,0
        if bytes(program[arc.off(address):arc.off(address) + 4]) != bytes([1, 0, 0x42, 0x24]):
            raise ValueError(f"{address:08X}: not the instruction expected")
        gfx.poke(program, address, [0, 0, 0x42, 0x24])
    for chapter, title in enumerate(titles()):
        n = sum(tiles for _, tiles in lines(chapter, title))
        gfx.poke(program, LAYOUT + 12 * chapter, [10 + k for k in range(n)] + [99] * (12 - n))
        gfx.poke(program, COUNT + chapter, [n])
        if chapter not in TWO:
            gfx.poke(program, LEFT + chapter, [155 - TILE * n // 2])
