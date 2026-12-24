"""Staff roll in English (34/0-3). How the program reads it: tools/staff.py.

A page has 143 sprites and places in video memory, English names need more letters than that. So a glyph here holds one to
four letters, up to 20 pixels wide (small ones 16), and has its own width: a table of bytes at the end of the layout file,
read by a few instructions in the reader of the narrow glyphs, which nothing uses any more (80069C4C).
Each page keeps the time of the original.

A line: "text" big, "-text" small, "" empty; "^" before it = in the middle of the screen, ">" n times = n * 10 pixels in.
"""
import collections
import functools
import struct

import numpy as np

import arc
import gfx
import staff as roll

ROWS = ["staff-roll"]
FONT = "CrimsonText-SemiBold"
KINDS = {"big": (1, 20, 40, 528, 31, 7), "small": (3, 16, 32, 272, 27, 2)}  # sheet, width, rows, glyphs, letter size, top
LEFT, RIGHT, SCREEN, SPRITES = 12, 152, 304, 143
TOP = 56  # y of a page's first line. It was 16, with an empty line at the head of every page; the file has no room for those
HOOK = 0x80069C4C
BLANKS = {"\1": 40, "\2": 80}                        # empty glyphs that move the pen far, to centre lines


def names(text):
    return [line.strip() for line in text.strip().split("\n")]


SONG = ["-Lyrics", "-Music", "-Arrangement", "", "-Vocals"]


def song(title, lyrics, music, arrangement, singer, role, second=None):
    head = [title, *([second] if second else [])]
    gap = [""] if not second else []
    return [*head, *gap, *SONG], [*[""] * (len(head) + len(gap)), lyrics, music, arrangement, "", singer, f"-({role})"]


# One entry for each page of the original: (left column, right column); a string of its own = a title in the middle.
PAGES = [
    ([], []),
    "Voice Cast",
    (["", "", "-Shun Ukiya", "", "", "-Ruriko Ikusawa"], ["", "", "Takahiro Sakurai", "", "", "Ayako Kawasumi"]),
    (["", "-Kaoru Konoe", "", "-Misao Sakimori", "", "-Reiko Asagiri"],
     ["", "Naoko Takano", "", "Hiroko Konishi", "", "Mayumi Iizuka"]),
    (["-June", "", "-Francine", "", "-Fei", "", "-Yukino Hojo"],
     ["Kikuko Inoue", "", "Junko Iwao", "", "Chinami Nishimura", "", "Masami Suzuki"]),
    (["-Commander", "", "", "", "-Secretary-san", "", "-Specs"],
     ["Kinryu Arimoto", "", "", "", "Miki Nagasawa", "", "Etsuko Kozakura"]),
    (["-Reiji Kageyama", "", "-Count Akuma", "", "-Kaiser Kikai", "", "-Ghost Girl"],
     ["Tomokazu Seki", "", "Hidekatsu Shibata", "", "Shozo Iizuka", "", "Fumi Morisawa"]),
    (["-Schoolgirl A", "-Schoolgirl B", "", "-Division Commander", "-SDF Soldier A", "-SDF Soldier B", "", "-Janitor"],
     ["Ryoka Shima", "Yui Horie", "", "Shunsuke Takamiya", "Takehiro Murozono", "Fumihiko Goto", "", "Hiroshi Yamaguchi"]),
    (["-Foreign Soldier A", ">>Thomas Clork", "", "-Foreign Soldier B", ">>Jeff Manning", "", "-Foreign Soldier C",
      ">>Dennis Flat"], []),
    (["", "", "", "-Narration"], ["", "", "", "Masaaki Yajima"]),
    ([], []),
    "Sound Staff",
    (["", "", "^-Sound Director", "", "^Yota Tsuruoka"], []),
    (["-Sound Effects", "", "-Recording", "", "", "", "-Sound Production", "-Manager"],
     ["Daisuke Jinbo", "", "Toru Kadokura", "Eiji Hotta", "", "", "Yoshimi Sugiyama"]),
    (["-Recording Studios", ">>Tokyo TV Center", ">>Studio Echo", "", "", "", "-Sound Production"],
     ["", "", "", "", "", "", "Rakuonsha"]),
    (["", "", "^Animation", "", "^Staff"], []),
    (["-Script", "", "-Storyboards", "-Direction", "", "-Opening Storyboard", "", "-Assistant Director"],
     ["Hiroshi Yamaguchi", "", "Mahiro Maeda", "Kazuo Nogami", "", "Toshiaki Hontani", "", "Kazuki Tsunoda"]),
    (["", "", "-Animation Director", "", "", "-Supervisor"], ["", "", "Kazuya Kuroda", "", "", "Takeshi Mori"]),
    (["^-Key Animation", "", "Yasutoshi Niwa", "Hideki Fukushima", "Yuko Watabe", "Yasushi Muraki", "Masami Goto"],
     ["", "", "Akihiro Taniguchi", "Minoru Ueda", "Takao Sano", "Kazuhiko Shibuya", "Minoru Yamada"]),
    (["Joji Oshima", "Masaru Hyodo", "Masaru Yoshioka", "Tomoaki Kado", "Koji Sugiura", "", "", "Shoichi Masuo"],
     ["Hitoshi Kamata", "Misao Abe", "Masayuki Mizumura", "Masafumi Yamamoto", "Soichiro Murata", "", "", "Toshiaki Hontani"]),
    (["^-In-Between Animation", "", "^-Nakamura Production", "Tatsuya Uetsu", "Yoshitake Iwakami", "Kazuhiro Takamura",
      "Hidenori Miyahara"], ["", "", "", "Tomoyuki Tajima", "Tsugu Fukuda", "Mitsuru Nakada", "Yukie Mikami"]),
    (names("""Nobumitsu Kunioka
              Masaaki Kitahara
              Yukiya Dobashi
              T. Shimohitojiri
              Yuya Yoshida
              Takaaki Yamaguchi
              Maki Saito
              Takeo Suzuki"""),
     names("""Daisuke Miyazaki
              Hideaki Fujita
              Ryugo Nihonyanagi
              Yuji Amano
              Kuga Nate
              Toshimi Tanaka
              Mitaka Nakazawa
              Kenji Imanishi""")),
    (["", "Seiichi Watanabe", "Kenichi Takase", "Takashi Konno", "Kana Ishida", "Tsuyoshi Miyashita", "Yukihiro Miyaji"],
     ["", "Kenichi Okabe", "Yoshitaka Saito", "Ryuji Iwabuchi", "Kenichiro Kasuya", "Hiroyuki Kawazu", "Eijiro Tsunoda"]),
    (["^-Hibari", "Toshiomi Iizumi", "^-GONZO", "Takao Annen", "Toshiomi Motomura", "", "Sachiyo Takada", "Chiori Matsuda"],
     ["", "Tomoko Iwasa", "", "Manabu Katabami", "", "", "Chizuko Kusunoki", "Masato Ujibe"]),
    (["^-D.R MOVIE", "", "Byun Hye-Soon", "Kim Kum-Ja", "Kim Young-Ran", "Choi Seung-Ok", "Kim Ji-Eun"], []),
    (["Jeong Yu-Kyoung", "Kwon Pok-Kyoung", "Choi Hae-Young", "Ahn Myung-Hwa", "Jeong Eun-Hee", "Jang Choi-Ho", "Byun Eun-Soon",
      "Huh Young-Jin"], []),
    (["^-Ink and Paint", "", "^-Buyu", "Kenichi Nagao", "Toru Maeda", "Hiroki Hara", "Kenji Yamada"],
     ["", "", "", "Natsue Sasaki", "Yusuke Sasano", "Katsumi Masaki"]),
    (["", "^-VISUAL WORKSHOP", "", "Hiroaki Yanagisawa", "Yo Ito", "Koji Goto", "Yoko Maemura"],
     ["", "", "", "Masashi Kamiki", "Kentaro Takahashi", "Yoshiyuki Suzuki", "Mineko Nakamura"]),
    (["^-VISUAL WORKSHOP Furano", "", "Hiroyuki Inoue", "Kiyoe Sawame", "Kuniyuki Suzuki", "", "^-Studio Taj", "Koji Fuefuki"],
     ["", "", "Yumiko Ezaki", "Atsuko Yamane", "", "", "", "Naoko Miyahara"]),
    (["", "^-Light Foot", "", "Noriko Oikawa", "Yukie Shimada", "Koichi Yanai", "Yukiko Kawai"],
     ["", "", "", "Kiyomi Inoue", "Yuki Matsuura", "Kaori Sakairi"]),
    (["^-D.R MOVIE", ">>Yang Sun-Wha", ">>Kim Moon-Ki", ">>Ko Sung-Jik", "", "", "-Color Design", "-Color Check"],
     ["", "", "", "", "", "", "Eriko Murata", "Yukari Maruoka"]),
    (["-In-Between Check", "", "-Digital Effects", "", "", "-Design Manager", "", "-Monitor Design"],
     ["Tomoyuki Ho", "", "Kanetake Ebikawa", "Makoto Inoie", "", "Takashi Sai", "", "Kanetake Ebikawa"]),
    (["^-2DCG Director", "^Toru Fukushi", "", "^-VFX", "Chiori Kitanosono", "Okinori Daino", "Ryoki Kamitsubo"],
     ["", "", "", "", "Harutsugu Ishiguro", "Kanako Sakata", "Yosuke Nanjo"]),
    (["", "-3DCGI Director", "", "", "-3DCGI"], ["", "Akira Suzuki", "", "", "Kenichi Higaki", "Tomohisa Shitara", "Hiroshi Shirai"]),
    (["", "-Digital Editing", "", "", "", "-Video Program"], ["", "Kengo Shigemura", "Taishi Keida", "", "", "Kazuyuki Yoneda", "-(MiL)"]),
    (["^-Art", "", "-Art Design", "", "", "", "-Art Director"],
     ["", "", "Mahiro Maeda", "Hiroshi Yamaguchi", "Studio Uni", "", "Akira Furuya", "-(Studio Uni)"]),
    (["^-Studio Uni", "Naoto Kise", "Ayumu Takasaki", "", "^-GONZO", "Masanori Kikuchi", "Koji Eto", "Kaoru Abe"],
     ["", "Takashi Nakamura", "Masaru Amamizu", "", "", "", "Yusuke Fuchi", "Yumiko Okubo"]),
    (["-Animation Support", "", "", "", "-Harmony Art", "", "-Line Test"],
     ["Yoshiaki Tsubata", "Yasuhiro Saiki", "Yoshiharu Sugai", "", "Tomomichi Shimonobo", "", "T. Nishimura"]),
    (["^-Production Assistants", "", "Takayuki Sakai", "Yuji Hori", "Tomoyuki Ogata", "Tetsuo Fujisawa", "Tsuyoshi Kanbayashi",
      "Takashi Sadayama"],
     ["", "", ">Kenshiro Fukuju", ">Yukio Takahashi", ">Masato Hasegawa", ">Keiju Gondo", ">Kohei Shimizu", ">Kenichiro Suzuki"]),
    "Music Staff",
    (["", "", "", "-Composer", "-Music Producer"], ["", "", "", "", "Kohei Tanaka"]),
    (["-Music Production", "", "", "-Production Support"],
     ["Takashi Watanabe", "-(Pony Canyon)", "", "Yuji Saito", "Masashi Mori", "Hajime Toma", "-(Imagine)"]),
    (["-Synthesizer Operation", ">>Minoru Maruo", ">>Shiro Hamaguchi", ">>Hiroyuki Suzuki", "", "-Mixing Engineers",
      ">>Mitsutoki Nakamura", ">>Masaya Shimizuno"], []),
    "Vocal Songs",
    (["^-Theme Song", '^"Gate Keepers 1970"', "", "-Lyrics", "-Music", "-Arrangement", "", "-Vocals"],
     ["", "", "", "Hiroshi Yamaguchi", "Kohei Tanaka", "Yasunori Iwasaki", "", "Masaaki Endo"]),
    song('^"Eternal Boy"', "Kyoko Matsumiya", "Kohei Tanaka", "Takayuki Negishi", "Ayako Kawasumi", "Ruriko Ikusawa"),
    song('^"Love Voltage - Infinity"', "Kyoko Matsumiya", "Kohei Tanaka", "Yasunori Iwasaki", "Naoko Takano", "Kaoru Konoe"),
    song('^"Tolstoy in Late Autumn"', "Yudai Kisan", "Kohei Tanaka", "Yasunori Iwasaki", "Hiroko Konishi", "Misao Sakimori"),
    song('^"Love Like a Balloon"', "Yudai Kisan", "Kohei Tanaka", "Takayuki Negishi", "Mayumi Iizuka", "Reiko Asagiri"),
    song('^"Long-Haired Commando"', "Koichiro Maeda", "Kohei Tanaka", "Akifumi Tada", "Kikuko Inoue", "June"),
    song('^"Land Where Dreams Dance', "Koichiro Maeda", "Kohei Tanaka", "Akifumi Tada", "Junko Iwao", "Francine",
         second='^OH! America"'),
    song('^"Annin Tofu Love"', "Kyoko Matsumiya", "Kohei Tanaka", "Takayuki Negishi", "Chinami Nishimura", "Fei"),
    song('^"Dreaming of Our Tryst"', "Hiroshi Yamaguchi", "Kohei Tanaka", "Yasunori Iwasaki", "Masami Suzuki", "Yukino Hojo"),
    song('^"The Beach of Memories"', "Shigeki Toritsuka", "Kunihiko Kase", "Kohei Tanaka", "Takahiro Sakurai", "Shun Ukiya"),
    "Main Staff",
    (["", "", "", "-Executive Producers"], ["", "Yoichi Miyaji", "-(ESP)", "", "", "Shoji Murahama", "-(GONZO)"]),
    (["", "", "", "-Producers"], ["", "Akinobu Kuroda", "-(ESP)", "", "Satoko Takanashi", "Shinji Nakajima", "-(GONZO)"]),
    (["", "", "^-Character Design", "", "^Keiji Goto"], []),
    (["", "", "-Superscience Design", "", "", "-Battle System"],
     ["", "", "Mahiro Maeda", "", "", "Hideaki Nishitani", "-(Choonsoku)"]),
    (["", "", "^-Chief Programmer", "", "^Haruyuki Ishizuka"], []),
    (["", "^-Adventure Programmer", "^Hideaki Kawahara", "", "^-Assistant Programmer", "^Masatoshi Sumi"], []),
    (["", "-Map Director", "", "", "-3D Maps"], ["", "Toshiaki Ihara", "", "", "Yoichi Seki", "Kanako Machida", "Yu Kaneda"]),
    (["", "", "", "-2D Objects"], ["", "Takahisa Makino", "", "Katsuhiro Nakayama", "", "Tomomichi Shimonobo"]),
    (["-Adventure Part", "-Animation Director", "^-Character Key Art", "", "Shinichi Yamaoka", "Hideki Tachibana",
      "Mitsuru Obunai"],
     ["", "Keiji Goto", "", "", "Hiroyuki Okuno", "Masafumi Yamamoto", "Tomokazu Tokoro", "-(Digimation)"]),
    (["", "-Mechanical Key Art", "", "", "", "", "-Face Design"],
     ["", "Toshiaki Ihara", "Takahisa Makino", "Katsuhiro Nakayama", "Yu Komiya", "", "Takahisa Makino"]),
    (["", "-Character Coloring"], ["", "Tomomichi Shimonobo", "Takahisa Makino", "Katsuhiro Nakayama", "Yu Komiya", "Ken Imai",
                                   "Kazuko Ina"]),
    (["-Adventure Art", "", "", "-Font", "", "-Screen Design"],
     ["Ken Imai", "Kazuko Ina", "", "Yu Komiya", "", "Katsuhiro Nakayama", "Yu Komiya", "Toshiaki Ihara"]),
    (["", "-Production Manager", "", "-Production Assistants"],
     ["", "Yasue Okamori", "", "Yasutaka Fukuoka", "Kazushi Kojima", "Akihisa Nishida", "Ayako Isogai"]),
    (["", "-Story Editor", "", "-Scenario Support"],
     ["", "Yasutaka Fukuoka", "", "Rokuro Kiyose", "Takashi Sai", "Yasutaka Fukuoka", "Kazuki Tsunoda", "Yuji Hosono"]),
    (["-Sound Programmer", "-SPU Engineer", "-Battle Effects", "", "-Publicity"],
     ["Hideaki Kawahara", "Kazuo Kuwahara", "Shade Inc.", "", "Ayako Isogai", "Keiko Tabata", "Yosuke Nishiyama",
      "-(Kadokawa Shoten)"]),
    (["^-Photographs", "Jiji Press", "", "^-With the Help of", "^Toyota Motor Corporation", "^NASA", "^Noda Films. Inc.",
      "^Racing Palace"], ["", "Mainichi Newspapers"]),
    (["", "", "^-Original Story, Script and Director", "", "^Hiroshi Yamaguchi"], []),
    (["", "^-Produced by", "", "^Kadokawa Shoten", "^ESP", "^GONZO"], []),
    (["", "^-Distributed by", "^Kadokawa Shoten", "", "^-Published by", "^Kadokawa Shoten", "^ESP"], []),
    ([], []),
    None,                                            # the end card: as in the original
]


def parts(line):
    """(kind, middle, indent, text) of a line."""
    middle = line.startswith("^")
    line = line.lstrip("^")
    inside = len(line) - len(line.lstrip(">"))
    line = line.lstrip(">")
    return ("small", middle, inside, line[1:]) if line.startswith("-") else ("big", middle, inside, line)


def columns(page):
    if isinstance(page, str):
        return ["", "", "", "^" + page], []
    return page


@functools.cache
def reach(kind, text):
    """Pen position after a text, in pixels of the 320 pixel screen."""
    size = KINDS[kind][4]
    return gfx.font(FONT, size * 4).getlength(text) / 8


@functools.cache
def width(kind, piece):
    """The pixels a piece moves the pen."""
    return BLANKS.get(piece) or max(1, round(reach(kind, piece)))


@functools.cache
def glyph(kind, piece):
    _, w, h, _, size, top = KINDS[kind]
    if piece in BLANKS:
        return np.zeros((h, w), int)
    f =gfx.font(FONT, size * 4)
    im = gfx.Image.new("L", ((w + 8) * 8, h * 4), 0)
    gfx.ImageDraw.Draw(im).text((32, (top - 6) * 4), piece, font=f, fill=255)
    a = np.asarray(im.resize((w + 8, h), gfx.Image.BOX)).astype(int)
    if a[:, 4 + w:].max(initial=0) > 96:
        return None                                  # the last letter hangs out of the cell
    ink = (a[:, 4:4 + w] * 14 + 127) // 255
    return np.where(ink, 15 - ink, 0)                # 1 = ink, 15 = paper, 0 = transparent


@functools.cache
def fits(kind, piece):
    return width(kind, piece) <= KINDS[kind][1] and glyph(kind, piece) is not None


def split(kind, text, pieces):
    """The fewest pieces that make up a text."""
    best = [(0, None)] + [(10 ** 6, None)] * len(text)
    for end in range(1, len(text) + 1):
        for start in range(max(0, end - 5), end):
            piece = text[start:end]
            if piece in pieces and best[start][0] + 1 < best[end][0]:
                best[end] = best[start][0] + 1, start
    out, end = [], len(text)
    while end:
        start = best[end][1]
        out.append(text[start:end])
        end = start
    return out[::-1]


@functools.cache
def dictionary():
    """{kind: the pieces of each sheet}: all single letters, then the pieces that save most sprites."""
    out = {}
    for kind, (_, _, _, room, _, _) in KINDS.items():
        lines = [t for page in PAGES if page is not None for side in columns(page) for k, _, _, t in map(parts, side) if k == kind and t]
        single = sorted(set("".join(lines)) - {" "})
        bad = [c for c in single if not fits(kind, c)]
        if bad:
            raise ValueError(f"staff roll: {bad} are wider than a glyph")
        count = collections.Counter(t[a:b] for t in lines for a in range(len(t)) for b in range(a + 2, min(len(t), a + 5) + 1))
        many = [p for p in count if fits(kind, p)]
        chosen = {*single, " ", *many}
        room -= len(BLANKS)
        while len(chosen) > room:                    # drop what the texts use least
            used = collections.Counter(p for t in lines for p in split(kind, t, chosen))
            spare = sorted((p for p in chosen if len(p) > 1), key=lambda p: (used[p] * (len(p) - 1), len(p), p))
            chosen -= set(spare[:max(1, (len(chosen) - room) // 3)])
        out[kind] = sorted({*chosen, *BLANKS})
    return out


def tables(length):
    """Where the widths begin in a layout file of this length."""
    return length - sum(k[3] for k in KINDS.values()) & ~1


def layout():
    """The whole file 34/0: the stream, then the widths of the big and of the small glyphs."""
    book = dictionary()
    number = {kind: {p: k + 1 for k, p in enumerate(book[kind])} for kind in KINDS}
    _, main, where = gfx.loaded()
    old_file = arc.payload(main, *where[34, 0])
    old, end = roll.pages(old_file)
    if len(old) != len(PAGES):
        raise ValueError(f"staff roll: {len(PAGES)} pages, the original has {len(old)}")
    stream = []
    for n, (page, before) in enumerate(zip(PAGES, old)):
        if page is None:
            stream += ending(old_file)
            continue
        sprites = 0
        for right, lines in enumerate(columns(page)):
            if right and not lines:
                continue
            stream += [0xFFFA if right else 0xFFF9, before[0][1]]
            for line in lines:
                kind, middle, inside, text = parts(line)
                pieces = split(kind, text, book[kind]) if text else []
                wide = sum(width(kind, p) for p in pieces)
                start = RIGHT if right else LEFT
                if middle:
                    inside = max(0, round(((320 - wide) / 2 - 8 - start) / 10))
                if start + 10 * inside + wide > SCREEN:
                    raise ValueError(f"staff roll, page {n}: {text!r} ends at {start + 10 * inside + wide}, limit {SCREEN}")
                for blank, tens in ("\2", 8), ("\1", 4):
                    stream += [number["big"][blank]] * (inside // tens)
                    sprites += inside // tens
                    inside %= tens
                stream += [0xFFFF] * (inside // 2) + [0xFFF8] * (inside % 2)
                stream += [0xFFFC] * (kind == "small") + [number[kind][p] for p in pieces] + [0xFFFE]
                sprites += len(pieces)
            while stream[-1] == 0xFFFE:
                stream.pop()
            if lines and parts([x for x in lines if x][-1])[0] == "small":
                stream.append(0xFFFE)                    # only this ends small letters: a new column or page doesn't
        if sprites > SPRITES:
            raise ValueError(f"staff roll, page {n}: {sprites} sprites, limit {SPRITES}")
        stream.append(0xFFFB)
    data = struct.pack(f"<{len(stream) + 1}H", *stream, 0)
    table = b"".join(bytes(width(kind, p) for p in book[kind]).ljust(KINDS[kind][3], b"\0") for kind in KINDS)
    at = tables(len(old_file))
    if len(data) > at:
        raise ValueError(f"staff roll: {len(data)} bytes of layout, room for {at}")
    return data.ljust(at, b"\0") + table.ljust(len(old_file) - at, b"\0")


def ending(old_file):
    """The codes of the last page of the original, without its first empty line (TOP)."""
    codes = [v for v, in struct.iter_unpack("<H", old_file)]
    codes = codes[:codes.index(0)]
    last = [k for k, c in enumerate(codes) if c == 0xFFFB][-1 if codes[-1] != 0xFFFB else -2]
    page = codes[last + 1:]
    page.remove(0xFFFE)
    return page


def sheets():
    """What tools/staff.py --build draws with: {group 34 file: pixels}, {kind: widths}."""
    out = {4: gfx.Pic(34, 4).px}
    for kind, (g, w, h, room, _, _) in KINDS.items():
        px = np.zeros((room * h, w), np.uint8)
        for k, piece in enumerate(dictionary()[kind]):
            px[k * h:k * h + h] = glyph(kind, piece)
        out[g] = px
    return out, {**{k: [width(k, p) for p in v] for k, v in dictionary().items()}, "sheet": [60, 60]}


def draw(open_):
    new, _ = sheets()
    for g, *_ in KINDS.values():
        open_(34, g).px[:] = new[g]
    open_(34, 2).px[:] = 0


def files():
    return {(34, 0): layout()}


def patch(program):
    """80068DB0 moves the pen by the width in words of the last glyph. Now: by its byte in the table."""
    big = tables(len(arc.payload(gfx.loaded()[1], *gfx.loaded()[2][34, 0])))
    gfx.poke(program, HOOK, gfx.assemble("staff.asm", {"BIG": big, "SMALL": big + KINDS["big"][3]}))
    gfx.replace(program, 0x80068DB0, (0x8E820064, 0x8E83005C), (gfx.jump(HOOK), 0))
    for column in 0x80068A58, 0x80068AA0:                # li v0, y of the first line
        gfx.replace(program, column, (0x24020010,), (0x24020000 + TOP,))
