"""The game's LZSS (routine 8009C210): Okumura's classic, 4 KB window filled with zeros, writing from 0xFEE.

Header: u32 compressed size (header included), u32 unpacked size. Then flag bytes read low bit first: 1 = literal,
0 = two bytes (position low; position high in bits 4-7, length - 3 in bits 0-3).
"""
import struct

N, START, LONGEST = 4096, 0xFEE, 18


def header(d, o=0):
    """(compressed size, unpacked size) if a plausible block starts at o, else None."""
    if o + 16 > len(d):
        return None
    c, u = struct.unpack_from("<2I", d, o)
    return (c, u) if 9 < c <= len(d) - o and 16 <= u <= 0x80000 and c < u * 9 // 8 + 16 else None


def unpack(d, o=0):
    size, want = struct.unpack_from("<2I", d, o)
    end, p = o + size, o + 8
    win, w, out, flags = bytearray(N), START, bytearray(), 0
    while p < end:
        flags >>= 1
        if not flags & 0x100:
            flags = d[p] | 0xFF00
            p += 1
            if p >= end:
                break
        if flags & 1:
            run = d[p:p + 1]
            p += 1
            out += run
            win[w] = run[0]
            w = (w + 1) % N
        else:
            if p + 1 >= end:
                break
            pos, n = d[p] | (d[p + 1] & 0xF0) << 4, (d[p + 1] & 15) + 3
            p += 2
            for k in range(n):
                b = win[(pos + k) % N]
                out.append(b)
                win[w] = b
                w = (w + 1) % N
    if len(out) != want:
        raise ValueError(f"unpacked {len(out)} bytes, header says {want}")
    return bytes(out)


def blocks(d, group):
    """[(offset, unpacked bytes)] for one archive file. Groups 23-25 hold one block; 26 starts with two sizes, then two."""
    if group in (23, 24, 25):
        return [(0, unpack(d))]
    if group == 26:
        a, b = struct.unpack_from("<2I", d)
        return [(8, unpack(d, 8)), (8 + a, unpack(d, 8 + a))]
    return []
