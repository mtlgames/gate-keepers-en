"""Start points for agent playtests: a save our build wrote, edited to the story of a chapter, loaded through the title
menu of the build, and the savestate behind it.

    python -X utf8 tools/debug/playstart.py 4 14 26        # story numbers -> work/playtest/start/s04.sstate, .mcd, .png

Then: play.py SESSION --rom build/gatekeepers_en_disc<N>.cue --sav work/playtest/start/s04.mcd --state work/playtest/start/s04.sstate
      --bios tools/bios/scph5500.bin --script tools/debug/cheat.lua --var GOD=1 --var WEAK=1
Story N follows battle N - 1 and leads to the next battle (docs/synopsis.md). From story 26 on: disc 2. The party holds
who has joined by then, at a level that fits.
"""
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import save
import scenes
from skill import SKILL

ROOT = Path(__file__).resolve().parents[2]
START = ROOT / "work/playtest/start"
JOINED = ((2, "01"), (3, "01234"), (6, "0123456"), (9, "01234568"), (11, "012345678"))  # from this story on


def make(story, card):
    name, disc = f"s{story:02d}", 2 if story >= 26 else 1
    members = {int(c) for c in [who for first, who in JOINED if first <= story][-1]}
    (START / f"{name}.mcd").write_bytes(save.edit(card, story=story, level=2 + 2 * story, affection=60, members=members))
    out = START / name
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"),
                        str(ROOT / f"build/gatekeepers_en_disc{disc}.cue"), "--out", str(out), "--sav", str(START / f"{name}.mcd"),
                        "--route-str", scenes.load_route(), "--state-out", str(START / f"{name}.sstate")],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    last = out / "final.png"
    if last.exists():
        shutil.copy(last, START / f"{name}.png")
    return f"{name}: disc {disc}, emu.py exit {r.returncode}"


def main(args):
    START.mkdir(parents=True, exist_ok=True)
    card = save.base(build=True)
    with ThreadPoolExecutor(3) as pool:
        for line in pool.map(lambda s: make(s, card), sorted({max(int(a), 2) for a in args})):
            print(line)


if __name__ == "__main__":
    main(sys.argv[1:])
