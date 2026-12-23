"""Search or cut the program disassembly (work/exe.asm, written by disall.py).

    python -X utf8 tools/asmgrep.py grep REGEX [CONTEXT]     matching lines, compact, with the function they sit in
    python -X utf8 tools/asmgrep.py cut START [END]          one function (END default: its jr $ra), 8 instructions a
                                                             line, the address of the first in front; lui 1 = 0x10000
"""
import re
import sys
from pathlib import Path

ASM = Path(__file__).resolve().parent.parent / "work" / "exe.asm"
BASE = 0x80010000
SHORT = [("addiu", "ai"), ("addu", "add"), ("subu", "sub"), ("$zero", "0"), ("$", ""), (", ", ","), ("0x800", "8")]


def load():
    lines = ASM.read_text(encoding="utf8").split("\n")
    return [re.sub(r" +", " ", x.split("  ;")[0]).strip() for x in lines if x]


def func_start(lines, i):
    """Nearest stack-frame set-up above line i: a good guess at the function's first instruction."""
    for j in range(i, max(0, i - 6000), -1):
        if re.search(r"addiu \$sp, \$sp, -", lines[j]):
            return lines[j][:8]
    return "?"


def short(ins):
    for a, b in SHORT:
        ins = ins.replace(a, b)
    return ins


def main():
    lines = load()
    if sys.argv[1] == "grep":
        pat, ctx = re.compile(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 0
        for i, x in enumerate(lines):
            if pat.search(x):
                print(f"[{func_start(lines, i)}] " + " | ".join(lines[max(0, i - ctx):i + ctx + 1]))
        return
    start = (int(sys.argv[2], 16) - BASE) // 4
    if len(sys.argv) > 3:
        end = (int(sys.argv[3], 16) - BASE) // 4
    else:
        end = next(i for i in range(start, len(lines)) if "jr $ra" in lines[i]) + 1
    for i in range(start, end + 1, 8):
        print(lines[i][3:8] + ": " + " | ".join(short(x[9:]) for x in lines[i:min(i + 8, end + 1)]))


if __name__ == "__main__":
    main()
