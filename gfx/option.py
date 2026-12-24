"""Option mode: menu sheet (20/0), profile cards (20/3), song titles (23/0), lyrics (25/0-7)."""
import struct

import arc
import gfx

ROWS = ["option-ui", "profile-cards", "song-titles", "lyrics"]

# -- 20/0: menu --------------------------------------------------------------------------------------------------------
YELLOW, RED, DARK = 11, 4, 1
# Menu entries: x, y on the screen, width, u, v stand in five tables of four bytes; they end at x 232.
MENU = 0x800CDAC2  # x[4], y[4], width[4], u[4], v[4]: movies, album, songs, chronicle
MENU_TEXT = {"MOVIE REPLAY": (8, 64, 104), "ALBUM": (8, 80, 88), "SONG STROLL": (120, 64, 112), "CHRONICLE": (0, 232, 80)}
# Album: name plates, as width[9], u[9], v[9]; every table has three bytes of filling behind it.
PLATES = 0x80016538
NAMES = ["Kaoru Konoe", "Francine Allumage", "Ruriko Ikusawa", "Misao Sakimori", "Reiko Asagiri", "June Thunders",
         "Feng Feiling", "Yukino Hojo", "Keiko Ochiai, Secretary"]


def title(p, text, box, size, xscale=1.0, red=True, slant=0.3, right=None):
    """right = so many pixels free at the right end, instead of the middle of the box."""
    x, y, w, h = box
    border = 2 if red else 1
    m = gfx.letters(text, "RacingSansOne-Regular", size, xscale=xscale, slant=slant, width=w - 2 * border - (right or 0))
    x += (w - m.shape[1]) // 2 if right is None else w - m.shape[1] - border - right
    y += (h - m.shape[0]) // 2
    for reach, index in ((2, DARK), (1, RED)) if red else ((1, DARK),):
        for dx in range(-reach, reach + 1):
            for dy in range(-reach, reach + 1):
                if abs(dx) + abs(dy) <= reach + (reach == 1):
                    p.mask(m, x + dx, y + dy, index)
    p.mask(m, x, y, YELLOW)


def plate(name):
    return gfx.letters(name, "CrimsonText-SemiBold", 14, xscale=0.84, smooth=True)


def plate_cells():
    widths = {n: plate(n).shape[1] + 4 for n in NAMES}
    # the rows of the Japanese names: 80-96 from x 188, 96-144 whole
    return widths, gfx.shelves(widths, [(188, 80, 64)] + [(0, y, 240) for y in (96, 112, 128)])


def menu(p):
    p.fill((0, 32, 184, 32), 0)
    p.fill((176, 0, 80, 32), 0)
    p.fill((0, 64, 240, 80), 0)
    p.fill((240, 80, 16, 16), 0)  # the end of 防人 操
    p.fill((0, 232, 88, 16), 0)
    title(p, "OPTION", (0, 32, 128, 32), 28, xscale=1.15)
    title(p, "YES", (128, 32, 56, 32), 26, red=False)
    title(p, "NO", (176, 0, 80, 32), 26, red=False)
    for text, (x, y, w) in MENU_TEXT.items():
        title(p, text, (x, y, w, 16), 15, right=0 if text == "CHRONICLE" else 2)  # whose box ends 2 pixels before the others
    title(p, "GATE KEEPERS", (100, 80, 87, 16), 14)
    widths, at = plate_cells()
    for n, (x, y) in at.items():
        grey = plate(n)
        if p.px[y:y + 16, x:x + widths[n]].any():
            raise ValueError(f"{n}: something else stands in the place of this plate")
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                p.mask(grey > 60, x + 2 + dx, y + 2 + dy, 14)
        p.mask(grey > 60, x + 2, y + 2, 13)
        p.mask(grey > 110, x + 2, y + 2, 12)
        p.mask(grey > 165, x + 2, y + 2, 1)
    # 達成度 on its paper
    p.tile((4, 210, 60, 18), (4, 144, 60, 16))
    p.shades("Complete", (8, 211, 56, 16), "CrimsonText-SemiBold", 17, [13, 12, 1], width=53)


# -- 20/3: profile cards -----------------------------------------------------------------------------------------------
CARDS = [  # born, age, sign, blood type, from; two cards a row
    ("Jul 31, 1953", 15, "Leo", "A", "Kanagawa"), ("Oct 19, 1951", 17, "Libra", "A", "Chicago, America"),
    ("Sep 20, 1953", 15, "Virgo", "B", "Cherbourg, France"), ("Mar 3, 1957", 12, "Pisces", "O", "Jiangsu, China"),
    ("Apr 4, 1952", 16, "Aries", "A", "Tokyo"), ("Jul 14, 19??", 11, "Cancer", "O", "Birthplace unknown"),
    ("Nov 15, 1952", 16, "Scorpio", "AB", "Saitama"), ("Feb 4, 1945", 24, "Aquarius", "B", "Tokyo"),
    ("Jan 1, 1952", 17, "Capricorn", "O", "Aichi")]
# The sprites of the disc messages get their numbers in the code of 8008A9xx: (address, old word, new word).
R = {"0": 0, "v0": 2, "v1": 3, "t0": 8, "t2": 10, "t5": 13, "t6": 14, "t7": 15, "s0": 16, "s3": 19}


def li(register, value):
    return 0x24000000 | R[register] << 16 | value


def store(op, register, offset, base):
    return {"sh": 0xA4000000, "sb": 0xA0000000}[op] | R[base] << 21 | R[register] << 16 | offset


DISC_CODE = [
    (0x8008AA0C, li("v0", 0x60), li("v0", 0x68)),                    # "This is the wrong disc.": width
    (0x8008AA1C, li("t0", 0x52), li("t0", 0x68)),                    # x of it and of "Please insert DISC n."
    (0x8008AA30, li("s3", 0x39), li("s3", 0)),                       # して下さい, twice: no width
    (0x8008AA40, li("s0", 0x21), li("s0", 0)),                       # セット, twice
    (0x8008AA68, li("v1", 0x58), li("v1", 0x62)),                   # "Please insert DISC n.": width
    (0x8008AAE0, li("v0", 0x5A), li("v0", 0x6C)),                    # "Checking the disc...": x
    (0x8008AAE4, li("t0", 0x4C), li("t0", 0x68)),                    # y of it, and x of the messages without a disc
    (0x8008AAFC, store("sh", "t0", 0xA, "v1"), store("sh", "t5", 0xA, "v1")),
    (0x8008AB00, li("v1", 0x30), li("v1", 0x60)),                    # "There is no disc.": width and row
    (0x8008AB18, store("sb", "t7", 0xD, "v0"), store("sb", "t6", 0xD, "v0")),
    (0x8008AB50, store("sh", "t2", 0x10, "v0"), store("sh", "0", 0x10, "v0")),  # されていません
    (0x8008AB70, li("v1", 0x34), li("v1", 0x60)),                    # "Please insert DISC n." again
    (0x8008ABB4, li("v0", 0x0A), li("v0", 0)),                       # を
]


def cards(p):
    paper = (4, 5)
    for k, (born, age, sign, blood, home) in enumerate(CARDS):
        x, y = k % 2 * 120, k // 2 * 48
        p.fill((x, y, 120, 44), 15)
        speckle = open_pic.jp[144:160, 4:124]                         # clean paper of 20/0
        for row in range(44):
            p.px[y + row, x:x + 120] = speckle[row % 16]
        for row, left, right in ((3, born, f"Age {age}"), (17, sign, f"Blood type {blood}"), (31, home, "")):
            m = gfx.pixel(left)
            p.mask(m, x + paper[0], y + row, 1)
            if right:
                m = gfx.pixel(right)
                p.mask(m, x + 116 - m.shape[1], y + row, 1)
    # プロフィール on its dark tab, read from the bottom up
    p.fill((126, 194, 16, 40), 1)
    m = gfx.letters("PROFILE", "SairaExtraCondensed-Bold", 16, xscale=1.2, width=38)
    p.mask(m[::-1].T[:, ::1], 126 + (16 - m.shape[0]) // 2, 194 + (40 - m.shape[1]) // 2, 15)
    # the disc messages: black letters, index 4
    p.fill((146, 190, 110, 66), 0)
    p.fill((0, 238, 256, 18), 0)
    for text, x, y in (("Please insert DISC 1.", 152, 0xC0), ("Please insert DISC 2.", 152, 0xCC),
                       ("This is the wrong disc.", 152, 0xD8), ("There is no disc.", 152, 0xE4), ("Checking the disc...", 8, 0xF0)):
        p.mask(gfx.pixel(text), x, y + 1, 4)


# -- 23/0: song titles -------------------------------------------------------------------------------------------------
SONGS = ["Eternal Boy", "Love Voltage \u221e", "Tolstoy in Late Autumn", "Love Like a Balloon", "Long-Haired Commando",
         "Annin Tofu Love", "Land Where Dreams Dance", "Dreaming of Our Tryst"]  # in the order of the tables
SONG_W, SONG_U, SONG_V, SONG_X = 0x800CDAA0, 0x800CDAA8, 0x800CDAB0, 0x800CDAB8  # x: the middle is 152


def song_cells():
    widths = {t: gfx.pixel(t.replace(" \u221e", "")).shape[1] + (17 if "\u221e" in t else 1) for t in SONGS}
    rooms = [(160, y, 96) for y in range(0, 192, 12)] + [(0, 200, 256), (0, 212, 256)]
    return widths, gfx.shelves(widths, rooms)


def songs(p):
    p.fill((160, 0, 96, 72), 0)
    p.fill((0, 200, 160, 24), 0)
    for text, (x, y) in song_cells()[1].items():
        m = gfx.pixel(text.replace(" \u221e", ""))
        p.mask(m, x, y + 1, 1)
        if "\u221e" in text:                                          # the sign itself is the Japanese sheet's
            p.copy((120, 200, 12, 12), x + m.shape[1] + 3, y)


# -- 25/0-7: lyrics, up to ten lines of 256 pixels ---------------------------------------------------------------------
LYRICS = [
    ["Clouds go drifting through a faraway sky", "The storm has passed, and light comes shining in",
     "I know you will be standing there", "Your right hand raised in victory",
     "I know them all, your pain and your tears", "The sad nights you got through all alone",
     "I want to send you love, with all my heart", "I have been watching you all this time",
     "Longing to hold you from behind", "But now you are a warrior, strong and brave"],
    ["The wind is dazzling bright", "I chase you as you run", "It's like the whole field shines",
     "You wipe the sweat from your brow", "And turn around and smile", "When our eyes meet, my heart goes thump-thump",
     "V-O-L-T-A-G-E! I'm serious about love", "V-O-L-T-A-G-E! I'm crazy for you", "In a dash, I won't lose to anyone",
     "But I'm at that sentimental age"],
    ['I have read "War and Peace"', "It moved me deeply", "I would so like you to know it, too", "So let me lend you this book",
     "Let us debate the love that lies past all conflict", "These youthful days of ours", "Go hurrying by",
     "Stay by my side a little longer", "I only murmur it, deep in my heart", "Lu lu lu..."],
    ["I found it in the schoolyard", "A dandelion in a hurry", "Blooming in the sun, all snug and warm",
     "It's so nice here... Come quickly", "This feeling is like a balloon", "Love, floating softly in the sky",
     "Catch it, and hold on tight", "Don't let it slip from your hand", "It's a promise, it's a promise", "Pin-ky-swear..."],
    ["The smell of gunpowder clings to my long hair", "Hunting the foe, I run the battlefield again today",
     "Hating sin and evil, I stake my life to guard the peace", "Fierce lightning, burning, pierced deep in my heart",
     "Hey, give me more pain", "So that I never come to love the fight, ah, ah", "My long hair sways in the wind of the blast",
     "I close in on the enemy, quick as a spark", "Hating sin and evil, till the day peace returns", "I stake my life..."],
    ["A gentle breeze, and butterflies flitting by", "Green caterpillar on the cabbage, I like you",
     "Marbles of seven colors, a golden street flute", "Its wistful melody, I like it so much",
     "Up on the hill, that's where I'll meet him", "We'll send paper balloons flying", "Spring is petals, a blizzard of flowers",
     "The flowers are pink, the color of dreams", "In my nap I dreamed I was eating annin tofu", "I want to tell him that I like him"],
    ["Francine! They only have to hear the name", "And all make way: a quick draw of 0.3 seconds",
     "I'm No. 1 in the West, the unbeaten gunman", "Land where dreams dance, I close my eyes and see",
     "Oh! My dream, a country I have yet to see", "One day I'll go to America", "Francine! With a pretty smile",
     "I shoot right through your heart", "A quick draw of 0.3 seconds", "If you beat me, I will give you a kiss"],
    ["The yellow roses fall, and I break a spray", "At every passing season", "Steps drew near in the snow; where are they now?",
     "The moon rose on white rapids as I waited", "To the sleeve that gave its vow", "He will come, one day",
     "Time moves on, and all things pass away", "Night upon night, yet he I wait for does not come",
     "I hide it, but it rises still", "Our tryst, that far-off night"],
]


def lyrics(p, lines):
    p.fill((0, 0, p.w, p.h), 0)
    for k, text in enumerate(lines):
        m = gfx.pixel(text)
        if m.shape[1] > 254:
            raise ValueError(f"lyrics: {m.shape[1]} pixels: {text}")
        p.mask(m, (256 - m.shape[1]) // 2, 12 * k, 1)


PARTS, MOST = 0xA6, 50  # 20/2: for each song four tables of 50 halfwords: x, width, first and last moment of a part; -1 = none


def sung_parts(d):
    """File 20/2 with the parts the white runs over (asm/text.asm) scaled from the Japanese lines to the English ones."""
    out = bytearray(d)
    for song, lines in enumerate(LYRICS):
        at = PARTS + 8 * MOST * song
        xs, widths = (struct.unpack_from(f"<{MOST}h", d, at + 2 * MOST * k) for k in range(2))
        groups = []
        for k in range(MOST):
            if xs[k] < 0:
                break
            if not k or xs[k] < xs[k - 1] + widths[k - 1]:  # further left: the next line
                groups.append([])
            groups[-1].append(k)
        if len(groups) != len(lines):
            raise ValueError(f"song {song + 1}: {len(groups)} lines in the table, {len(lines)} in English")
        for parts, text in zip(groups, lines):
            wide = gfx.pixel(text).shape[1]
            left, old = xs[parts[0]], xs[parts[-1]] + widths[parts[-1]] - xs[parts[0]]
            edges = [(256 - wide) // 2 + round((xs[k] - left) * wide / old) for k in parts] + [(256 + wide) // 2 + 1]
            for k, a, b in zip(parts, edges, edges[1:]):
                struct.pack_into("<h", out, at + 2 * k, a)
                struct.pack_into("<h", out, at + 2 * (MOST + k), b - a)
    return bytes(out)


open_pic = None


def draw(open_):
    global open_pic
    open_pic = open_(20, 0)
    menu(open_pic)
    cards(open_(20, 3))
    songs(open_(23, 0))
    for k, lines in enumerate(LYRICS):
        lyrics(open_(25, k), lines)


def patch(program):
    widths, at = plate_cells()
    for table, column in ((PLATES, [widths[n] for n in NAMES]), (PLATES + 12, [at[n][0] for n in NAMES]),
                          (PLATES + 24, [at[n][1] for n in NAMES])):
        gfx.poke(program, table, column)
    widths, at = song_cells()
    for table, column in ((SONG_W, [widths[n] for n in SONGS]), (SONG_U, [at[n][0] for n in SONGS]),
                          (SONG_V, [at[n][1] for n in SONGS]), (SONG_X, [152 - widths[n] // 2 for n in SONGS])):
        gfx.poke(program, table, column)
    for address, old, new in DISC_CODE:
        if struct.unpack_from("<I", program, arc.off(address))[0] != old:
            raise ValueError(f"{address:08X}: not the instruction expected")
        gfx.poke(program, address, struct.pack("<I", new))
