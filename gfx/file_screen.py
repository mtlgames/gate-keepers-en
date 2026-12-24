"""Save and load screens: the panels (0/11), the messages (0/12) and the chapter titles (0/15).

A message is a row of sprites: piece numbers, x and y stand in small tables of the program, the pieces' texture
rectangles in three tables of 79 bytes. Here a piece is an English phrase, shared by all messages that have it; the other
slots of a message get blank pieces (each number once in a message: the game links the sprites themselves into its
drawing list). See the result: python -X utf8 tools/debug/pieces.py --build --picture FILE
"""
import json
import re
import struct

import arc
import gfx

ROWS = ["save-messages", "file-select-ui", "file-select-titles"]

# -- messages ----------------------------------------------------------------------------------------------------------
U, V, W, COUNT = 0x80015DA4, 0x80015DF4, 0x80015E44, 79
MIDDLE, LEFT = 152, 64  # the window's middle; the left edge of the text beside the face
YES, NO, YES2, NO2 = 1, 2, 57, 58  # Yes and No keep their pieces and places: the cursor is drawn there by code
CURSOR = {"Yes": 4, "No": 12}  # to the middle of the cursor, which is as wide as the Japanese words: 24 and 36
REMOVE = 97, ["Don't remove", "the memory card."]
BLOCKS = 81, ["There aren't enough free blocks"]

# ((table of pieces, of x, of y), slots, which Yes/No, lines); a line is (y, phrases). None: the place is set in code.
TABLES = [
    ((0x800CD924, 0x800CD928, 0x800CD92C), 4, "", [(81, ["You need", "a system file"]), (96, ["to use Option mode."])]),
    ((0x800CD930, 0x800CD938, 0x800CD940), 5, "yn", [(82, ["Delete this data?"])]),
    ((0x800CD948, 0x800CD950, 0x800CD958), 5, "", [(81, ["There is no", "Gate Keepers"]), (96, ["save data."])]),
    ((0x800CD960, 0x800CD964, 0x800CD968), 4, "", [(82, ["Saving..."]), REMOVE]),
    ((0x800CD96C, 0x800CD974, 0x800CD97C), 6, "yn", [(75, ["You can't save unless you"]), (89, ["format it. Go on anyway?"])]),
    ((0x800CD984, 0x800CD964, 0x800CD988), 4, "", [(82, ["Loading..."]), REMOVE]),
    ((0x800CD98C, 0x800CD994, 0x800CD99C), 6, "", [(82, ["Checking", "the memory card..."]), (97, ["Don't remove", "it."])]),
    ((0x800CD9A4, 0x800CD9A8, 0x800CD9AC), 3, "", [(81, ["There is no", "memory card"]), (96, ["in slot 1."])]),
    ((0x800CD9B0, 0x800CD9B4, 0x800CD9B8), 4, "yn", [(82, ["Go back to the game?"])]),
    ((0x800CD9BC, 0x800CD9C0, 0x800CD9C4), 4, "", [BLOCKS, (96, ["for", "a system file."])]),
    ((0x800CD9C8, 0x800CD9CC, 0x800CD9D0), 3, "", [BLOCKS, (96, ["on", "the memory card."])]),
    ((0x800CD9D4, 0x800CD9DC, 0x800CD9E4), 7, "yn", [(75, ["The memory card is not"]), (89, ["formatted. Format it now?"])]),
    ((0x800CD9F4, 0x800CD9EC, 0x800CD9F0), 4, "yn", [(79, ["Load?"])]),
    ((0x800CDA00, 0x800CDA04, None), 3, "", [(89, ["The data has been deleted."])]),
    ((0x800CDA08, 0x800CDA10, 0x800CDA18), 7, "", [(82, ["Deleting the data..."]), REMOVE]),
    ((0x800CDA20, 0x800CDA24, 0x800CDA28), 4, "yn", [(82, ["Save", "a system file?"])]),
    ((0x800CDA2C, 0x800CDA30, None), 4, "", [(89, ["Loading failed."])]),
    ((0x800CDA3C, 0x800CDA44, 0x800CDA4C), 5, "yn", [(82, ["Go on without saving?"])]),
    ((0x800CDA54, 0x800CDA58, 0x800CDA5C), 4, "yn2", [(174, ["Overwrite this file?"])]),
    ((0x800CDA60, None, 0x800CDA64), 3, "yn2", [(174, ["Save to this file?"])]),
    ((0x800CDA68, 0x800CDA70, 0x800CDA78), 5, "yn2", [(174, ["Load this data?"])]),
    # beside the face; its pieces are the table of the check in the window
    ((None, 0x800CDA80, 0x800CDA88), 6, "left", [(174, ["Checking", "the memory card..."]), (188, ["Don't remove", "it."])]),
]
# Messages whose piece numbers are fixed in code.
FIXED = {0: "Save?", 26: "Save complete.", 33: "Load complete.", 14: "Creating a system file.", 10: "Formatting...",
         11: "Formatting complete.", 37: "Please insert", 36: "DISC 1.", 38: "DISC 2.", 70: "This is the wrong disc.",
         66: "Checking", 67: "the disc...", 39: "Please choose a file."}
BLANK_FIXED = [9, 34, 71, 72, 68, 69]
PAD = {26: 30}  # its x and y come from one number in the code (89): blank columns before the text


def ink(text):
    return gfx.pixel(text).shape[1]


def line(phrases, left=False):
    """[(phrase, x)] of a line, in the middle of the window or beside the face."""
    x = LEFT if left else MIDDLE - ink(" ".join(phrases)) // 2
    return [(p, x + ink(" ".join(phrases[:k + 1])) - ink(p)) for k, p in enumerate(phrases)]


def cells():
    """{phrase: width with the blank column after it}. A phrase that begins another one is found there."""
    out = {t for *_, lines in TABLES for _, phrases in lines for t in phrases} | set(FIXED.values()) | {"There is no", "disc."}
    out = {t: ink(t) + 1 for t in sorted(out) if not any(o != t and o.startswith(t) for o in out)}
    for k, pad in PAD.items():
        out[FIXED[k]] += pad
    return out | {"Yes": 24, "No": 24}


def sheet():
    """{phrase: (u, v, width)} of every phrase."""
    widths = cells()
    rooms = [(0, y, 256) for y in range(0, 156, 12)] + [(192, 201, 62), (192, 217, 62), (0, 217, 54)]
    at = gfx.shelves(widths, rooms)
    out = {t: (*at[t], widths[t]) for t in widths}
    for t in {t for *_, lines in TABLES for _, phrases in lines for t in phrases} | set(FIXED.values()) | {"disc."}:
        if t not in out:
            u, v, _ = out[next(o for o in widths if o.startswith(t))]
            out[t] = u, v, ink(t) + 1
    return out


def pieces():
    """({piece: phrase or None}, {phrase: piece} of the free numbers, [blank numbers])"""
    what = {YES: "Yes", YES2: "Yes", NO: "No", NO2: "No"} | FIXED | dict.fromkeys(BLANK_FIXED)
    free = [k for k in range(COUNT) if k not in what]
    number = {}
    for t in [t for *_, lines in TABLES for _, phrases in lines for t in phrases] + ["disc."]:
        if t not in number:
            number[t] = free.pop(0)
            what[number[t]] = t
    return what | dict.fromkeys(free), number, free


def set_low(program, address, old, new):
    """The number of an `addiu`, checked against the original."""
    at = arc.off(address)
    if struct.unpack_from("<H", program, at)[0] != old:
        raise ValueError(f"{address:08X}: not the number expected")
    struct.pack_into("<h", program, at, new)


def messages(program):
    what, number, blank = pieces()
    rects = sheet()
    for k in range(COUNT):
        for table, value in zip((U, V, W), rects[what[k]] if what[k] else (255, 0, 0)):
            gfx.poke(program, table + k, [value])
    for k, t in ((YES2, "Yes"), (NO2, "No")):  # these two stand in lists, under the question's left edge
        gfx.poke(program, U + k, [rects[t][0] + CURSOR[t]])
        gfx.poke(program, W + k, [rects[t][2] - CURSOR[t]])

    def get(table, n):
        return list(program[arc.off(table):arc.off(table) + n])

    for (kt, xt, yt), n, ask, lines in TABLES:
        keep = {"yn": (YES, NO), "yn2": (YES2, NO2)}.get(ask, ())
        old = get(kt, n) if kt else []
        slots = [(number[p], x, y) for y, phrases in lines for p, x in line(phrases, ask in ("yn2", "left"))]
        slots += [(k, get(xt, n)[old.index(k)] if xt else 0, get(yt, n)[old.index(k)] if yt else 0) for k in keep]
        if len(slots) > n:
            raise ValueError(f"{lines}: {len(slots)} pieces for {n} slots")
        slots += [(b, LEFT, slots[0][2]) for b in blank[:n - len(slots)]]
        for table, column in ((kt, 0), (xt, 1), (yt, 2)):
            if table:
                gfx.poke(program, table, [s[column] for s in slots])

    def words(table, *n):
        gfx.poke(program, table, struct.pack(f"<{len(n)}I", *n))

    # "There is no disc." / "Please insert DISC n.": two messages with their first line in common
    there, disc = line(["There is no", "disc."])
    words(0x80015EC4, number["There is no"], number["disc."], *blank[:3])
    words(0x80015EB0, there[1], disc[1], *[LEFT] * 3)
    please, one = line(["Please insert", "DISC 1."])
    for table, xs, k in ((0x80015ED8, 0x80015EE8, 38), (0x80015EF8, 0x80015F08, 36)):
        words(table, 37, k, *blank[3:5])
        words(xs, please[1], one[1], LEFT, LEFT)
    # Places in the code. "This is the wrong disc.": piece 70 from a table, then two pieces at a start and a step
    words(0x80015EA4, line([FIXED[70]])[0][1], LEFT, LEFT)
    step = one[1] - please[1]
    set_low(program, 0x80078F04, 0xA7, please[1])  # x = this - s3, s3 += 0x60 a piece
    set_low(program, 0x80078F1C, 0x60, -step)
    set_low(program, 0x80079128, 0x47, one[1])
    set_low(program, 0x80079174, 0x60, -step)
    check, rest = line(["Checking", "the disc..."])
    gfx.poke(program, 0x800CDA38, [check[1], rest[1], LEFT, LEFT])
    gfx.poke(program, 0x800CD9F8, [line([FIXED[0]])[0][1]])
    for address, old, k, back in ((0x80078A40, 0x59, 33, 0), (0x80079DC4, 0x43, 14, 0),
                                  (0x80079EAC, 0x5F, 10, 72), (0x8007A008, 0x47, 11, 72)):
        set_low(program, address, old, line([FIXED[k]])[0][1] - back)  # 10 and 11 stand 72 to the right of a blank 9


def draw_messages(p):
    p.fill((0, 0, 256, 156), 0)
    for box in ((192, 200, 28, 14), (220, 201, 36, 13), (192, 216, 64, 14), (0, 216, 56, 14)):
        p.fill(box, 0)
    before = CURSOR |{FIXED[k]: pad for k, pad in PAD.items()}
    at = sheet()
    for t in cells():
        p.mask(gfx.pixel(t), at[t][0] + before.get(t, 0), at[t][1] + 1, 1)


# -- chapter titles ----------------------------------------------------------------------------------------------------
TU, TV, TW = 0x80015D44, 0x80015D64, 0x80015D84
HIGH = 11  # rows of a title; the Japanese has 12, and the English needs one line more in the same place


def titles():
    """{title number: text} as script/ has them; the part is a piece of its own, two pixels after the title."""
    entries = json.loads((gfx.ROOT / "script/option.json").read_text(encoding="utf-8"))
    rows = [e["en"].replace("[nl]", " ").strip() for e in entries if e["kind"] == "chapter title"]
    return {k: re.sub(r" \(Part \d\)$", "", t) for k, t in enumerate(rows[:29])} | {29: "(Part 1)", 30: "(Part 2)"}


def title_cells():
    widths = {t: ink(t) + 1 for t in titles().values()}
    return widths, gfx.shelves(widths, [(0, y, 256) for y in range(0, 132, HIGH)])


# -- drawing -----------------------------------------------------------------------------------------------------------
def panel(p):
    """0/11: the file panel and the list of buttons."""
    dark, light = 1, 14
    clean = [23, 24]                      # rows of the file panel between its lines of writing
    p.rows((109, 10, 50, 12), clean)      # レベル
    p.rows((109, 24, 34, 13), clean)      # クリア
    p.rows((163, 24, 14, 13), clean)      # 回
    p.rows((137, 36, 44, 16), clean)      # まで終了
    # the box of the title grows to the right: its right edge again further on, its lines above and below longer
    edge = p.jp[37:51, 134:138].copy()
    p.px[37, 134:177] = p.jp[37, 120]
    p.px[50, 134:177] = p.jp[50, 120]
    p.tile((130, 38, 47, 12), (100, 38, 30, 12))
    p.px[37:51, 174:178] = edge
    for text, x, y in (("Level", 109, 11), ("Clears", 109, 26), ("Done", 2, 39)):
        p.mask(gfx.pixel(text), x + 1, y + 1, light)
        p.mask(gfx.pixel(text), x, y, dark)
    for y, text in ((67, "OK"), (82, "Exit"), (96, "Choose block"), (111, "Delete data"), (127, "Change page")):
        p.rows((34, y - 1, 73, 13), [80, 81, 94, 95, 109, 110, 125, 126, 141, 142])
        p.mask(gfx.pixel(text), 36, y + 1, light)
        p.mask(gfx.pixel(text), 35, y, dark)


def draw(open_):
    draw_messages(open_(0, 12))
    panel(open_(0, 11))
    p = open_(0, 15)
    p.fill((0, 0, 256, 132), 0)
    for text, (x, y) in title_cells()[1].items():
        p.mask(gfx.pixel(text), x, y, 1)


def patch(program):
    messages(program)
    set_low(program, 0x80075F70, 12, HIGH)
    widths, at = title_cells()
    for k, text in titles().items():
        for table, value in zip((TU, TV, TW), (*at[text], widths[text])):
            gfx.poke(program, table + k, [value])
