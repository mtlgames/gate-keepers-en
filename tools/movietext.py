"""The text burned into the movies, in English: draws every frame that carries some.

    python -X utf8 tools/movietext.py [MO00 MO19 ...]     -> work/movies/en/MOxx/0001.png (changed frames only)
                                                             work/movies/en/MOxx.png (one frame of every title)
Needs ffmpeg and the unpacked discs in work/disc1|2/tree. Frame numbers count from 1. The original frames are kept in
work/movies/MOxx/; tools/strmovie.py puts the changed ones back into the STR files, build.py asks it for them.

How the Japanese goes away (`under`):
    ("plate", movie)  the same frame of a movie without the text (MO32 is the opening without credits)
    "black"           the caption stands on black
    "heal"            the strokes are white and stand still while the picture moves: what stays bright in all frames of
                      the title is writing, and is filled from its surroundings
    "strokes"         letters with a dark edge over a bright moving picture: what stays lighter or darker than its
                      surroundings through the title is writing, and is filled the same way (the clean copy is half a frame
                      off there and left a box behind the lines)
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import gfx
from skill import SKILL

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "work/movies"
ROWS = {"movie-opening": "MO00", "movie-logo": "MO32", "movie-prologue": "MO01", "movie-shinjuku": "MO05",
        "movie-tama": "MO19"}  # rows of docs/re/graphics-text.tsv

# style: font, size, width of a letter, spacing. A movie pixel is 1.25 times as wide as it is high on the screen.
STYLES = {
    "head": ("SairaExtraCondensed-SemiBold", 14, 0.85, 0.3),
    "name": ("SairaExtraCondensed-SemiBold", 17, 0.8, 0.3),
    "hand": ("PatrickHand-Regular", 17, 0.9, 0.2),
    "serif": ("CrimsonText-SemiBold", 20, 0.85, 0.3),
    "large": ("CrimsonText-SemiBold", 28, 0.85, 0.3),
    "small": ("CrimsonText-SemiBold", 14, 0.8, 0.2),
}

# movie: (first frame, last frame, frames of fading in, out, under, box of the Japanese, lines)
# line: (style, x, y of the line's top, text); x = "c": centred on the screen, ("c", n): centred on column n
CREDITS = ("plate", "MO32")
TITLES = {
    "MO00": [
        (110, 183, 4, 4, CREDITS, (40, 86, 180, 66), [
            ("head", "c", 92, "Executive Producers"),
            ("name", "c", 111, "Yoichi Miyaji (ESP)"),
            ("name", "c", 130, "Shoji Murahama (GONZO)")]),
        (247, 305, 4, 4, CREDITS, (22, 24, 208, 192), [
            ("head", 30, 30, "Planning"),
            ("name", 30, 46, "GONZO Game Production Dept."),
            ("head", 118, 136, "Producers"),
            ("name", 118, 152, "Akinobu Kuroda (ESP)"),
            ("name", 118, 170, "Satoko Takanashi (GONZO)"),
            ("name", 118, 188, "Shinji Nakajima (GONZO)")]),  # a subtitle starts below (subs.covered)
        (517, 545, 7, 0, "strokes", (104, 178, 136, 36), [
            ("small", 116, 183, "©1998  GONZO"),
            ("small", 116, 197, "©1999  KADOKAWA/ESP")]),
        (547, 601, 4, 4, CREDITS, (22, 24, 124, 76), [
            ("head", 30, 30, "Character Design"),
            ("name", 30, 45, "Keiji Goto"),
            ("head", 30, 64, "Superscience Design"),
            ("name", 30, 79, "Mahiro Maeda")]),
        (942, 1000, 4, 4, CREDITS, (24, 24, 208, 192), [
            ("head", 139, 30, "Music Producer"),
            ("name", 139, 46, "Kohei Tanaka"),
            ("head", 32, 180, "Music Production"),
            ("name", 32, 196, "Takashi Watanabe (Pony Canyon)")]),
        (1031, 1089, 4, 4, CREDITS, (72, 94, 160, 124), [
            ("head", 82, 101, "Theme Song"),
            ("name", 82, 117, "\"Gate Keepers 1970\""),
            ("name", 82, 136, "Lyrics: Hiroshi Yamaguchi"),
            ("name", 82, 155, "Music: Kohei Tanaka"),
            ("name", 82, 174, "Arrangement: Yasunori Iwasaki"),
            ("name", 82, 193, "Vocals: Masaaki Endo")]),
        (1156, 1213, 4, 4, CREDITS, (24, 24, 208, 192), [
            ("head", 170, 30, "Sound Director"),
            ("name", 170, 46, "Yota Tsuruoka"),
            ("head", 32, 180, "Chief Programmer"),
            ("name", 32, 196, "Haruyuki Ishizuka")]),
        (1463, 1502, 5, 5, CREDITS, (78, 96, 104, 48), [
            ("head", "c", 101, "Original Story, Script and Director"),
            ("name", "c", 118, "Hiroshi Yamaguchi")]),
        (1548, 1605, 5, 2, CREDITS, (94, 122, 68, 76), [
            ("head", ("c", 127), 129, "Produced by"),
            ("name", ("c", 127), 143, "Kadokawa Shoten"),
            ("name", ("c", 127), 159, "ESP"),
            ("name", ("c", 127), 175, "GONZO")]),
    ],
    "MO01": [
        # the radio talk is in English: these are the words the soldiers say, not the Japanese subtitles
        (426, 443, 0, 0, "heal", (60, 176, 140, 48), [("hand", "c", 197, "Shoot!")]),
        (447, 468, 0, 0, "heal", (40, 176, 170, 48), [("hand", "c", 197, "Yellow Cab 102!")]),
        (469, 487, 0, 0, "heal", (40, 176, 176, 48), [("hand", "c", 197, "Come on, hurry up!")]),
        (503, 532, 0, 0, "heal", (22, 170, 220, 54), [
            ("hand", 30, 178, "This is 102."),
            ("hand", 90, 197, "We're on our way.")]),
        (545, 574, 0, 0, "heal", (26, 176, 206, 48), [("hand", "c", 197, "Report the size of the enemy force.")]),
        (584, 626, 0, 0, "heal", (26, 176, 206, 48), [("hand", "c", 197, "The enemy is just one guy! Just one!")]),
        (637, 672, 0, 0, "heal", (24, 176, 212, 48), [("hand", "c", 197, "What? I can't make that out. Repeat.")]),
        (673, 685, 0, 0, "heal", (24, 176, 212, 48), [("hand", "c", 197, "Listen, man!")]),
        (686, 717, 0, 0, "heal", (22, 170, 220, 54), [
            ("hand", 30, 178, "The enemy is just"),
            ("hand", 60, 197, "one goofy-looking kid!")]),
        (999, 1036, 0, 0, "heal", (24, 176, 212, 48), [("hand", "c", 197, "Oh no! The shadows are attacking us!")]),
        (1037, 1073, 0, 0, "heal", (24, 170, 212, 54), [
            ("hand", 30, 178, "What's going on?"),
            ("hand", 80, 197, "What the heck's going on?")]),
        (1982, 2022, 0, 0, "heal", (22, 170, 220, 54), [
            ("hand", 30, 178, "We're going down for a closer look."),
            ("hand", 150, 197, "What the...?")]),
        (2166, 2197, 4, 4, "black", (60, 90, 136, 60), [("serif", "c", 104, "Around that same time...")]),
        (2207, 2238, 4, 4, "black", (60, 90, 136, 60), [("large", "c", 104, "in Japan...")]),
        (2793, 2882, 14, 14, "heal", (90, 40, 60, 126), [("serif", "c", 92, "March 12, 1969")]),
    ],
    "MO05": [
        (40, 76, 3, 3, "black", (60, 90, 136, 64), [("serif", "c", 112, "June 28, 1969")]),
        (83, 119, 3, 3, "black", (60, 90, 136, 64), [("serif", "c", 104, "Shinjuku Station, West Exit")]),
        (126, 162, 3, 3, "black", (60, 90, 136, 64), [("serif", "c", 104, "Underground Plaza")]),
    ],
    "MO19": [
        (99, 166, 4, 4, "heal", (46, 172, 170, 34), [("serif", "c", 179, "Hold the Tama River Line")]),
    ],
}
LOGO = {"MO00": (462, 545), "MO32": (462, 545)}  # frames with ゲートキーパーズ; the letters come one by one until 477
BLOCK = {"MO00": 478, "MO32": 479}               # the red block behind them fades in
FIRE = {"MO00": 482, "MO32": 483}                # the road gives way to the fire
ROAD = 460                                       # the road without the logo: nothing moves in it from here on


def source(movie):
    return next(p for d in (1, 2) if (p := ROOT / f"work/disc{d}/tree/{movie}.STR").exists())


def frames(movie):
    """The original frames of a movie as PNG files; made once."""
    folder = OUT / movie
    if not (folder / "0001.png").exists():
        folder.mkdir(parents=True, exist_ok=True)
        raw = folder / "a.2352"
        subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/str2352.py", str(source(movie)), str(raw)],
                       check=True, capture_output=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "psxstr", "-i", str(raw), "-an", "-fps_mode", "passthrough",
                        str(folder / "%04d.png")], check=True)
        raw.unlink()
    return folder


def load(movie, n):
    return np.asarray(Image.open(frames(movie) / f"{n:04d}.png").convert("RGB"), float)


def grow(mask, by=1):
    for _ in range(by):
        m = mask.copy()
        m[1:] |= mask[:-1]
        m[:-1] |= mask[1:]
        m[:, 1:] |= mask[:, :-1]
        m[:, :-1] |= mask[:, 1:]
        mask = m
    return mask


def fill(pic, mask):
    """Fill the mask from its surroundings, ring by ring, then even it out."""
    rows, columns = np.flatnonzero(mask.any(1)), np.flatnonzero(mask.any(0))
    if not len(rows):
        return pic
    cut = (slice(max(0, rows[0] - 2), rows[-1] + 3), slice(max(0, columns[0] - 2), columns[-1] + 3))
    whole, pic, mask = pic.copy(), pic[cut].copy(), mask[cut]
    todo = mask.copy()
    pad = lambda a: np.pad(a, [(1, 1), (1, 1)] + [(0, 0)] * (a.ndim - 2), mode="edge")
    around = [(0, 1), (2, 1), (1, 0), (1, 2), (0, 0), (0, 2), (2, 0), (2, 2)]
    h, w = mask.shape

    def mean(a, known):
        a, known = pad(a), pad(known.astype(float))
        total = sum(a[y:y + h, x:x + w] * known[y:y + h, x:x + w, None] for y, x in around)
        count = sum(known[y:y + h, x:x + w] for y, x in around)
        return total / np.maximum(count, 1)[..., None], count > 0

    while todo.any():
        new, ok = mean(pic, ~todo)
        ring = todo & ok
        if not ring.any():
            break
        pic[ring] = new[ring]
        todo &= ~ring
    for _ in range(12):
        new, _ = mean(pic, np.ones_like(mask))
        pic[mask] = new[mask]
    whole[cut] = pic
    return whole


def lettering(lines):
    """The lines of a title as two pictures of the screen's size, 0..1: letters, and the dark edge round them."""
    face = np.zeros((240, 256))
    for style, x, y, text in lines:
        name, size, xscale, spacing = STYLES[style]
        m = gfx.letters(text, name, size, xscale=xscale, smooth=True, spacing=spacing) / 255
        h, w = m.shape
        if x == "c" or isinstance(x, tuple):
            x = (128 if x == "c" else x[1]) - w // 2
        if x < 16 or x + w > 240 or y + h > 224:
            raise SystemExit(f"outside the safe part of the screen: {text!r} {x}..{x + w}, {y}..{y + h}")
        face[y:y + h, x:x + w] = np.maximum(face[y:y + h, x:x + w], m)
    edge = np.zeros_like(face)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            edge = np.maximum(edge, np.roll(face, (dy, dx), (0, 1)) * (1 if not (dx and dy) else 0.7))
    return face, edge


def level(n, first, last, fade_in, fade_out):
    """How far a title has come up in frame n, 0..1."""
    up = (n - first + 1) / (fade_in + 1) if fade_in else 1
    down = (last - n + 1) / (fade_out + 1) if fade_out else 1
    return min(1.0, up, down)


def lay(pic, face, edge, strength, colour=(236, 236, 236), dark=(24, 24, 28)):
    pic += (np.array(dark, float) - pic) * (edge * 0.8 * strength)[..., None]
    pic += (np.array(colour, float) - pic) * (face * strength)[..., None]


def credits(movie, entry):
    """For each frame of a credit: the picture with the letters' own pixels taken from the movie without credits, its
    colours shifted to this movie's (MO32 is a little brighter in places)."""
    first, last, fade_in, fade_out, (_, clean), (x, y, w, h), _ = entry
    cut = slice(y, y + h), slice(x, x + w)
    span = range(first, last + 1)
    ours, theirs = [load(movie, n)[cut] for n in span], [load(clean, n)[cut] for n in span]
    shift = [np.median(a - b, (0, 1)) for a, b in zip(ours, theirs)]
    apart = np.mean([np.abs(a - b - s).max(2) > 24 for a, b, s in zip(ours, theirs, shift)], 0)
    mask = grow(apart > 0.4, 2)
    for a, b, s in zip(ours, theirs, shift):
        a = a.copy()
        a[mask] = (b + s)[mask]
        yield a


def title(movie, entry, done):
    first, last, fade_in, fade_out, under, (x, y, w, h), lines = entry
    cut = slice(y, y + h), slice(x, x + w)
    face, edge = lettering(lines)
    if under == "heal":
        steady = np.min([load(movie, n)[cut].min(2) for n in range(first + fade_in, last - fade_out + 1)], 0)
        mask = np.zeros((240, 256), bool)
        if lines[0][0] == "hand":                      # thin strokes: brighter than what is round them
            wide = np.pad(steady, 6, mode="edge")
            near = np.mean([wide[r:r + h, c:c + w] for r in range(0, 13, 2) for c in range(0, 13, 2)], 0)
            low = np.arange(y, y + h)[:, None] >= 196  # below the bright windows, dense characters go by brightness
            mask[cut] = grow((steady - near > 9) | (low & (steady > 90)))
        else:
            mask[cut] = steady > 105
        mask = grow(mask, 2)
    clean = credits(movie, entry) if under == CREDITS else None
    for n in range(first, last + 1):
        pic = done.get(n)
        pic = load(movie, n) if pic is None else pic
        if under == "heal":
            pic = fill(pic, mask)
        elif under == "black":
            pic[cut] = 0
        else:
            pic[cut] = next(clean)
        lay(pic, face, edge, level(n, first, last, fade_in, fade_out))
        done[n] = pic


def logo(movie, done):
    """GATE KEEPERS in the title screen's letters (gfx/ui.py), yellow on a red block, one letter after the other."""
    first, last = LOGO[movie]
    how = {"name": "RacingSansOne-Regular", "size": 46, "slant": 0.35, "smooth": True}
    xscale = 204 / gfx.letters("GATE KEEPERS", **how).shape[1]
    big = [gfx.letters("GATE KEEPERS"[:k], xscale=xscale, **how) / 255 for k in range(1, 13)]
    whole = big[-1]
    h, w = whole.shape
    x, y = 129 - w // 2, 121 - h // 2
    place = lambda m, dx=0, dy=0: np.pad(m, ((y + dy, 240 - y - dy - m.shape[0]), (x + dx, 256 - x - dx - m.shape[1])))
    area = np.zeros((240, 256), bool)
    area[92:150, 12:] = True                 # the Japanese letters fly in from the right edge
    old = grow((load(movie, FIRE[movie] + 1).max(2) > 45) & area, 2)   # the fire is still low: only the logo is bright
    for n in range(first, last + 1):
        pic = load(movie, n)
        if n < FIRE[movie]:
            pic[area] = load(movie, ROAD)[area]
        else:
            pic = fill(pic, old)
        shown = min(12, 1 + (n - first) * 12 // 15)
        face = place(big[shown - 1])
        block = min(1.0, max(0, n - BLOCK[movie] + 1) / 3)
        if block:
            back = np.zeros_like(face)
            for k in range(1, 8):
                back = np.maximum(back, place(big[shown - 1], -k, k // 3))
            for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                back = np.maximum(back, np.roll(face, (dy, dx), (0, 1)))
            pic += (np.array([222.0, 8, 44]) - pic) * (back * block)[..., None]
        pic += (np.array([248.0, 214, 0]) - pic) * face[..., None]
        done[n] = pic


def strokes(movie, entry):
    """The letters of a title, edges and all: the middle value over its frames of what stands out from the 9x9 pixels
    round it. The picture behind moves, so it evens out."""
    first, last, fade_in, _, _, (x, y, w, h), _ = entry

    def apart(n):
        grey = load(movie, n)[y:y + h, x:x + w].mean(2)
        wide = np.pad(grey, 4, mode="edge")
        return grey - np.mean([wide[r:r + h, c:c + w] for r in range(9) for c in range(9)], 0)
    mask = np.zeros((240, 256), bool)
    mask[y:y + h, x:x + w] = np.abs(np.median([apart(n) for n in range(first + fade_in, last + 1)], 0)) > 8
    return grow(mask)


def draw(movie):
    done = {}
    if movie in LOGO:
        logo(movie, done)
    for entry in TITLES.get(movie, []):
        if entry[4] == "strokes":   # the copyright lines stand under the logo, in frames that are drawn already
            face, edge = lettering(entry[6])
            mask = strokes(movie, entry)
            for n in range(entry[0], entry[1] + 1):
                done[n] = fill(done[n], mask)
                lay(done[n], face, edge, level(n, *entry[:4]))
        else:
            title(movie, entry, done)
    folder = OUT / "en" / movie
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.png"):
        old.unlink()
    for n, pic in done.items():
        Image.fromarray(pic.clip(0, 255).round().astype(np.uint8)).save(folder / f"{n:04d}.png")
    shots = [(e[0] + e[1]) // 2 for e in TITLES.get(movie, [])]
    if movie in LOGO:
        a, b = LOGO[movie]
        shots += [a + 4, a + 10, a + 16, FIRE[movie] + 2, FIRE[movie] + 30, b]
    sheet = Image.new("RGB", (4 * 324, -(-len(shots) // 4) * 256))
    pen = ImageDraw.Draw(sheet)
    for k, n in enumerate(shots):
        sheet.paste(Image.open(folder / f"{n:04d}.png").resize((320, 240), Image.LANCZOS), (k % 4 * 324, k // 4 * 256 + 12))
        pen.text((k % 4 * 324, k // 4 * 256), str(n), fill=(255, 255, 0))
    sheet.save(OUT / "en" / f"{movie}.png")
    return f"{movie}: {len(done)} frames in English"


def main():
    names = sys.argv[1:] or sorted(ROWS.values())
    for name in names:
        for entry in TITLES.get(name, []):
            lettering(entry[6])                       # stops here when a line does not fit
    for name in {"MO32", *names}:
        frames(name)
    with ThreadPoolExecutor(5) as pool:
        for text in pool.map(draw, names):
            print(text)


if __name__ == "__main__":
    main()
