"""Story-script (archive group 35) disassembler. Format notes: docs/re/script.md.

    python -X utf8 tools/scn.py ops             # opcode -> decoder class, handler, uses
    python -X utf8 tools/scn.py dis N           # listing of file N
    python -X utf8 tools/scn.py check           # every file: linear decode is clean, every jump lands on an instruction
"""
import struct
import sys
from collections import Counter

import arc

DECODER = 0x8001543C   # 256 pointers: argument reader per opcode (80065CA0)
HANDLER = 0x80014F3C   # 255 pointers: command body (80062A88)
CLASS = {
    0x80065CF8: "end", 0x80065FD8: "stop", 0x80065D14: 4, 0x80065D34: 0, 0x80065D54: "sel", 0x80065D90: 3, 0x80065DB0: "str",
    0x80065DD0: "str", 0x80065DF0: "n", 0x80065E24: 2, 0x80065E4C: "count", 0x80065E7C: 1, 0x80065EA4: 0,
    0x80065EC4: "bad",
}
GROUP = 35


def decoder_table(exe):
    return [CLASS[x] for x in struct.unpack_from("<256I", exe, arc.off(DECODER))]


def decode(d, table, start=0):
    """[(offset, opcode, args bytes)] by linear sweep; stops at the zero padding or at a byte with no decoder."""
    out, p = [], start
    while p < len(d):
        op = d[p]
        k = table[op]
        if k == "bad":
            break
        q = p + 1
        if k == "stop":  # FF: the reader does not advance, so the script never runs past it
            out.append((p, op, b""))
            return out, p + 1
        if k == "end":
            args = b""
        elif k == "str":
            e = d.index(b"\0", q)
            args = d[q:e]
            q = e + 1
            out.append((p, op, args))
            p = q
            continue
        else:
            n = {"sel": 5 if d[q] == 2 else 7, "count": d[q]}.get(k, k)
            if k == "n":
                n = d[q] + 1
            args = d[q:q + n]
        out.append((p, op, args))
        p = q + len(args)
    return out, p


COND = {0xBA: 1, 0x88: 4, 0x89: 4, 0x8C: 2, 0x8D: 2, 0x8E: 2, 0x8F: 3, 0x90: 3}  # 91/92: 2 + a count byte's worth


def targets(op, a):
    """Offsets inside `a` of the little-endian u16 script addresses this instruction can jump to."""
    if op == 0x93:               # goto (BB takes two event numbers, not an address: 80062DF4)
        return [0]
    if op == 0x80:               # row of the talk/move menu: two numbers (place, person), where that choice goes on
        return [2]
    if op == 0x86:              # answer branch: count, then one address per choice
        return [1 + 2 * i for i in range(a[0])]
    if op == 0xBC:               # byte length, condition count, conditions, one address per condition
        p = 2
        for _ in range(a[1]):
            # An unknown token consumes nothing (80064468). File 3 at 0x192 relies on it: 6 conditions declared, 4
            # given, so the parser stalls on the first target's low byte: never let that byte become a known token.
            p += 2 + a[p + 1] if a[p] in (0x91, 0x92) else COND.get(a[p], 0)
        if p + 2 * a[1] != len(a):
            raise ValueError(f"BC length: conditions end at {p}, {a.hex(' ')}")
        return [p + 2 * i for i in range(a[1])]
    return []


def files():
    exe, main, ents = arc.load()
    t = decoder_table(exe)
    return exe, t, {i: main[s * 2048:(s + n) * 2048] for g, i, _, s, n in ents if g == GROUP}


def show(args):
    return args.decode("cp932", "replace")


def main(argv):
    exe, table, fs = files()
    if argv[0] == "ops":
        h = struct.unpack_from("<255I", exe, arc.off(HANDLER))
        uses, ex = Counter(), {}
        for i, d in fs.items():
            for p, op, a in decode(d, table)[0]:
                uses[op] += 1
                ex.setdefault(op, []).append(a)
        for op in range(256):
            if table[op] != "bad":
                e = [x.hex(" ") if table[op] != "str" else show(x) for x in ex.get(op, [])[:4]]
                print(f"{op:02x} {table[op]!s:5} {h[op] if op < 255 else 0:08x} {uses[op]:6d} {e}")
    elif argv[0] == "dis":
        ins, end = decode(fs[int(argv[1])], table)
        for p, op, a in ins:
            print(f"{p:05x} {op:02x} " + (show(a) if table[op] == "str" else a.hex(" ")))
        print(f"{end:05x} end")
    elif argv[0] == "check":
        bad = jumps = 0
        for i, d in fs.items():
            ins, end = decode(d, table)
            rest = d[end:].rstrip(b"\0").removeprefix(b"\xff")  # every file ends FF FF
            if ins[-1][1] != 0xFF or rest:
                bad += 1
                print(f"file {i}: stops at {end:#x}, {len(rest)} bytes left over")
            # A string's terminator is a legal target too: opcode 00 does nothing (file 3, 0x650 and 0x6FA).
            at = {p for p, *_ in ins} | {p + 1 + len(a) for p, op, a in ins if table[op] == "str"}
            for p, op, a in ins:
                for o in targets(op, a):
                    jumps += 1
                    t, = struct.unpack_from("<H", a, o)
                    if t not in at:
                        bad += 1
                        print(f"file {i}: {p:#x} op {op:02x} jumps to {t:#x}, not an instruction")
        print(len(fs), "files,", jumps, "jumps,", bad, "problems")
        sys.exit(bool(bad))


if __name__ == "__main__":
    main(sys.argv[1:])
