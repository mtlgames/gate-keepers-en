"""Every sprite a scene draws, with its rectangle on screen and in VRAM, read from the drawing list in RAM.

    python -X utf8 tools/debug/sprites.py message_01 save_ask ...   [--set original] [--disc 1] [--image 0/12]
Loads the scene's state from work/states (tools/debug/scenes.py makes them), dumps RAM and walks the ordering table.
--image G/I: only sprites that read this image, u and v counted from its left top corner. Prints: x,y wxh <- u,v wxh clut.
"""
import argparse
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(ROOT / "tools"))
import arc  # noqa: E402
import tim  # noqa: E402
from skill import SKILL  # noqa: E402

CTX = 0x1E0EC0
SIZES = {0x64: None, 0x74: (8, 8), 0x7C: (16, 16)}


def ram_of(scene, disc, build):
    out = ROOT / f"work/qa/sprites/{build}{disc}_{scene}"
    out.mkdir(parents=True, exist_ok=True)
    states = ROOT / f"work/states/{build}/disc{disc}"
    state = states / f"{scene}.sstate"
    if not state.exists():
        sys.exit(f"no state {state}")
    cue = {"original": ROOT / f"rom/Gate Keepers (Japan) (Disc {disc}).cue", "marker": ROOT / f"build/marker_disc{disc}.cue"}[build]
    subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), str(cue), "--out", str(out), "--state-in",
                    str(state), "--frames", "31", "--script", str(Path(SKILL) / "scripts/lua/probes/ramdump.lua"), "--var", "RAM_EVERY=30"],
                   cwd=ROOT, check=True, capture_output=True)
    return max(out.glob("ram_*.bin"), key=lambda p: p.name).read_bytes()


def word(ram, a):
    return struct.unpack_from("<I", ram, a & 0x1FFFFC)[0]


def packets(ram, buffer):
    """The words of every packet of a drawing list, in drawing order."""
    base = CTX + buffer * 0x8000 + 0xF0
    n = 1
    while n < 0x1FFC and base + 4 * n < len(ram):  # the table ends where an entry is no link any more
        w = word(ram, base + 4 * n)
        if w >> 24 or not (w & 0xFFFFFF):
            break
        n += 1
    a, seen = base + 4 * (n - 1), 0
    while a != 0xFFFFFF and seen < 20000:
        w = word(ram, a)
        if w >> 24:
            yield [word(ram, a + 4 + 4 * k) for k in range(w >> 24)]
        a, seen = w & 0xFFFFFF, seen + 1


def sprites(ram, buffer):
    """(x, y, w, h, vram x in 4-bit pixels, vram y, w, h, clut, depth) of textured rectangles and quads."""
    page = 0
    for p in packets(ram, buffer):
        while p:
            c = p[0] >> 24
            if c >> 5 == 7:
                if c == 0xE1:
                    page = p[0] & 0x1FF
                p = p[1:]
            elif c in (0x2C, 0x2D, 0x2E, 0x2F, 0x3C, 0x3D, 0x3E, 0x3F):
                step = 3 if c >= 0x3C else 2
                pts = [p[1 + step * k:3 + step * k] for k in range(4)]
                if len(pts[3]) < 2:
                    break
                xy = [struct.unpack("<hh", struct.pack("<I", q[0])) for q in pts]
                uv = [(q[1] & 255, q[1] >> 8 & 255) for q in pts]
                page, clut = pts[1][1] >> 16 & 0x1FF, pts[0][1] >> 16
                x, y = xy[0]
                yield (*rect(x, y, xy[3][0] - x, xy[3][1] - y, *uv[0], uv[3][0] - uv[0][0], uv[3][1] - uv[0][1], page), clut, page >> 7 & 3)
                p = p[step * 4 + (1 if step == 2 else 0):]
            elif c & 0xE4 == 0x64:
                size = c >> 3 & 3
                x, y = struct.unpack("<hh", struct.pack("<I", p[1]))
                u, v, clut = p[2] & 255, p[2] >> 8 & 255, p[2] >> 16
                w, h = struct.unpack("<hh", struct.pack("<I", p[3])) if size == 0 else (1 << [0, 0, 3, 4][size],) * 2
                yield (*rect(x, y, w, h, u, v, w, h, page), clut, page >> 7 & 3)
                p = p[4 if size == 0 else 3:]
            else:
                break


def rect(x, y, w, h, u, v, uw, vh, page):
    depth = page >> 7 & 3
    return x, y, w, h, (page & 15) * (256 if depth == 0 else 128 if depth == 1 else 64) + u, (page >> 4 & 1) * 256 + v, uw, vh


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="+")
    ap.add_argument("--set", default="original", choices=("original", "marker"))
    ap.add_argument("--disc", type=int, default=1)
    ap.add_argument("--image")
    a = ap.parse_args()
    box = None
    if a.image:
        g, i = map(int, a.image.split("/"))
        _, main_, ents = arc.load()
        s, n = next((s, n) for eg, ei, _, s, n in ents if (eg, ei) == (g, i))
        d = arc.payload(main_, s, n)
        if g in (23, 24, 25):
            import lzss
            d = lzss.unpack(d)
        t = tim.scan(d)[0][1]
        k = 4 if t[1] == 0 else 2
        box = t[3] * k, t[4], t[5], t[6], t[1]
    with ThreadPoolExecutor(4) as pool:
        rams = list(pool.map(lambda s: ram_of(s, a.disc, a.set), a.scenes))
    for scene, ram in zip(a.scenes, rams):
        lists = [list(dict.fromkeys(sprites(ram, b))) for b in (0, 1)]
        found = max(lists, key=len)
        print(f"== {scene}: {len(lists[0])} / {len(lists[1])} sprites")
        for x, y, w, h, u, v, uw, vh, clut, depth in found:
            if box:
                if depth != box[4] or not (box[0] <= u < box[0] + box[2] and box[1] <= v < box[1] + box[3]):
                    continue
                u, v = u - box[0], v - box[1]
            print(f"{x},{y} {w}x{h} <- {u},{v}{'' if (uw, vh) == (w, h) else f' {uw}x{vh}'} c{clut & 63},{clut >> 6}", end="; ")
        print()


if __name__ == "__main__":
    main()
