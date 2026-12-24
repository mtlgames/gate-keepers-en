"""Character profiles, 32/51-66: eight characters, two pages each (the Japanese: work/gfx/profiles/jp.txt).

The boxes are a darkened copy of a checkered background: inside one cell of the checker the box has one colour, and the white
writing only makes pixels brighter. So the clean box is found cell by cell (and in the soft pixel rows between cells).
"""
import numpy as np
from PIL import Image, ImageDraw

import gfx

ROWS = ["profile-pages"]

# the checker: where its cells meet (the first edge, the distance to the next) across and down, in pixels
XGRID = (11.75, 23.75)
YGRID = (19.75, 21.45)
SOFT = 2.0                    # pixels this near an edge are a mix of the two cells

FACTS = (185, 6, 109, 150)    # the box of the first page
STORY = (126, 6, 168, 204)    # the box of the second
PLATE = (199, 189, 76, 18)    # the name on the plate
NAME_WIDTH = 70               # of its English: clear of the dash at its right
LABELS = ("Class", "Hobby", "Skill", "Club", "Reads", "Treasure", "Family")

FACE, SIZE = "SairaExtraCondensed-SemiBold", 13
INK = (232, 232, 232)
MARGIN = 3
INDENT = 10                   # of a fact's further lines
PITCH = 12                    # from one baseline to the next
GAP = 6                       # the least between paragraphs, where a whole empty line doesn't fit

# name, voice, then the values in the order of LABELS ("\n" = a new line in the value), then the biography
PAGES = [
    ("Kaoru Konoe", "Naoko Takano",
     ("Year 1, Class A", "Baseball games", "Cooking, laundry", "Track team", "Koichi Jidai,\nShojo Friend",
      "Her late mom's\npendant", "Dad,\n2 kid brothers,\n2 kid sisters"),
     ("She's athletic enough to compete at the Olympics in track and field. Devoted to her family, she's a hard-working "
      "girl with a paper route who helps make ends meet.",
      "When it comes to romance, she's a real late bloomer. In fact, she seems to loathe the very subject. A bit of a "
      "prude, it would appear.",
      "She has a fierce complex about boys and hates to lose at anything. Perhaps that's why she flies off the handle "
      "the moment anyone treats her like a girl.")),
    ("Francine", "Junko Iwao",
     ("Year 1, Class A", "Western movies", "Quick draw", "None", "Kinema Junpo,\nScreen",
      "Western star photo clippings", "Grandpa, Dad,\nMom, big brother,\nbig sister"),
     ("A girl transferred from A.E.G.I.S.'s French Branch to the Gate Keepers squad of the Far East Branch.",
      "Though born and raised in France, she loves Westerns and talks a funny, English-accented lingo. Yet she has "
      "never once been to America.",
      "She's as cheerful as can be and has friends in every class. Her goal seems to be making a thousand friends. But "
      "that's the flip side of her loneliness: however many friends she made, the depths of her heart stayed unfilled, "
      "and that was her dilemma.")),
    ("Ruriko Ikusawa", "Ayako Kawasumi",
     ("Year 2, Class A", "Records, piano", "First aid", "Archery team", "Seventeen,\nTeen Look",
      "Beatles Japan\ntour program", "Dad, Mom,\nkid brother"),
     ("Top grades, good at every sport and perfectly behaved, with long chestnut hair and a big ribbon as her "
      "trademarks. A model student who is also class representative.",
      "A caring big-sister type, she has the full trust of the other members. Her strong sense of duty sometimes makes "
      "her hard on the hero. She can never keep quiet about wrongdoing, and she can be inflexible.",
      "In fact, she and the hero once lived near each other (in Aoyama, Tokyo) and were \"childhood friends\" who often "
      "played together in a vacant lot.")),
    ("Misao Sakimori", "Hiroko Konishi",
     ("Year 2, Class A", "Reading, pen pals", "Penmanship,\n2nd-dan abacus", "None", "Akahata,\nBungei Shunju,\nGaro",
      "\"War and Peace\"", "Mom, stepfather"),
     ("A quiet girl who loves books and is always holed up in the library. She usually mumbles in a voice so small that "
      "no one can make it out, and often they really can't.",
      "As her love of books on politics and ideas suggests, she can be argumentative. She appears to have an interest "
      "in the student movement.",
      "Ever since her mother remarried, she has been under the delusion that everyone around her does nothing but lie "
      "to her, so she sometimes reacts hysterically.")),
    ("Reiko Asagiri", "Mayumi Iizuka",
     ("Year 3, Class A", "Souvenirs from\nall over Japan", "Napping anywhere", "None", "Kinder Book",
      "A Dakko-chan\nfrom Dad when\nshe was little", "Dad, Mom,\n3 big sisters"),
     ("A gentle, easygoing young lady. She talks in her own leisurely way but can't keep pace with those around her, "
      "and it seems classmates used to bully her for it when she was little...",
      "Though a member of the Gate Keepers who defend the Earth, she is frail. She often has anemic spells, at morning "
      "assembly for instance, and gets carried off to the infirmary.",
      "She is also clever with her hands, and puts on puppet shows for less fortunate children with dolls she makes "
      "herself.")),
    ("June", "Kikuko Inoue",
     ("Year 3, Class A", "Hunting", "X Attack", "None", "TIME, LIFE\n(U.S. editions)",
      "A combat knife\nfrom her boyfriend", "Mother"),
     ("A combat professional transferred from A.E.G.I.S.'s North American Branch to the Gate Keepers squad of the Far "
      "East Branch. Utterly confident in her abilities, she at first looked down on the hero, who was new to fighting.",
      "Inside, though, she is surprisingly warm-hearted, with a sense of duty far stronger than most. That is what "
      "makes her seem cold.",
      "Her fiance Johnny was murdered by Reiji Kageyama, and at first she bore the Invaders a hatred close to "
      "bloodlust.")),
    ("Fei", "Chinami Nishimura",
     ("Special Course", "Chinese cooking,\nplaying with dogs\nand cats", "Being very limber", "None", "Taiyo",
      "Folk crafts her\nbrother left behind","Grandparents,\nparents, big brother"),
     ("A girl from A.E.G.I.S.'s Shanghai Branch who is a fine cook. In class, too, she treats everyone to the Chinese "
      "dishes she's so proud of.",
      "She has a knack for making friends with any animal in an instant, and believes every living thing in this world "
      "is a friend.",
      "Her thinking is remarkably mature for a 12-year-old, because of a sad experience in her homeland. She wanted to "
      "become a fine grown-up as soon as she could and save all the people in the world.")),
    ("Yukino Hojo", "Masami Suzuki",
     ("Special Course", "Hyakunin Isshu,\nshell matching", "Reciting waka\nfrom memory", "None",
      "Man'yoshu,\nKokin Wakashu", "Memories of\nhappier days", "Unknown"),
     ("She has no friends but Hisame, the stoat that rides on her shoulder, and rarely lets her feelings show.",
      "Hundreds of years ago, while pining for a beloved who would never return, she stopped the flow of time around "
      "herself.",
      "Whether that was the power of the Gate of Ice and Snow can no longer be known. But as she waited on through the "
      "long years, her emotions froze over, and nothing in the world could interest or move her any more...")),
]


def width(text):
    return gfx.font(FACE, SIZE).getlength(text)


def wrap(text, room, first=None):
    """Lines of at most `room` pixels (the first one `first`); "\\n" breaks a line. Raises on a word wider than its line."""
    out = []
    for part in text.split("\n"):
        line = ""
        for w in part.split():
            fits = first if first is not None and not out else room
            if line and width(f"{line} {w}") > fits:
                out.append(line)
                line, fits = w, room
            else:
                line = f"{line} {w}".lstrip()
            if width(line) > fits:
                raise ValueError(f"profiles: {line!r} is wider than {fits} pixels")
        out.append(line)
    return out


def spread(sides, lines, grid):
    """How the checker goes over an edge: for each pixel along the axis (the columns of `lines`, rows of pure background
    of many images) the share of the cell after the nearest edge, 0 to 1 (a little beyond: the picture was sharpened)."""
    first, step = grid
    share = np.zeros(sides)
    for p in range(sides):
        k = int(np.floor((p - first) / step + 0.5))      # the nearest edge
        edge = first + k * step
        share[p] = p > edge
        before, after = int(edge - SOFT - 1), int(edge + SOFT + 2)
        if abs(p - edge) > SOFT or before < 0 or after >= sides:
            continue
        rise = lines[:, after] - lines[:, before]
        clear = np.abs(rise) >= 6
        if clear.any():
            share[p] = np.median((lines[clear, p] - lines[clear, before]) / rise[clear])
    return share


def weights(start, size, grid, share):
    """[pixel, cell]: how much of each cell a pixel of start..start+size shows; with the number of the first cell."""
    first, step = grid
    at = np.arange(start, start + size)
    edge = np.floor((at - first) / step + 0.5).astype(int)   # cell k lies before edge k, cell k + 1 after it
    low = edge.min()
    out = np.zeros((size, edge.max() - low + 2))
    for row, (p, k) in enumerate(zip(at, edge)):
        out[row, k - low] = 1 - share[p]
        out[row, k - low + 1] = share[p]
    return out, low


def clean(pic, box, across, down):
    """Take the writing out of a box: read each cell's colour where nothing is written (the commonest) and lay the
    checker out again, soft edges included."""
    x, y, w, h = box
    wx, x_low = weights(x, w, XGRID, across)
    wy, y_low = weights(y, h, YGRID, down)
    cells = np.zeros((wy.shape[1], wx.shape[1], 3))
    xs, ys = np.arange(x, x + w), np.arange(y, y + h)
    for j in range(wy.shape[1]):
        for i in range(wx.shape[1]):
            cols = xs[(np.abs(xs - (XGRID[0] + (x_low + i - 0.5) * XGRID[1])) < XGRID[1] / 2 - SOFT)]
            rows = ys[(np.abs(ys - (YGRID[0] + (y_low + j - 0.5) * YGRID[1])) < YGRID[1] / 2 - SOFT)]
            if len(cols) and len(rows):
                values, counts = np.unique(pic.jp[np.ix_(rows, cols)], return_counts=True)
                under = int(values[counts.argmax()])
                cells[j, i] = [under >> s & 31 for s in (0, 5, 10)]
            elif (wy[:, j, None] * wx[None, :, i]).any():
                raise ValueError(f"{pic.key}: nowhere to read a cell of the checker in {box}")
    rgb = np.einsum("yj,jic,xi->yxc", wy, cells, wx)
    pic.px[y:y + h, x:x + w] = gfx.word(rgb * 8) & 0x7FFF | pic.jp[y:y + h, x:x + w] & 0x8000


def checker(pics):
    """spread() across and down, from the background round the boxes of all the pages."""
    light = [sum((p.jp >> s & 31).astype(float) for s in (0, 5, 10)) for p in pics]
    across = spread(304, np.concatenate([v[[0, 1, 2, 3, 4, 214, 215]] for v in light]), XGRID)
    down = spread(216, np.concatenate([v[:, 298:304].T for v in light]), YGRID)
    return across, down


def write(pic, text, x, baseline, box):
    """One line of smooth letters, its left end at x."""
    f = gfx.font(FACE, SIZE)
    left, top, right, bottom = f.getbbox(text, anchor="ls")
    bx, by, bw, bh = box
    if x + left < bx + MARGIN or x + right > bx + bw - MARGIN or baseline + top < by + MARGIN or baseline + bottom > by + bh - MARGIN:
        raise ValueError(f"{pic.key}: {text!r} leaves the box")
    grey = Image.new("L", (bw, 24), 0)
    ImageDraw.Draw(grey).text((x - bx, 16), text, font=f, fill=255, anchor="ls")
    pic.blend(np.asarray(grey), bx, baseline - 16, INK)


def facts(pic, voice, values, edges):
    clean(pic, FACTS, *edges)
    bx, by, bw, bh = FACTS
    left = bx + MARGIN + 1
    room = bx + bw - MARGIN - left
    lines = [(left, f"(CV: {voice})")]
    for label, value in zip(LABELS, values):
        head = f"{label}: "
        parts = wrap(value, room - INDENT, room - int(width(head) + 1))
        lines.append((left, head + parts[0]))
        lines += [(left + INDENT, line) for line in parts[1:]]
    pitch = min(PITCH, (bh - 2 * MARGIN - 13) / (len(lines) - 1))
    if pitch < 11:
        raise ValueError(f"{pic.key}: {len(lines)} rows of facts don't fit")
    for k, (x, text) in enumerate(lines):
        write(pic, text, x, by + MARGIN + 10 + int(k * pitch), FACTS)


def story(pic, paragraphs, edges):
    clean(pic, STORY, *edges)
    bx, by, bw, bh = STORY
    left = bx + MARGIN + 1
    blocks = [wrap(p, bx + bw - MARGIN - left) for p in paragraphs]
    count = sum(map(len, blocks))
    room = bh - 2 * MARGIN - 13                      # from the first baseline to the last
    extra = min(PITCH, (room - (count - 1) * PITCH) // (len(blocks) - 1))  # the empty space between paragraphs
    if extra < GAP:
        raise ValueError(f"{pic.key}: {count} lines of biography don't fit")
    baseline = by + MARGIN + 10
    for block in blocks:
        for line in block:
            write(pic, line, left, baseline, STORY)
            baseline += PITCH
        baseline += extra


def plate(pic, name):
    x, y, w, h = PLATE
    part = pic.jp[y:y + h, x:x + w]
    light = sum((part >> s & 31).astype(int) for s in (0, 5, 10))
    values, counts = np.unique(part[light > light.max() * 0.75], return_counts=True)
    grey = tuple(int(values[counts.argmax()] >> s & 31) << 3 for s in (0, 5, 10))
    under, counts = np.unique(part, return_counts=True)
    pic.fill(PLATE, under[counts.argmax()])          # the plate is one colour
    m = gfx.letters(name, "SairaExtraCondensed-Bold", 15, smooth=True, spacing=0.4, width=NAME_WIDTH)
    if m.shape[1] > w or m.shape[0] > h:
        raise ValueError(f"{pic.key}: the name {name!r} has {m.shape[1]}x{m.shape[0]} pixels")
    pic.blend(m, x + 1, y + (h - m.shape[0]) // 2, grey)


def draw(open_):
    edges = checker([open_(32, i) for i in range(51, 67)])
    for k, (name, voice, values, paragraphs) in enumerate(PAGES):
        first, second = open_(32, 51 + 2 * k), open_(32, 52 + 2 * k)
        facts(first, voice, values, edges)
        plate(first, name)
        story(second, paragraphs, edges)
