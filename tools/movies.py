"""Contact sheets of the STR movies (one frame every STEP seconds), six at a time: work/movies/MOxx.png + durations.

    python -X utf8 tools/movies.py [--step 3] [MO00 MO21 ...]
Needs ffmpeg. Movies the two discs share are done once.
"""
import argparse
import math
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from skill import SKILL

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "work/movies"


def one(path, step):
    raw = OUT / (path.stem + ".2352")
    try:
        subprocess.run([sys.executable, "-X", "utf8", str(pathlib.Path(SKILL) / "scripts/str2352.py"), str(path), str(raw)],
                       check=True, capture_output=True)
        p = subprocess.run(["ffprobe", "-v", "error", "-f", "psxstr", "-show_entries",
                            "stream=codec_type,width,height,duration,r_frame_rate", "-of", "csv=p=0", str(raw)],
                           capture_output=True, text=True)
        # 150 sectors a second at double speed
        secs = path.stat().st_size / 2336 / 150
        n = max(1, math.ceil(secs / step))
        cols = 6
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "psxstr", "-i", str(raw), "-an", "-vf",
                        f"fps=1/{step},scale=240:-1,tile={cols}x{math.ceil(n / cols)}", "-frames:v", "1",
                        str(OUT / (path.stem + ".png"))], check=True, capture_output=True)
        return f"{path.stem} {secs:5.0f} s  {' | '.join(p.stdout.split())}"
    except subprocess.CalledProcessError as e:
        return f"{path.stem} FAILED {e.stderr[-300:]}"
    finally:
        raw.unlink(missing_ok=True)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("names", nargs="*")
    a.add_argument("--step", type=float, default=3)
    a = a.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    seen = {}
    for d in (1, 2):
        for p in sorted((ROOT / f"work/disc{d}/tree").glob("MO*.STR")):
            if not a.names or p.stem in a.names:
                seen.setdefault(p.stem, p)
    with ThreadPoolExecutor(6) as ex:
        for line in ex.map(lambda p: one(p, a.step), seen.values()):
            print(line, flush=True)


if __name__ == "__main__":
    main()
