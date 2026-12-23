"""Phase 6's check: the whole script is in English and clean, every chapter has a story-pass verdict on its present
text, and every row of the graphics survey is redrawn or kept with a reason. Exit 1 if any part fails.

    python -X utf8 tools/check_translation.py
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
STEPS = [
    ["tools/batches.py", "check"],
    [str(Path(SKILL) / "scripts/qa_gate.py"), "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"],
    ["tools/gfx.py"],
]


def run(step):
    return subprocess.run([sys.executable, "-X", "utf8", *step], cwd=ROOT, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")


def main():
    bad = 0
    with ThreadPoolExecutor(3) as pool:
        for step, r in zip(STEPS, pool.map(run, STEPS)):
            print(f"== {Path(step[0]).name}: exit {r.returncode}\n{chr(10).join(r.stdout.rstrip().splitlines()[-6:])}")
            bad |= r.returncode != 0
    print("translation: " + ("FAILED" if bad else "ok"))
    return int(bad)


if __name__ == "__main__":
    sys.exit(main())
