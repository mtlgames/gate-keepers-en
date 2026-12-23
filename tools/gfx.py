"""Text drawn as graphics, in English. The groups are gfx/*.py; each draws on the images of the dump when the disc is built.

    python -X utf8 tools/gfx.py                      # every group: draw, compare with docs/re/graphics-text.tsv, exit 1 on a miss
    python -X utf8 tools/gfx.py show 0/8 [CLUT] [--zoom 3] [--crop x,y,w,h] [--out FILE]   original | English
    python -X utf8 tools/gfx.py where 0/8 x,y,w,h    # how often each palette index stands in a rectangle
build.py calls edits() -> {(group, index): file}.

A group module has ROWS = the ids of graphics-text.tsv it covers and draw(open) -> None; open(group, index) gives a Pic. Every
call with the same numbers gives the same Pic, so two groups can draw on one image. Colours are palette indices: look
them up with `where`. No original art is stored in the repo.
"""
import argparse
import csv
import functools
import hashlib
import importlib.util
import os
import random
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import arc
import entext
import lzss
import tim

ROOT = Path(__file__).resolve().parent.parent
GFX, FONTS, SURVEY = ROOT / "gfx", ROOT / "fonts", ROOT / "docs/re/graphics-text.tsv"
KEPT = {"none", "company-logo", "copy"}  # kinds of the survey without a redraw; movies: tools/movietext.py


@functools.cache
def loaded():
    exe, main, ents = arc.load()
    return exe, main, {(g, i): (s, n) for g, i, _, s, n in ents}


@functools.cache
def font(name, size):
    return ImageFont.truetype(str(FONTS / f"{name}.ttf"), size)


def packed(parts, group):
    """lzss.join, remembered in work/gfx/lzss: the packer is slow."""
    kept = ROOT / "work/gfx/lzss" / hashlib.sha1(b"%d" % group + b"|".join(parts)).hexdigest()
    if not kept.exists():
        kept.parent.mkdir(parents=True, exist_ok=True)
        new = kept.with_suffix(f".{os.getpid()}")
        new.write_bytes(lzss.join(list(parts), group))
        new.replace(kept)
    return kept.read_bytes()


class Pic:
    """The first image of an archive file (or the TIM number `n`), as palette indices in .px[y, x]."""

    def __init__(self, g, i, n=0):
        _, main, where = loaded()
        self.key = g, i
        d = arc.payload(main, *where[g, i])
        self.parts = [u for _, u in lzss.blocks(d, g)]  # [] when the file isn't packed
        self.block = next((k for k, u in enumerate(self.parts) if tim.scan(u)), 0)
        self.file = bytearray(self.parts[self.block] if self.parts else d)
        self.at, t = tim.scan(bytes(self.file))[n]
        end, self.mode, self.cluts, self.vx, self.vy, self.w, self.h, px = t
        self.data_at = end - len(px)
        while bytes(self.file[self.data_at:self.data_at + len(px)]) != px:  # the block may end in filling
            self.data_at -= 1
        raw = np.frombuffer(px, "<u2" if self.mode == 2 else np.uint8)  # mode 2: colours themselves, see word()
        if self.mode == 0:
            raw = np.stack((raw & 15, raw >> 4), 1).ravel()
        self.px = raw[:self.w * self.h].reshape(self.h, self.w).copy()
        self.jp = self.px.copy()

    def bytes(self):
        """The whole archive file with the new pixels."""
        flat = self.px.ravel()
        raw = (flat[::2] | flat[1::2] << 4).astype(np.uint8).tobytes() if self.mode == 0 else flat.tobytes()
        out = bytearray(self.file)
        out[self.data_at:self.data_at + len(raw)] = raw
        if self.parts:
            return packed((*self.parts[:self.block], bytes(out), *self.parts[self.block + 1:]), self.key[0])
        return bytes(out)

    def rgb(self, clut=0, px=None):
        if self.mode == 2:
            a = self.px if px is None else px
            return np.stack([(a >> s & 31) << 3 for s in (0, 5, 10)], 2).astype(np.uint8)
        pal = np.array([tim.rgb(c) for c in self.cluts[clut]] + [(255, 0, 255)] * 256, np.uint8)
        return pal[self.px if px is None else px]

    # -- drawing: boxes are (x, y, w, h)
    def fill(self, box, index):
        x, y, w, h = box
        self.px[y:y + h, x:x + w] = index

    def copy(self, box, x, y):
        """The original pixels of a box to another place."""
        bx, by, w, h = box
        self.px[y:y + h, x:x + w] = self.jp[by:by + h, bx:bx + w]

    def tile(self, box, source):
        """Fill a box with repeats of a piece of the original (paper, metal)."""
        x, y, w, h = box
        sx, sy, sw, sh = source
        piece = self.jp[sy:sy + sh, sx:sx + sw]
        self.px[y:y + h, x:x + w] = np.tile(piece, (-(-h // sh), -(-w // sw)))[:h, :w]

    def rows(self, box, clean):
        """Wipe a box on a background that is alike from top to bottom: each row becomes one of the original rows
        `clean` (their numbers in the image) at the same columns."""
        x, y, w, h = box
        for k in range(h):
            self.px[y + k, x:x + w] = self.jp[clean[k * 7 % len(clean)], x:x + w]

    def smear(self, box, ink):
        """Take writing off a background that changes from left to right: every pixel of the indices `ink` and its
        neighbours gets the pixel of the nearest clean row in the same column."""
        x, y, w, h = box
        part = self.px[y:y + h, x:x + w]
        bad = np.isin(part, list(ink))
        for k in range(w):
            clean = np.flatnonzero(~bad[:, k])
            if len(clean):
                for r in np.flatnonzero(bad[:, k]):
                    part[r, k] = part[clean[np.abs(clean - r).argmin()], k]

    def mask(self, m, x, y, index):
        """Set the pixels of a True/False picture; what lies outside the image is cut off."""
        h, w = m.shape
        x0, y0 = max(0, -x), max(0, -y)
        part = self.px[y + y0:y + h, x + x0:x + w]
        part[m[y0:y0 + part.shape[0], x0:x0 + part.shape[1]]] = index

    def put(self, m, box, index, align="center", valign="middle", outline=None, shadow=None):
        """A picture of letters into a box, one index; outline = index all round it, shadow = (dx, dy, index)."""
        x, y, w, h = box
        mh, mw = m.shape
        if mw > w or mh > h:
            raise ValueError(f"{self.key}: {mw}x{mh} pixels in a box of {w}x{h}")
        x += {"left": 0, "center": (w - mw) // 2, "right": w - mw}[align]
        y += {"top": 0, "middle": (h - mh) // 2, "bottom": h - mh}[valign]
        if outline is not None:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    self.mask(m, x + dx, y + dy, outline)
        if shadow:
            self.mask(m, x + shadow[0], y + shadow[1], shadow[2])
        self.mask(m, x, y, index)
        return x, y

    def shades(self, text, box, name, size, ramp, align="center", valign="middle", **how):
        """Smooth letters: ramp = palette indices from the faintest edge to full ink."""
        grey = letters(text, name, size, smooth=True, **how)
        x, y, w, h = box
        gh, gw = grey.shape
        if gw > w or gh > h:
            raise ValueError(f"{self.key}: {text!r} has {gw}x{gh} pixels in a box of {w}x{h}")
        x += {"left": 0, "center": (w - gw) // 2, "right": w - gw}[align]
        y += {"top": 0, "middle": (h - gh) // 2, "bottom": h - gh}[valign]
        step = 256 / (len(ramp) + 1)
        for k, index in enumerate(ramp):
            self.mask((grey >= step * (k + 1)) & (grey < (step * (k + 2) if k < len(ramp) - 1 else 257)), x, y, index)

    def paint(self, image, x, y, clut=0, allowed=None):
        """An RGB picture, each pixel in the nearest colour of a palette (of the indices `allowed`)."""
        a = np.asarray(image.convert("RGB")).astype(int)
        if self.mode == 2:
            self.px[y:y + a.shape[0], x:x + a.shape[1]] = word(a)
            return
        pick = list(allowed) if allowed is not None else list(range(len(self.cluts[clut])))
        pal = np.array([tim.rgb(self.cluts[clut][k]) for k in pick], int)
        near = ((a[:, :, None] - pal) ** 2).sum(3).argmin(2)
        self.px[y:y + a.shape[0], x:x + a.shape[1]] = np.array(pick)[near]

    def blend(self, grey, x, y, colour, clut=0, allowed=None, strength=1.0):
        """Smooth letters (letters(..., smooth=True), 0-255) mixed with the picture under them; colour = (r, g, b)."""
        h, w = grey.shape
        x0, y0 = max(0, -x), max(0, -y)
        grey = grey[y0:y0 + max(0, self.h - y - y0), x0:x0 + max(0, self.w - x - x0)]
        x, y, (h, w) = x + x0, y + y0, grey.shape
        old = self.rgb(clut)[y:y + h, x:x + w].astype(float)
        part = self.px[y:y + h, x:x + w].copy()
        a = (grey / 255 * strength)[:, :, None]
        self.paint(Image.fromarray((old * (1 - a) + np.array(colour, float) * a).round().astype(np.uint8)), x, y, clut, allowed)
        self.px[y:y + h, x:x + w][grey < 8] = part[grey < 8]

    def heal(self, box, ink=None, clut=0, allowed=None, grow=1, grain=0.0, seed=1):
        """Take writing off a picture: the pixels of a box (all, or those where ink(rgb array) is true, `grow` pixels wider)
        are filled from what lies round them. grain = strength of the noise laid over the fill (0-8)."""
        x, y, w, h = box
        pad = 3
        x0, y0, x1, y1 = max(0, x - pad), max(0, y - pad), min(self.w, x + w + pad), min(self.h, y + h + pad)
        a = self.rgb(clut)[y0:y1, x0:x1].astype(float)
        bad = np.zeros(a.shape[:2], bool)
        inner = bad[y - y0:y - y0 + h, x - x0:x - x0 + w]
        inner[:] = True if ink is None else ink(self.rgb(clut)[y:y + h, x:x + w].astype(int))
        for _ in range(grow if ink is not None else 0):
            wide = np.pad(inner, 1)
            inner |= wide[:-2, 1:-1] | wide[2:, 1:-1] | wide[1:-1, :-2] | wide[1:-1, 2:]
        if not bad.any() or bad.all():
            return
        known = ~bad                                     # first guess: grow the known pixels inwards, then smooth
        while not known.all():
            v = np.pad(np.where(known[:, :, None], a, 0), ((1, 1), (1, 1), (0, 0)))
            n = np.pad(known.astype(float), 1)
            total = v[:-2, 1:-1] + v[2:, 1:-1] + v[1:-1, :-2] + v[1:-1, 2:]
            count = n[:-2, 1:-1] + n[2:, 1:-1] + n[1:-1, :-2] + n[1:-1, 2:]
            new = ~known & (count > 0)
            a[new] = total[new] / count[new][:, None]
            known |= new
        for _ in range(200):
            v = np.pad(a, ((1, 1), (1, 1), (0, 0)), mode="edge")
            a[bad] = ((v[:-2, 1:-1] + v[2:, 1:-1] + v[1:-1, :-2] + v[1:-1, 2:]) / 4)[bad]
        if grain:
            a[bad] += np.random.default_rng(seed).normal(0, grain, (int(bad.sum()), 1))
        part = self.px[y0:y1, x0:x1].copy()
        self.paint(Image.fromarray(a.clip(0, 255).round().astype(np.uint8)), x0, y0, clut, allowed)
        self.px[y0:y1, x0:x1][~bad] = part[~bad]


def word(colour):
    """(r, g, b) or an array of them -> the colour word of a 16-bit image (event pictures, backgrounds)."""
    c = (np.asarray(colour).astype(int) + 4).clip(0, 255) >> 3
    return (0x8000 | c[..., 0] | c[..., 1] << 5 | c[..., 2] << 10).astype(np.uint16)


class Canvas(Pic):
    """An empty picture with the same drawing methods, for lettering that the sheet holds in pieces."""

    def __init__(self, w, h, index=0):
        self.key, self.w, self.h = "canvas", w, h
        self.px = np.full((h, w), index, np.uint8)
        self.jp = self.px.copy()

    def paste(self, box, pic, x, y):
        """A box of the canvas into a sheet at x, y."""
        bx, by, w, h = box
        pic.px[y:y + h, x:x + w] = self.px[by:by + h, bx:bx + w]


def pixel(text):
    """The game's own English letters (fonts/gk_letters.txt) as a True/False picture, 11 rows."""
    out, pen = np.zeros((11, 2000), bool), 0
    for c in entext.codes(text):
        advance, rows = entext.font()[c]
        for y, bits in enumerate(rows):
            for x in range(8):
                out[y, pen + x] |= bool(bits >> x & 1)
        pen += advance
    return out[:, :max(pen - 1, 1)]


def shelves(widths, rooms):
    """Places for pieces of equal height: {name: width} into rooms [(x, y, width)] -> {name: (x, y)}. Rooms may be short
    ends of rows. Tries many orders and raises when nothing fits."""
    pick = random.Random(1)
    for spread in range(4000):
        left = [list(r) for r in rooms]
        out = {}
        for name in sorted(widths, key=lambda n: (-widths[n] + (pick.gauss(0, 25) if spread else 0), n)):
            fit = [r for r in left if r[2] >= widths[name]]
            if not fit:
                break
            r = min(fit, key=lambda r: r[2])
            out[name] = r[0], r[1]
            r[0], r[2] = r[0] + widths[name], r[2] - widths[name]
        else:
            return out
    raise ValueError(f"{sum(widths.values())} pixels of pieces don't fit into {sum(r[2] for r in rooms)}")


def poke(program, address, data):
    """Bytes into the program (a bytearray) at a RAM address."""
    program[arc.off(address):arc.off(address) + len(data)] = bytes(data)


def replace(program, address, old, new):
    """New instruction words at an address; stops when the old ones aren't there."""
    if struct.unpack_from(f"<{len(old)}I", program, arc.off(address)) != tuple(old):
        raise ValueError(f"{address:08X}: not the instructions expected")
    poke(program, address, struct.pack(f"<{len(new)}I", *new))


def jump(address):
    """The instruction j address."""
    return 0x08000000 | (address & 0x0FFFFFFF) >> 2


def assemble(source, numbers=None, files=None):
    """asm/<source> through armips -> the bytes of the file it creates as BLOB. files = {name: bytes} for .incbin."""
    with tempfile.TemporaryDirectory() as tmp:
        blob, args = Path(tmp) / "blob", []
        for name, value in (numbers or {}).items():
            args += ["-equ", name, hex(value)]
        for name, data in (files or {}).items():
            (Path(tmp) / name).write_bytes(data)
            args += ["-strequ", name, (Path(tmp) / name).as_posix()]
        r = subprocess.run([str(ROOT / "tools/armips/armips.exe"), str(ROOT / "asm" / source), "-erroronwarning", "-strequ", "BLOB",
                            blob.as_posix(), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            raise RuntimeError("armips: " + (r.stdout + r.stderr).strip())
        return blob.read_bytes()


def bold(m):
    """One pixel wider strokes."""
    out = np.zeros((m.shape[0], m.shape[1] + 1), bool)
    out[:, :-1] |= m
    out[:, 1:] |= m
    return out


def letters(text, name, size, xscale=1.0, slant=0.0, smooth=False, spacing=0, width=None):
    """Letters of a TrueType font of fonts/, cut to their ink. width: narrow them until they fit. slant: pixels a row."""
    f, big = font(name, size * 4), 0
    widths = [f.getlength(ch) for ch in text]
    im = Image.new("L", (int(sum(widths) + spacing * 4 * len(text)) + 40 * 4, size * 8), 0)
    d, pen = ImageDraw.Draw(im), 80
    if spacing:
        for ch, w in zip(text, widths):
            d.text((pen, size), ch, font=f, fill=255)
            pen += w + spacing * 4
    else:
        d.text((pen, size), text, font=f, fill=255)
    if slant:
        h = im.height
        im = im.transform((im.width + int(slant * h), h), Image.AFFINE, (1, slant, -slant * h, 0, 1, 0), Image.BICUBIC)
    box = im.getbbox()
    top = f.getbbox("H")[1] + size  # keep the line's own height, so words without tails stand on the same line
    low = f.getbbox("H")[3] + size
    im = im.crop((box[0], min(box[1], top), box[2], max(box[3], low)))
    w = im.width / 4 * xscale
    if width and w > width:
        w = width
    im = im.resize((max(1, round(w)), max(1, round(im.height / 4))), Image.LANCZOS if smooth else Image.BOX)
    a = np.asarray(im)
    return a if smooth else a >= 112


@functools.cache
def groups():
    out = {}
    for p in sorted(GFX.glob("*.py")):
        spec = importlib.util.spec_from_file_location(f"gfx_{p.stem}", p)
        out[p.stem] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(out[p.stem])
    return out


def draw(only=None):
    """{(group, index, tim): Pic} after every group has drawn."""
    pics = {}

    def open_(g, i, n=0):
        if (g, i, n) not in pics:
            pics[g, i, n] = Pic(g, i, n)
        return pics[g, i, n]

    for name, m in groups().items():
        if not only or name in only:
            m.draw(open_)
    return pics


def twins(g, i):
    """Option mode's packed copies of an image: the album (24) of the event pictures (32), and 26 of character art (31)."""
    if g == 32:
        return [(24, i)]
    return [(26, k) for k, n in enumerate((2, 5, 6, 8)) if (g, n) == (31, i)]


def edits(program=None):
    """{(group, index): file}. Groups with a patch(program) change tables of the program that go with their images."""
    out = {}
    for (g, i, n), p in draw().items():
        if (g, i) in out:
            raise ValueError(f"{g}/{i}: two images of one file were redrawn")
        out[g, i] = p.bytes()
        for twin in twins(g, i):
            q = Pic(*twin)
            q.px = p.px
            out[twin] = q.bytes()
    for m in groups().values():
        if hasattr(m, "files"):  # files that are no images
            out.update(m.files())
        if program is not None and hasattr(m, "patch"):
            m.patch(program)
    return out


def survey():
    with open(SURVEY, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def files_of(row):
    """{(group, index)} of a survey row ("31/0-11,13"); empty for movies."""
    out, group = set(), None
    for part in row["files"].split(","):
        m = re.fullmatch(r"\s*(?:(\d+)/)?(\d+)(?:-(\d+))?\s*", part)
        if not m:
            continue
        group = int(m[1]) if m[1] else group
        out |= {(group, i) for i in range(int(m[2]), int(m[3] or m[2]) + 1)}
    return out


def untouched(pics, rows, kept_rows, kept_files):
    """Files of the survey that are neither redrawn, a copy of a redrawn one, nor kept with a reason; and stale reasons."""
    drawn = {(g, i) for (g, i, _), p in pics.items() if (p.px != p.jp).any()}
    drawn |= {t for f in drawn for t in twins(*f)}
    bad = [f"{r['id']}: {g}/{i} is neither redrawn nor in KEPT_FILES" for r in rows
           if r["kind"] not in KEPT and r["id"] not in kept_rows for g, i in sorted(files_of(r) - drawn - set(kept_files))]
    return bad + [f"{g}/{i}: in KEPT_FILES but redrawn" for g, i in sorted(set(kept_files) & drawn)]


def side_by_side(p, clut, crop=None, zoom=3):
    out = [p.rgb(clut, px) for px in (p.jp, p.px)]
    if crop:
        x, y, w, h = crop
        out = [a[y:y + h, x:x + w] for a in out]
    gap = np.full((out[0].shape[0], 2, 3), (255, 0, 255), np.uint8)
    im = Image.fromarray(np.concatenate((out[0], gap, out[1]), 1))
    return im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", nargs="*")
    ap.add_argument("--zoom", type=int, default=3)
    ap.add_argument("--crop")
    ap.add_argument("--out", default=str(ROOT / "work/gfx/show.png"))
    a = ap.parse_args()
    crop = [int(x) for x in a.crop.split(",")] if a.crop else None
    if a.what[:1] == ["where"]:
        p = Pic(*map(int, a.what[1].split("/")))
        x, y, w, h = map(int, a.what[2].split(","))
        n = np.bincount(p.px[y:y + h, x:x + w].ravel())
        print(" ".join(f"{k}:{c}{[tim.rgb(cl[k]) for cl in p.cluts[:3]] if len(p.cluts) <= 3 else ''}" for k, c in enumerate(n) if c))
        return 0
    if a.what[:1] == ["show"]:
        g, i = map(int, a.what[1].split("/"))
        p = draw().get((g, i, 0)) or Pic(g, i)
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        im = side_by_side(p, int(a.what[2]) if len(a.what) > 2 else 0, crop, a.zoom)
        im.save(a.out)
        print(a.out, im.size)
        return 0
    pics = draw()
    rows = survey()
    import movietext                                   # it uses this module, so not at the top
    for entry in (e for titles in movietext.TITLES.values() for e in titles):
        movietext.lettering(entry[6])                  # stops here when a line does not fit
    done = {r for m in groups().values() for r in m.ROWS} | set(movietext.ROWS)
    bad = [f"unknown row {r}" for r in sorted(done - {r["id"] for r in rows})]
    kept = {k for m in groups().values() for k in getattr(m, "KEPT", {})}
    bad += [f"{r['id']} ({r['files']}): not redrawn: {r['japanese'][:60]}" for r in rows
            if r["kind"] not in KEPT and r["id"] not in done | kept]
    bad += [f"{g}/{i}: opened but not changed" for (g, i, _), p in pics.items() if (p.px == p.jp).all()]
    kept_files = {f: why for m in groups().values() for f, why in getattr(m, "KEPT_FILES", {}).items()}
    bad += untouched(pics, rows, kept, kept_files)
    print(f"{len(pics)} images redrawn, {len(done)} rows of the survey; kept with a reason: {len(kept)} rows, "
          f"{len(kept_files)} files of redrawn rows")
    print("\n".join(bad) or "gfx: ok")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
