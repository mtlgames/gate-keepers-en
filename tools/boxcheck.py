"""The width gate: every text group has a measured box with a shot, and what is inserted keeps to it.

    python -X utf8 tools/boxcheck.py            # the lint: a few seconds, needs the dumps in rom/ and the shots
    python -X utf8 tools/boxcheck.py --boot     # and build both marker discs, boot them, compare messages with the font
    python -X utf8 tools/boxcheck.py --shots    # take the shots again from the marker tour and the viewer
    python -X utf8 tools/boxcheck.py --text     # print the group limits as insert.py has them

docs/boxes.tsv holds the boxes. Its groups are the `kind` of script/, its line_max is the narrowest line of the group in
pixels as insert.limit() enforces it. The lint fails when a group has no row or no shot, when the two limits differ, or
when any text, English or marker, does not fit (insert.edits). --boot is the check of phase 5: the marker discs start,
and story_05 (with the message that shows the whole font), story_22 (choices, and long enough that letter cells are
replaced) and battle_01 show every line as the font draws it; the date box stays the same all through.
"""
import argparse
import collections
import re
import shutil
import subprocess
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import insert  # noqa: E402
import viewer  # noqa: E402
from skill import SKILL  # noqa: E402

BOXES, TEXT = ROOT / "docs" / "boxes.tsv", ROOT / "work" / "boxes_text.tsv"
SCENES = "story_05,story_22,battle_01"


def groups():
    """{kind: [entry]}"""
    out = collections.defaultdict(list)
    for rows in insert.script().values():
        for e in rows:
            out[e["kind"]].append(e)
    return out


def limits():
    """{kind: {pixels of a line: how many entries}}"""
    return {k: collections.Counter(insert.limit(e) for e in rows) for k, rows in groups().items()}


def table():
    """The rows of docs/boxes.tsv: [group, wrap, line_max, shot, note]."""
    rows = [ln.split("\t") for ln in BOXES.read_text(encoding="utf-8").splitlines() if ln and ln[0] != "#"]
    for r in rows:
        if len(r) != 5:
            sys.exit(f"docs/boxes.tsv: {len(r)} columns, not 5: {r}")
    return [r for r in rows if r[0] != "group"]


def shots():
    """Copy each box's shot from where its note says; the title on the memory card has no screen, so read it back."""
    missing, moved = [], viewer.moved_ids("marker")
    for group, _, _, shot, note in table():
        source = re.sub(r"(?<=/t_)\w{7}", lambda m: moved.get(m[0], m[0]), note.split(":")[0])  # the notes have script ids
        found = list((ROOT / "work/qa").glob(source + ("" if source.endswith("*") else ".png"))) if "/" in source else \
            [p for n in (1, 2) if (p := ROOT / f"work/states/marker/disc{n}/{source}.png").exists()][:1]
        if len(found) != 1:
            missing.append(f"{group}: {len(found)} shots for {source}")
            continue
        (ROOT / shot).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(found[0], ROOT / shot)
    card = (ROOT / "work/states/marker/disc1/_run/save_done/memcard1.mcd").read_bytes()
    title = card[0x2004:0x2044].split(b"\0")[0].decode("cp932")
    titles = {e["id"]: e["en"] for e in groups()[insert.TITLE] if e["en"]}
    want = [titles["80016130"] + titles[x] for x in ("80016144", "80016294")]
    if not any(unicodedata.normalize("NFKC", title).startswith(w) for w in want):
        missing.append(f"save title: the card says {title!r}")
    print("\n".join(missing) or f"{len(table())} shots; on the card: {title}")
    return not missing


def lint():
    problems = []
    measured = {r[0]: r[2] for r in table()}
    for kind, sizes in limits().items():
        if kind in measured and measured[kind] != str(min(sizes)):
            problems.append(f"{kind}: docs/boxes.tsv says {measured[kind]}, insert.py allows {min(sizes)}")
    for name in sorted(set(measured) - set(groups())):
        problems.append(f"{name}: a box without texts")
    TEXT.parent.mkdir(exist_ok=True)
    with TEXT.open("w", encoding="utf-8", newline="\n") as f:
        for kind, entries in groups().items():
            for e in entries:
                cells = (e["jp"], e.get("en", ""))
                f.write("\t".join([e["id"], kind, *(c.replace("[nl]", "\\n").replace("[opt]", "\\n") for c in cells)]) + "\n")
    for marker in (False, True):
        _, _, left = insert.edits(marker)
        problems += [f"{'marker' if marker else 'English'}: {p}" for p in left]
    return problems


def run(*args):
    r = subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    print(f"== {Path(args[0]).name} {' '.join(map(str, args[1:]))}\n{r.stdout.rstrip()[-1500:]}", flush=True)
    return r.returncode == 0


def boot():
    """The marker discs of the source as it is now start and draw what the font says."""
    if not run("build.py", "--marker"):
        return False
    smoke = [(SKILL + "/scripts/emu.py", f"build/marker_disc{n}.cue", "--out", f"work/qa/marker_smoke{n}", "--route",
              "tools/routes/boot.txt", "--smoke") for n in (1, 2)]
    show = ("tools/debug/viewer.py", "all", "--marker", "--shots", "--only", SCENES)
    with ThreadPoolExecutor(3) as pool:
        good = all(list(pool.map(lambda a: run(*a), [*smoke, show])))
    pixels = run("tools/debug/boxpixels.py", "--marker", "--only", SCENES)
    return run("tools/debug/datebox.py", "--only", SCENES) and good and pixels


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--boot", action="store_true")
    ap.add_argument("--text", action="store_true")
    ap.add_argument("--shots", action="store_true")
    a = ap.parse_args()
    if a.shots:
        return 0 if shots() else 1
    if a.text:
        for kind, sizes in sorted(limits().items()):
            print(f"{kind}\t{' '.join(f'{px} px ({n})' for px, n in sorted(sizes.items()))}")
        return 0
    problems = lint()
    print("\n".join(problems) or "limits: every text fits, docs/boxes.tsv agrees with insert.py")
    good = run(SKILL + "/scripts/boxes.py", TEXT, BOXES) and not problems
    if good and a.boot:
        good = boot()
    print("boxcheck: " + ("ok" if good else "FAILED"))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
