"""Phase 8's check: the discs in build/ were played, looked at and passed. Exit 1 if any part fails.

    python -X utf8 tools/check_qa.py

tour      every run of tools/tour.py is of this build (run `tour.py run`, then `tour.py sheets`)
built     the discs are what the source gives now
sheets    every sheet of both discs has a reviewer's verdict (qa_gate.py), a disc at a time and then in the one gate
          work/qa/manifest.tsv + work/qa/verdicts, which qa_all.py makes from the two
coverage  every text of script/ was found in a picture (textcover.py), or docs/text_unshown.tsv says why not
messages  every line of the message boxes, pixel by pixel; the date box through every scene
centred   docs/centred.tsv: boxes whose text stands in the middle, measured (inkbox.py)
smoke     both discs boot
The parts run side by side; each prints its last lines.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(SKILL) / "scripts"


def run(*step):
    r = subprocess.run([sys.executable, "-X", "utf8", *map(str, step)], cwd=ROOT, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout


def centred():
    bad, count = [], 0
    for ln in (ROOT / "docs/centred.tsv").read_text(encoding="utf-8").splitlines():
        if not ln or ln[0] == "#":
            continue
        shot, rect, tol, more, _ = ln.split("\t")
        code, out = run(SCRIPTS / "inkbox.py", f"work/qa/run/{shot}", rect, "--tol", tol, *more.split())
        count += 1
        bad += [f"{shot} {rect}: {out.strip()[-160:]}"] if code else []
    return int(bool(bad)), "\n".join([*bad, f"centred: {count - len(bad)} of {count} boxes"])


def sheets():
    """One after the other: qa_all.py reads the records the first two write."""
    done = [run(SCRIPTS / "qa_gate.py", "check", "work/qa/disc1/manifest.tsv", "work/qa/disc1/verdicts", "--polish", "docs/polish.md"),
            run(SCRIPTS / "qa_gate.py", "check", "work/qa/disc2/manifest.tsv", "work/qa/disc2/verdicts"),
            run("tools/qa_all.py")]
    return int(any(code for code, _ in done)), "\n".join(ln for _, out in done for ln in out.rstrip().splitlines()[-2:])


def smoke(disc):
    return run(SCRIPTS / "emu.py", f"build/gatekeepers_en_disc{disc}.cue", "--out", f"work/qa/smoke{disc}", "--route",
               "tools/routes/boot.txt", "--smoke")


PARTS = {
    "tour": lambda: run("tools/tour.py", "check"),
    "built": lambda: run("tools/built.py"),
    "sheets": sheets,
    "coverage": lambda: run(SCRIPTS / "textcover.py", "work/qa/cover", "build/strings.tsv", "--waive", "docs/text_unshown.tsv"),
    "messages": lambda: run("tools/debug/boxpixels.py", "--build"),
    "date box": lambda: run("tools/debug/datebox.py"),
    "centred": centred,
    "smoke, disc 1": lambda: smoke(1),
    "smoke, disc 2": lambda: smoke(2),
}


def main():
    failed = []
    with ThreadPoolExecutor(5) as ex:
        for name, (code, out) in zip(PARTS, ex.map(lambda f: f(), PARTS.values())):
            print(f"== {name}: {'FAILED' if code else 'ok'}\n" + "\n".join(out.rstrip().splitlines()[-6:]))
            failed += [name] if code else []
    print("qa: " + (f"FAILED ({', '.join(failed)})" if failed else "ok"))
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
