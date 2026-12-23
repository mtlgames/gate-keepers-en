"""PS1 TIM reader and archive-wide PNG export for the graphics survey.

    python -X utf8 tools/tim.py scan                # every TIM in the archive: name, bpp, palettes, VRAM x,y, size
    python -X utf8 tools/tim.py png OUT [G ...]     # export them (all, or only groups G), first palette
    python -X utf8 tools/tim.py sheets OUT [G ...]  # labelled contact sheets
"""
import pathlib
import struct
import sys

from PIL import Image, ImageDraw

import arc
import lzss


def rgb(c):
    return ((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3)


def parse(d, o):
    """(end offset, mode, cluts, image x, y, width in px, height, pixel bytes) for the TIM at o, or None."""
    if o + 20 > len(d) or d[o:o + 4] != b"\x10\0\0\0":
        return None
    flag, = struct.unpack_from("<I", d, o + 4)
    if flag & ~0xB or flag & 7 > 3:
        return None
    mode, p, cluts = flag & 7, o + 8, []
    if flag & 8:
        if p + 12 > len(d):
            return None
        n, cx, cy, cw, ch = struct.unpack_from("<I4H", d, p)
        if n != 12 + cw * ch * 2 or p + n > len(d) or cx >= 1024 or cy >= 512:
            return None
        c = struct.unpack_from(f"<{cw * ch}H", d, p + 12)
        step = {0: 16, 1: 256}.get(mode, cw)
        cluts = [c[i:i + step] for i in range(0, len(c), step)]
        p += n
    if p + 12 > len(d):
        return None
    n, x, y, w, h = struct.unpack_from("<I4H", d, p)
    if n < 12 + w * h * 2 or n > 12 + w * h * 2 + 3 or p + n > len(d) or not w or not h or x >= 1024 or y >= 512:
        return None
    px = w * 2 * 8 // {0: 4, 1: 8, 2: 16, 3: 24}[mode]
    return p + n, mode, cluts, x, y, px, h, d[p + 12:p + 12 + w * h * 2]


def scan(d):
    """[(offset, parsed)] for every TIM at a 4-aligned offset."""
    out, o = [], 0
    while (o := d.find(b"\x10\0\0\0", o)) >= 0:
        t = parse(d, o) if o % 4 == 0 else None
        if t:
            out.append((o, t))
            o = t[0]
        else:
            o += 1
    return out


def image(t, clut=0):
    _, mode, cluts, _, _, w, h, px = t
    im = Image.new("RGB", (w, h))
    if mode == 0:
        pal = cluts[clut] if cluts else [i * 0x842 for i in range(16)]
        im.putdata([rgb(pal[n]) for b in px for n in (b & 15, b >> 4)][:w * h])
    elif mode == 1:
        pal = cluts[clut] if cluts else [(i >> 3) * 0x421 for i in range(256)]
        im.putdata([rgb(pal[b]) if b < len(pal) else (255, 0, 255) for b in px[:w * h]])
    elif mode == 2:
        im.putdata([rgb(c) for c in struct.unpack(f"<{w * h}H", px[:w * h * 2])])
    else:
        im = Image.frombytes("RGB", (w, h), px[:w * h * 3])
    return im


def archive_tims(only=()):
    """(name, TIM) for every image in the archive, LZSS blocks unpacked; name = group_index[zBLOCK]_offset."""
    _, data, ents = arc.load()
    for g, i, _, s, c in ents:
        if only and g not in only:
            continue
        d = data[s * 2048:(s + c) * 2048]
        packed = lzss.blocks(d, g)
        for tag, blob in [(f"z{o:x}", u) for o, u in packed] or [("", d)]:
            for o, t in scan(blob):
                yield f"{g:02d}_{i:03d}{tag}_{o:x}", t


def sheets(out, only, width=1290):
    """Labelled contact sheets of every image at 1:1, as many as fit in 1290x1290 each."""
    x = y = row = n = 0
    im = None

    def flush():
        nonlocal n
        if im:
            im.save(out / f"sheet_{n:03d}.png")
            n += 1

    for name, t in archive_tims(only):
        pic = image(t)
        if pic.height > 1200:  # frame strips: fold into columns
            cols = -(-pic.height // 1200)
            fold = Image.new("RGB", (cols * (pic.width + 2), 1200))
            for k in range(cols):
                fold.paste(pic.crop((0, k * 1200, pic.width, (k + 1) * 1200)), (k * (pic.width + 2), 0))
            pic = fold
        if im and x + pic.width > width:
            x, y, row = 0, y + row, 0
        if im is None or y + pic.height + 14 > 1290:
            flush()
            im, x, y, row = Image.new("RGB", (max(width, pic.width), 1290), (60, 0, 60)), 0, 0, 0
        ImageDraw.Draw(im).text((x + 1, y), name, fill=(255, 255, 0))
        im.paste(pic, (x, y + 12))
        x, row = x + max(pic.width, 78) + 4, max(row, pic.height + 16)
    flush()
    print(n, "sheets")


def main(argv):
    out = pathlib.Path(argv[1]) if len(argv) > 1 else None
    only = {int(x) for x in argv[2:]}
    if out:
        out.mkdir(parents=True, exist_ok=True)
    if argv[0] == "sheets":
        return sheets(out, only)
    n = 0
    for name, t in archive_tims(only):
        n += 1
        if argv[0] == "png":
            image(t).save(out / f"{name}.png")
        else:
            print(f"{name} mode {t[1]} cluts {len(t[2]):2d} at {t[3]},{t[4]} {t[5]}x{t[6]}")
    print(n, "TIMs")


if __name__ == "__main__":
    main(sys.argv[1:])
