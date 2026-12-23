"""The game's LZSS (routine 8009C210): Okumura's classic, 4 KB window filled with zeros, writing from 0xFEE.

Header: u32 compressed size (header included), u32 unpacked size. Then flag bytes read low bit first: 1 = literal,
0 = two bytes (position low; position high in bits 4-7, length - 3 in bits 0-3).

pack() repeats Okumura's lzss.c, search tree included: which of several equal matches it picks depends on that tree, and
so all 87 files of the game pack to their original bytes (tests/test_archive.py).
"""
import struct

N, START, LONGEST = 4096, 0xFEE, 18


class Tree:
    """lzss.c's binary search trees over the 4096 ring places, one tree per first byte (roots at N + 1 + byte)."""

    def __init__(self, buf):
        self.buf = buf
        self.left, self.right, self.dad = [N] * (N + 1), [N] * (N + 257), [N] * (N + 1)
        self.keys = [0] * N

    def insert(self, at):
        """Add the 18 bytes at buf[at]; return the (length, ring place) of the longest match met on the way down."""
        left, right, dad, keys = self.left, self.right, self.dad, self.keys
        raw, r = self.buf[at:at + LONGEST], at % N
        key = keys[r] = int.from_bytes(raw, "big")
        left[r] = right[r] = N
        side, p, length, place = right, N + 1 + raw[0], 0, 0
        while True:
            q = side[p]
            if q == N:
                side[p] = r
                dad[r] = p
                return length, place
            p = q
            same = LONGEST - ((key ^ keys[p]).bit_length() + 7) // 8
            if same > length:
                length, place = same, p
                if same == LONGEST:
                    break
            side = right if key > keys[p] else left
        # all 18 bytes match: the new node takes the old one's place in the tree
        a, b, d = left[p], right[p], dad[p]
        left[r], right[r], dad[r] = a, b, d
        dad[a] = dad[b] = r
        (right if right[d] == p else left)[d] = r
        dad[p] = N
        return length, place

    def delete(self, p):
        left, right, dad = self.left, self.right, self.dad
        if dad[p] == N:
            return
        if right[p] == N:
            q = left[p]
        elif left[p] == N:
            q = right[p]
        else:
            q = left[p]
            if right[q] != N:
                while right[q] != N:
                    q = right[q]
                right[dad[q]] = left[q]
                dad[left[q]] = dad[q]
                left[q] = left[p]
                dad[left[p]] = q
            right[q] = right[p]
            dad[right[p]] = q
        d = dad[p]
        dad[q] = d
        (right if right[d] == p else left)[d] = q
        dad[p] = N


def pack(data):
    """Compress; about 2.5 s per MB."""
    if not data:
        raise ValueError("nothing to pack")
    base = N + START  # place of data[0]; place % N is its ring place. The zeros before it are the empty window
    buf = bytearray(base) + data
    end = len(buf)
    for _ in range(LONGEST):
        buf.append(buf[-N])  # past the end the ring still holds the bytes of one lap before, and the search reads them
    tree = Tree(buf)
    for i in range(1, LONGEST + 1):
        tree.insert(base - i)
    length, place = tree.insert(base)
    out, flag, bit, pos = bytearray(1), 0, 1, base
    while pos < end:
        if bit == 0x100:
            flag, bit = len(out), 1
            out.append(0)
        n = min(length, end - pos)
        if n < 3:
            n = 1
            out[flag] |= bit
            out.append(buf[pos])
        else:
            out += bytes((place & 0xFF, place >> 4 & 0xF0 | n - 3))
        bit <<= 1
        for _ in range(n):
            pos += 1
            tree.delete((pos + LONGEST - 1) % N)
            if pos < end:
                length, place = tree.insert(pos)
    return struct.pack("<2I", len(out) + 8, len(data)) + out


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


def join(parts, group):
    """The archive file (arc.pack's payload) for the unpacked blocks of one file: the inverse of blocks()."""
    packed = [pack(p) for p in parts]
    if len(packed) != {23: 1, 24: 1, 25: 1, 26: 2}[group]:
        raise ValueError(f"group {group} does not hold {len(packed)} blocks")
    sizes = b""
    if group == 26:
        packed[0] += bytes(-len(packed[0]) % 4)  # the second block starts on a word, and the first size says where
        sizes = struct.pack("<2I", *map(len, packed))
    return sizes + b"".join(packed)
