"""Every scene of both discs from a cold boot, each with a savestate and a proof shot, and the edited saves loaded.

    python -X utf8 tools/debug/scenes.py [--build] [--resume] [--jobs 12] [--out work/states]
        --build   build/gatekeepers_en_disc1|2.cue instead of the original discs (states go to work/states/build)
        --marker  build/marker_disc1|2.cue (states go to work/states/marker)
        --resume  only the scenes that have no state newer than the image
    python -X utf8 tools/debug/scenes.py --write     # rewrite scenes_disc1.tsv and scenes_disc2.tsv from rows()

Runs the skill's `scene_states.py regen tools/debug/scenes_discN.tsv --warp tools/debug/warp.lua --sav-cases ...` for
both discs side by side; exit 0 only when both exit 0. What each scene does: SCENES in warp.lua. The TSV's flag is a
byte the game itself sets: its mode, story, battle or message number. One scene alone: see the top of warp.lua.
"""
import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(ROOT, "tools", "debug")
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import save  # noqa: E402
import viewer  # noqa: E402
from skill import SKILL  # noqa: E402

CTX = 0x801E0EC0
MODE, BATTLE, STORY = CTX + 0x1013C, CTX + 0x15076, CTX + 0x15078
MESSAGE = 0x801DF760 + 0xF  # mode 6's work area
HELP_BOX, MENU_DEPTH = 0x801744F0 + 0x606B4, 0x801744F0 + 0x5A8F4  # battle work area: 2 = open; command menus open
OPCODE = 0x801D6FE8 + 0x9BD4  # story work area: the script command running
FRAMES = 12000             # a cap: a scene ends as soon as it is reached


def rows(disc):
    """[(scene, address, value, frames)]"""
    out = []

    def add(addr, val, *names, frames=FRAMES):
        out.extend((n, addr, val, frames) for n in names)

    second = range(26, 30)  # stories and battles 26-29 are played from disc 2
    for n in range(1, 59):
        if (n in second) == (disc == 2):
            add(STORY, n, f"story_{n:02d}")
    for n in range(30):
        if (n in second) == (disc == 2):
            if 0 < n < 29:  # battle 29's card is blank in the original
                add(BATTLE, n, f"card_{n:02d}")
            if n == 29:
                add(MODE, 7, "battle_29")
            else:
                add(BATTLE, n, f"battle_{n:02d}", frames=20000 if n == 0 else FRAMES)
    add(OPCODE, 0x9D, *(f"movie_{n:02d}" for n in (range(14, 25) if disc == 2 else range(2, 14))))
    add(MODE, 1, "title", "title_adjust")
    add(MODE, 5, "option_menu", "option_movies", "option_movie_play", "option_album", "option_songs", "option_chronicle",
        "option_chronicle_play")
    if disc == 2:
        add(MODE, 5, *(f"song_{n}" for n in range(8)), "song_stop")
        add(MODE, 8, "battle_27_won")
        add(STORY, 29, *(f"epilogue_{n}" for n in range(8)), "epilogue_alone", "staff_roll")
        add(MODE, 7, "staff_roll_end", frames=36000)
        return out
    add(MODE, 3, "name_entry", "name_confirm")
    add(MODE, 2, "name_typed")
    add(MODE, 7, "save_ask", "save_files", "save_done", "save_no_card", "save_overwrite", "save_leave", "save_delete",
        "save_deleted", "load_files", "load_confirm")
    add(STORY, 2, "save_next", "load_done")
    add(STORY, 4, "story_menu", "story_menu_places", "story_menu_moved")
    add(MODE, 5, "option_locked", "option_disc")
    for n in range(1, 13):
        add(MESSAGE, n, f"message_{n:02d}")
    add(MODE, 5, *(f"album_{n}{s}" for n in range(9) for s in ("", "_first", "_extra", "_last")))
    add(BATTLE, 1, *("battle_" + s for s in (
        "turn_menu", "objective", "members", "phase_end", "enemy_phase", "attack", "attack_units", "technique", "start", "won", "lost")))
    add(BATTLE, 14, *("battle_" + s for s in ("sortie", "robo_partner", "robo", "robo_status", "robo_status_2")))
    add(MENU_DEPTH, 1, "battle_unit_menu")
    add(MENU_DEPTH, 2, "battle_action_menu", "battle_items")
    add(MENU_DEPTH, 3, "battle_gate_open")
    add(HELP_BOX, 2, *("battle_" + s for s in (
        "unit_menu_help", "action_help", "gate_open_help", "turn_help", "items_help", "robo_help", "robo_return")))
    for i in (*range(10), *range(11, 17)):  # 0-8 the members, 9 and up their Gate Robos; two of those know fewer
        add(HELP_BOX, 2, *(f"gate_{i:02d}_{r}" for r in range(1, {12: 4, 13: 5}.get(i, 7))))
        if i < 9:
            add(BATTLE, 1, f"status_{i:02d}", f"status_{i:02d}_2")
    return out


def tsv(disc):
    return os.path.join(HERE, f"scenes_disc{disc}.tsv")


def write():
    for disc in (1, 2):
        with open(tsv(disc), "w", encoding="utf-8", newline="\n") as f:
            f.write("# scene\taddress=value the game sets (hex)\tframes at most. Written by scenes.py --write\n")
            f.writelines(f"{n}\t{a:08X}={v:02X}\t{fr}\n" for n, a, v, fr in rows(disc))


def load_route():
    """Title > LOAD (the cursor stands there when the card has a save) > first file > Yes, then the story opens."""
    steps = [ln.strip() for ln in open(os.path.join(ROOT, "tools", "routes", "boot.txt"), encoding="utf-8")]
    return ";".join([s for s in steps if s and s[0] != "#"]
                    + ["6 circle", "600 -", "6 circle", "200 -", "6 up", "60 -", "6 circle", "1200 -"])


def regen(disc, a):
    rom = viewer.IMAGES[a.build].format(disc)
    out = os.path.join(a.out or os.path.join(ROOT, "work", "states", a.build or "original"), f"disc{disc}")
    os.makedirs(out, exist_ok=True)
    cmd = [sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "scene_states.py"), "regen", tsv(disc),
           "--rom", os.path.join(ROOT, rom), "--warp", os.path.join(HERE, "warp.lua"), "--out", out,
           "--jobs", str(max(1, a.jobs * (3 if disc == 1 else 1) // 4)),  # disc 1 has five times the scenes
           "--sav-cases", os.path.join(save.SAVES, f"disc{disc}_*.mcd"), "--sav-route", load_route(),
           "--sav-flag", f"{MODE:08X}=8"] + (["--resume"] if a.resume else [])
    for v in a.var:
        cmd += ["--var", v]
    log = open(os.path.join(out, "regen.log"), "w", encoding="utf-8")
    return subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT), log.name


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build", action="store_const", const="build")
    ap.add_argument("--marker", action="store_const", const="marker", dest="build")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--viewer", action="store_true", help="then every text through the string viewer (phase 2's check)")
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--out")
    ap.add_argument("--var", action="append", default=[], help="an option for warp.lua, e.g. HEAP=1 (not with --viewer)")
    a = ap.parse_args()
    if a.write:
        write()
        return 0
    save.cases()
    runs = [regen(d, a) for d in (1, 2)]
    bad = 0
    for disc, (p, log) in enumerate(runs, 1):
        bad |= p.wait()
        tail = [ln for ln in open(log, encoding="utf-8", errors="replace") if not ln.startswith("[")]
        print(f"disc {disc}: " + "".join(tail).strip(), flush=True)
    if a.viewer:
        bad |= subprocess.call([sys.executable, "-X", "utf8", os.path.join(HERE, "viewer.py"), "all",
                                "--jobs", str(a.jobs)] + ([f"--{a.build}"] if a.build else []))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
