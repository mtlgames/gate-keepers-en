"""Find the instructions that give text sprites their size, in the running game.

    python -X utf8 tools/debug/sizes.py CUE [SCENE ...]

Pass 1 boots each scene and dumps RAM: every sprite with a font palette (7F7C-7F7F), grouped by size and address.
Pass 2 boots it again with write traps on one sprite of each group and logs the code that stored its width.
Prints "<pc> <scene> <width>x<height> <sprites> <first sprite>" and a summary by instruction.
"""
import collections
import os
import re
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from skill import SKILL  # noqa: E402

HERE = os.path.join(ROOT, "tools", "debug")
OUT = os.path.join(ROOT, "work", "qa", "sizes")
SCENES = ["story_05", "story_03", "battle_items", "battle_technique", "battle_turn_help", "battle_sortie", "battle_phase_end",
          "battle_objective", "battle_robo_status_2", "status_00_2", "battle_members", "name_entry", "name_confirm",
          "save_files", "load_confirm", "option_movies", "option_songs", "option_chronicle", "option_album", "save_ask",
          "battle_won", "battle_gate_open_help", "gate_00_1", "message_07"]


def emu(cue, scene, tag, *extra):
    out = os.path.join(OUT, scene + tag)
    args = [sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "emu.py"), cue, "--out", out,
            "--var", f"SCENE='{scene}'", "--var", "STOP=1", "--frames", "9000", "--timeout", "100", *extra,
            "--script", os.path.join(HERE, "warp.lua")]
    subprocess.run(args, capture_output=True)
    return out


def sprites(ram):
    """{address: (width, height)} of the sprites drawn with the font's palettes."""
    out = {}
    for p in range(0x7F7C, 0x7F80):
        at = ram.find(struct.pack("<H", p))
        while at >= 0:
            s = at - 14
            if s >= 0 and s % 4 == 0 and ram[s + 3] == 4 and ram[s + 7] & 0xFC == 0x64:
                out[s] = struct.unpack_from("<HH", ram, s + 16)
            at = ram.find(struct.pack("<H", p), at + 1)
    return out


def groups(found):
    """[(first address, size, count)]: runs of sprites of one size, at most 400 bytes apart."""
    out = []
    for a in sorted(found):
        if out and found[a] == out[-1][1] and a - out[-1][3] <= 400:
            out[-1][2] += 1
            out[-1][3] = a
        else:
            out.append([a, found[a], 1, a])
    return out


def one(cue, scene):
    path = os.path.join(emu(cue, scene, "", "--var", "DUMP=1"), "ram.bin")
    if not os.path.exists(path):
        return [(scene, "no dump", "", 0, 0)]
    found = groups(sprites(open(path, "rb").read()))
    traps = " ".join(f"{0x80000000 + a:X}" for a, *_ in found)
    out = emu(cue, scene, "_trap", "--debugger", "--var", f"TRAPS='{traps}'", "--script", os.path.join(HERE, "sizes.lua"))
    log = open(os.path.join(out, "log.txt"), encoding="utf-8", errors="replace").read()
    rows = []
    for a, size, n, _ in found:
        pcs = [p for p in re.findall(rf"SIZE {0x80000000 + a:X} (\w+)", log)]
        rows.append((scene, " ".join(sorted(set(pcs))) or "not seen", "%dx%d" % size, n, a))
    return rows


def main():
    cue, scenes = sys.argv[1], sys.argv[2:] or SCENES
    with ThreadPoolExecutor(12) as ex:
        rows = [r for rs in ex.map(lambda s: one(cue, s), scenes) for r in rs]
    by = collections.defaultdict(list)
    for scene, pc, size, n, a in rows:
        by[pc, size].append(f"{scene}:{n}@{a:X}")
    for (pc, size), where in sorted(by.items()):
        print(pc, size, len(where), " ".join(where[:4]))


if __name__ == "__main__":
    main()
