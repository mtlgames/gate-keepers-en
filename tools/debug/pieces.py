"""What the message routines of the file screen (modes 4 and 7) draw with the sentence sheet 0/12: runs them in unicorn.

    python -X utf8 tools/debug/pieces.py [ROUTINE ...] [--program FILE]     (needs `pip install unicorn`)
Every routine takes the work area, sets the places of some of its 79 sprites (tables at 0x80015DA4 / DF4 / E44 = u, v,
width) and links them into the drawing list with 8A3368. Prints piece@x,y and its texture rectangle. gfx/save_messages.py
holds the list with the English.
"""
import argparse
import struct
import sys
from pathlib import Path

import unicorn as un
import unicorn.mips_const as mc

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(ROOT / "tools"))
import arc  # noqa: E402

ROUTINES = [0x80077CF0, 0x80077F24, 0x800781D4, 0x80078414, 0x800785C8, 0x80078894, 0x80078A14, 0x80078BE4, 0x80078D98, 0x80078FF8,
            0x80079250, 0x80079428, 0x80079668, 0x80079910, 0x80079B44, 0x80079D84, 0x80079E8C, 0x80079FDC, 0x8007A1AC, 0x8007A49C,
            0x8007A744, 0x8007A9BC, 0x8007ABD8, 0x8007ADD4, 0x8007B04C, 0x8007B260, 0x8007B3C8, 0x8007B67C, 0x8007B99C, 0x8007BCBC,
            0x8007BF34, 0x8007C194, 0x8007C418]
ADDPRIM, SETUP, WORK, CTX, STOP = 0x800A3368, 0x80075FE4, 0x80180000, 0x801A0000, 0x801FF000
SPRITES, SIZE, COUNT = 0x284, 0x14, 79


class Machine:
    def __init__(self, exe):
        self.mu = mu = un.Uc(un.UC_ARCH_MIPS, un.UC_MODE_MIPS32 | un.UC_MODE_LITTLE_ENDIAN)
        mu.mem_map(0, 0x200000)  # unicorn's MIPS maps 0x80000000 to the physical address 0, and mem_read takes that one
        mu.mem_map(0x1F800000, 0x10000)
        mu.mem_write(0x10000, bytes(exe[0x800:]))
        mu.mem_write(WORK & 0x1FFFFF, struct.pack("<I", CTX))
        self.drawn = []
        mu.hook_add(un.UC_HOOK_CODE, self.addprim, begin=ADDPRIM, end=ADDPRIM)

    def addprim(self, mu, address, size, _):
        self.drawn.append(mu.reg_read(mc.UC_MIPS_REG_A1))
        mu.reg_write(mc.UC_MIPS_REG_PC, mu.reg_read(mc.UC_MIPS_REG_RA))

    def call(self, routine, a0=WORK):
        self.drawn = []
        self.mu.reg_write(mc.UC_MIPS_REG_A0, a0)
        self.mu.reg_write(mc.UC_MIPS_REG_SP, 0x801FE000)
        self.mu.reg_write(mc.UC_MIPS_REG_RA, STOP)
        self.mu.emu_start(routine, STOP, count=2000000)
        return self.drawn

    def pieces(self, routine):
        """[(piece, x, y, u, v, width)] in the order of drawing."""
        out = []
        for a in self.call(routine):
            k, rest = divmod(a - WORK - SPRITES, SIZE)
            if 0 <= k < COUNT and not rest:
                d = self.mu.mem_read(a & 0x1FFFFF, SIZE)
                x, y = struct.unpack_from("<hh", d, 8)
                out.append((k, x, y, d[12], d[13], struct.unpack_from("<h", d, 16)[0]))
        return out


def picture(exe, routines, build, out):
    """Every message drawn from the sheet, three beside each other, with the window's inner edges (66-246) marked."""
    import gfx
    import numpy as np
    from PIL import Image
    sheet = (gfx.draw(["file_screen"])[0, 12, 0] if build else gfx.Pic(0, 12)).px
    tiles = []
    for r in routines:
        m = Machine(exe)
        m.call(SETUP)
        a = np.full((62, 320), 7, np.uint8)
        drawn = m.pieces(r)
        if len({k for k, *_ in drawn}) != len(drawn):
            sys.exit(f"{r:08X} links a piece twice: {drawn}")
        a[:, (66, 246)] = 9
        for k, x, y, u, v, w in drawn:
            y -= 64 if y < 150 else 160
            if w and v + 12 <= 256:
                part = sheet[v:v + 12, u:u + w] == 1
                a[y:y + 12, x:x + part.shape[1]][part] = 1
        tiles.append(a)
    tiles += [np.full((62, 320), 7, np.uint8)] * (-len(tiles) % 3)
    rows = [np.concatenate(tiles[k:k + 3], 1) for k in range(0, len(tiles), 3)]
    im = np.concatenate([np.concatenate((r, np.zeros((2, 960), np.uint8))) for r in rows])
    colours = np.zeros((16, 3), np.uint8)
    colours[1], colours[7], colours[9] = (30, 30, 60), (180, 180, 205), (220, 60, 60)
    Image.fromarray(colours[im]).save(out)
    print(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("routines", nargs="*", type=lambda x: int(x, 16))
    ap.add_argument("--build", action="store_true", help="with the changes of gfx/file_screen.py")
    ap.add_argument("--picture", help="PNG of all messages as they stand on the screen")
    a = ap.parse_args()
    exe = arc.load()[0]
    if a.build:
        import gfx
        exe = bytearray(exe)
        gfx.groups()["file_screen"].patch(exe)
    if a.picture:
        return picture(exe, a.routines or ROUTINES, a.build, a.picture)
    for r in a.routines or ROUTINES:
        m = Machine(exe)
        m.call(SETUP)
        try:
            print(f"{r:08X}", " ".join(f"{k}@{x},{y}<{u},{v},{w}>" for k, x, y, u, v, w in m.pieces(r)))
        except un.UcError as e:
            print(f"{r:08X} stopped at {m.mu.reg_read(mc.UC_MIPS_REG_PC):08X}: {e}; drew {len(m.drawn)}")


if __name__ == "__main__":
    main()
