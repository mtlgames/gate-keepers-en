"""Reviews of the translation by the review agent of docs/decisions.md (D8), several at a time.

    python -X utf8 tools/review.py batch b016+b017 b018+b019+b020    # work/review/<names>.txt -> work/review/<names>.md
    python -X utf8 tools/review.py story 01_menus 05_tokyo ...       # work/qa/story/chapters/<name>.txt -> reports/<name>.md
    --jobs 4   --again (also those that have a report newer than their pairs file)
    python -X utf8 tools/review.py fixes b016+b017 --skip 10A48A2    # the reports' suggested lines -> fix_<name>.tsv
"""
import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parent.parent
AGENT = "claude:claude-opus-5-6:high"
PROMPT = """You are a read-only reviewer in the repo {root}. Read docs/{brief} and follow it exactly for this file:
{source}
Read long files in parts (Read with offset and limit); a whole read may come back cut. Your final message is the report
of the brief and nothing else, starting with "### Issues"."""


def review(job):
    brief, source, report = job
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), AGENT, "--out", str(report)],
                       input=PROMPT.format(root=ROOT.as_posix(), brief=brief, source=source.relative_to(ROOT).as_posix()),
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    ok = r.returncode == 0 and report.exists() and "### Assessment" in report.read_text(encoding="utf-8")
    return report, ok, "" if ok else (r.stderr or r.stdout)[-300:]


def fixes(names, skip):
    """The full replacement lines of the reports, as a file for `batches.py fix`. Read the reports first: what you
    don't want goes in --skip."""
    for name in names:
        report = next(p for p in (ROOT / f"work/review/{name}.md", ROOT / f"work/qa/story/reports/{name}.md") if p.exists())
        rows = {}
        for line in report.read_text(encoding="utf-8").splitlines():
            line = re.sub(r"^[-*] ", "", line)
            m = (re.match(r"[`*]*([0-9A-F]{6,9}|(?:MO|A9-)[0-9A-F]+-\d+)\b.*[Ss]uggested(?: EN)?:? ?(.*)$", line)
                 or re.match(r"[`*]*([0-9A-F]{6,9}|(?:MO|A9-)[0-9A-F]+-\d+)\b.* - \"(.*)\"$", line))
            if not m:
                if re.match(r"[`*]*(?:[0-9A-F]{6,9}|(?:MO|A9-)[0-9A-F]+-\d+)\b", line):
                    print("no suggestion read:", line[:150])
                continue
            i, text = m[1], re.sub(r" \((?:keep|with) [^)]*\)$", "", m[2].strip()).strip("`").strip()
            if i in skip or not text or re.match(r"[Nn]o change", text):
                print("skipped", line[:150])
            else:
                rows[i] = text
        out = report.with_name(f"fix_{name}.tsv")
        out.write_text("".join(f"{i}\t{t}\n" for i, t in rows.items()), encoding="utf-8", newline="\n")
        print(f"{out.relative_to(ROOT).as_posix()}: {len(rows)} lines")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=("batch", "story", "fixes"))
    ap.add_argument("names", nargs="+")
    ap.add_argument("--skip", default="", help="fixes: ids to leave out, with commas")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--again", action="store_true")
    a = ap.parse_args()
    if a.kind == "fixes":
        return fixes(a.names, a.skip.split(","))
    jobs = []
    for name in a.names:
        if a.kind == "batch":
            source = ROOT / f"work/review/{name}.txt"
            subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "pairs", *name.split("+"), "--out",
                            source.relative_to(ROOT).as_posix()], cwd=ROOT, check=True, capture_output=True)
            job = "reviewer-brief.md", source, source.with_suffix(".md")
        else:
            source = ROOT / f"work/qa/story/chapters/{name}.txt"
            job = "story-reviewer-brief.md", source, ROOT / f"work/qa/story/reports/{name}.md"
        job[2].parent.mkdir(parents=True, exist_ok=True)
        if a.again or a.kind == "batch" or not job[2].exists() or job[2].stat().st_mtime < source.stat().st_mtime:
            jobs.append(job)
    bad = 0
    with ThreadPoolExecutor(a.jobs) as pool:
        for report, ok, why in pool.map(review, jobs):
            bad += not ok
            text = report.read_text(encoding="utf-8") if report.exists() else ""
            print(f"{report.relative_to(ROOT).as_posix()}: {'FAILED ' + why if not ok else text.split('### Assessment')[-1].strip()[:160]}",
                  flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
