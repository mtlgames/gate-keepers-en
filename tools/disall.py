"""Linear disassembly of the PS-X EXE into work/exe.asm, with lui/addiu pairs, jal targets and strings resolved.

    python -X utf8 tools/disall.py [EXE] [OUT]
"""
import struct
import sys

import capstone

HI = {"addiu", "ori", "lw", "lh", "lhu", "lb", "lbu", "sw", "sh", "sb"}


def main(exe="work/disc1/tree/SLPS_022.46", out="work/exe.asm"):
    data = open(exe, "rb").read()
    base = struct.unpack("<I", data[0x18:0x1C])[0]
    code = data[0x800:]
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 | capstone.CS_MODE_LITTLE_ENDIAN)
    md.skipdata = True
    regs = {}
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for i in md.disasm(code, base):
            note = ""
            ops = i.op_str.replace(" ", "").split(",")
            if i.mnemonic == "lui":
                regs[ops[0]] = int(ops[1], 0) << 16
            elif i.mnemonic in HI:
                try:
                    if "(" in ops[-1]:
                        off, reg = ops[-1][:-1].split("(")
                        off = int(off or "0", 0)
                    else:
                        reg, off = ops[1], int(ops[2], 0)
                    if reg in regs:
                        a = (regs[reg] | off) if i.mnemonic == "ori" else (regs[reg] + off) & 0xFFFFFFFF
                        note = f"  ; {a:08x}"
                        o = a - base
                        if 0 <= o < 0x8000:
                            s = code[o:o + 40].split(b"\0")[0]
                            if len(s) > 3:
                                note += " " + repr(s.decode("cp932", "replace"))
                except ValueError:
                    pass
                if not i.mnemonic.startswith("s"):
                    regs.pop(ops[0], None)
            f.write(f"{i.address:08x} {i.mnemonic:8s}{i.op_str}{note}\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
