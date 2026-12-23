"""Phase 7's check, on the discs in build/: everything written, drawn or spoken is in English and in the build, and the
story verdicts are about the script as it is now. Exit 1 if any part fails.

    python -X utf8 tools/check_insert.py

lint, story, boxes and pictures read the source; `built` proves that the discs are made from that source, byte by byte.
The parts run side by side; each prints its last lines.
"""
import filecmp
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "work/qa/story"


def run(*step):
    r = subprocess.run([sys.executable, "-X", "utf8", *step], cwd=ROOT, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout


def lint():
    return run("tools/batches.py", "lint")


def story():
    """The gate hashes the exported chapters, so an edited script passes until they are exported again: compare first."""
    with tempfile.TemporaryDirectory() as t:
        code, out = run("tools/batches.py", "chapters", "--out", t)
        new, old = ({p.name for p in Path(x).glob("*.txt")} for x in (t, STORY / "chapters"))
        stale = sorted((new ^ old) | set(filecmp.cmpfiles(t, STORY / "chapters", new & old, shallow=False)[1]))
    if code or stale:
        return 1, f"{out}chapters changed since the story pass (batches.py chapters, then review them again): {stale}"
    return run(str(Path(SKILL) / "scripts/qa_gate.py"), "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts")


def boxes():
    return run("tools/boxcheck.py")


def pictures():
    return run("tools/gfx.py")


def speech():
    return run("tools/subs.py", "--built")


def titles():
    """The text burned into the movies (tools/movietext.py), on the built discs."""
    import movietext
    import subs
    bad = []
    for movie, entries in movietext.TITLES.items():
        spans = {f"{movie} {e[6][0][3]!r}": range(e[0] + e[2] + 1, e[1] - e[3]) for e in entries}
        if movie in movietext.LOGO:
            first, last = movietext.LOGO[movie]
            spans[f"{movie} logo"] = range(first + 15, last - 15)
        bad += subs.untouched(movie, spans)
    return int(bool(bad)), "\n".join([*bad, f"movie titles: {len(bad)} not in the build" if bad else "movie titles: ok"])


def built():
    """The discs hold exactly what the source gives now: the parts above that read only the source count for them too."""
    return run("tools/built.py")


def polish():
    left = [x for x in (ROOT / "docs/polish.md").read_text(encoding="utf-8").splitlines() if x.startswith("- [ ]")]
    return int(bool(left)), "\n".join(left) or "polish: all ticked"


def ranges():
    """Writes outside the ranges the patch may touch (docs/ranges.tsv)."""
    return run("tools/ranges.py")


def main():
    parts = [lint, story, boxes, pictures, speech, titles, built, ranges, polish]
    failed = []
    with ThreadPoolExecutor(len(parts)) as pool:
        for part, (code, out) in zip(parts, pool.map(lambda f: f(), parts)):
            print(f"== {part.__name__}: {'FAILED' if code else 'ok'}\n" + "\n".join(out.rstrip().splitlines()[-6:]))
            failed += [part.__name__] if code else []
    print("insert: " + (f"FAILED ({', '.join(failed)})" if failed else "ok"))
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
