"""One visual-QA gate for both discs: work/qa/manifest.tsv and work/qa/verdicts, from the records of disc1/ and disc2/.

    python -X utf8 tools/qa_all.py      merges, then runs qa_gate.py check on the result; exit 1 if a sheet isn't passed

qa_gate.py knows one image a manifest, so the tour has a manifest a disc. The harness (and anyone who follows the skill)
looks for the one in work/qa/. Nothing is judged here: ids get "disc1/" or "disc2/" in front, and sheet hashes, times,
verdicts and passed pixels are copied, so a verdict too old for its sheet is too old here too. The image of the merged
manifest is build/gatekeepers_en_discs.sha1, which build.py writes: a build that changes a disc makes its sheets stale.
Run it after the reviews; tools/check_qa.py does. Never edit the merged files, they are written again each time.
"""
import os
import shutil
import sys
from pathlib import Path

from skill import SCRIPTS

sys.path.append(SCRIPTS)
import qa_gate  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SUMS = "build/gatekeepers_en_discs.sha1"


def merge(qa, sums):
    """Write qa/manifest.tsv (.build, .ok) and qa/verdicts from qa/disc1 and qa/disc2. sums: the file build.py writes."""
    built = dict(reversed(ln.split()) for ln in sums.read_text(encoding="utf-8").splitlines())
    both = qa_gate.sha1(sums)
    out = qa / "verdicts"
    shutil.rmtree(out, ignore_errors=True)
    rows, passed = [], set()
    for disc in ("disc1", "disc2"):
        manifest = str(qa / disc / "manifest.tsv")
        sheets, verdicts = qa_gate.read_manifest(manifest), qa_gate.read_verdicts(str(qa / disc / "verdicts"))
        if not sheets:
            raise ValueError(f"no sheets in {manifest}: run tools/tour.py sheets")
        now = built.get(f"gatekeepers_en_{disc}.bin")
        for i, (path, digest, changed, ran_on) in sheets.items():
            rows.append(f"{disc}/{i}\t{path}\t{digest}\t{changed!r}\t{both if ran_on == now else ran_on or 'unknown'}\n")
        passed |= qa_gate.passed_hashes(manifest, sheets, verdicts, lambda i: i in verdicts and verdicts[i][3] >= sheets[i][2])
        files = {}
        for i, (verdict, note, where, time) in verdicts.items():
            files.setdefault((Path(where.rsplit(":", 1)[0]).stem, time), []).append(f"{disc}/{i}\t{verdict}\t{note}\n")
        (out / disc).mkdir(parents=True)
        for n, ((name, time), lines) in enumerate(sorted(files.items())):
            copy = out / disc / f"{n:03d}_{name}.tsv"
            copy.write_text("".join(lines), encoding="utf-8", newline="\n")
            os.utime(copy, (time, time))
    (qa / "manifest.tsv").write_text("".join(rows), encoding="utf-8", newline="\n")
    (qa / "manifest.tsv.build").write_text(f"{both}\t{Path(os.path.relpath(sums, qa)).as_posix()}\n", encoding="utf-8", newline="\n")
    (qa / "manifest.tsv.ok").write_text("".join(f"{h}\n" for h in sorted(passed)), encoding="utf-8", newline="\n")


def main():
    qa, sums = ROOT / "work/qa", ROOT / SUMS
    if not sums.exists():
        print(f"no {SUMS}: run build.py")
        return 1
    try:
        merge(qa, sums)
    except ValueError as x:
        print(x)
        return 1
    return qa_gate.check(str(qa / "manifest.tsv"), str(qa / "verdicts"))


if __name__ == "__main__":
    sys.exit(main())
