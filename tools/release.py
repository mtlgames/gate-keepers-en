"""Build, gate and package one release (the skill's references/pipeline.md §Release). Never publishes.

    python -X utf8 tools/release.py --version 1.0 [--force]

Phase 9's check. Stops at the first failure: build both discs; then, side by side, the tests, all of phase 7 (texts,
boxes, pictures, speech, write ranges, the discs byte by byte), all of phase 8 (tour, sheets, text coverage, both discs
booted), Japanese left on the discs; then every manifest under work/qa/ (the story pass too), docs/polish.md and
docs/bugs.md all ticked, the READMEs filled in, no debug tool in the build; one patch a disc, applied to the clean
original and compared, and audited (no original data in it); the zip: patches and README.
From the skill's assets/release.py. Changed: the slow checks run side by side; docs/bugs.md; the zip is read back.
"""
import argparse
import filecmp
import glob
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import qa_all
from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
SCRIPTS = SCRIPTS.replace("\\", "/")

GAME = "GateKeepers_EN"
PAIRS = [(f"rom/Gate Keepers (Japan) (Disc {n}).bin", f"build/gatekeepers_en_disc{n}.bin") for n in (1, 2)]
ZIP_README = "docs/release_readme.md"  # {VERSION}, {BASE} and {PATCHED} in it are filled in here
WINDOW = 256 << 20  # xdelta3 -B
MAX_CARRY_MB = 16  # what a patch may carry of its own (patchaudit.py); raising it is the owner's ruling
CHECKS = {  # side by side; each prints its own summary, shown when it is done
    "tests": ["tools/check.py"],
    "phase 7 (with boxes)": ["tools/check_insert.py"],
    "phase 8 (with smoke and text coverage)": ["tools/check_qa.py"],
    "Japanese left": ["tools/jpleft.py"],
}
WORKERS = 2  # each of them runs up to nine processes of its own; more at once needs more than 16 GB of memory


def run(cmd, **kw):
    return subprocess.run([str(c) for c in cmd], cwd=ROOT, **kw)


def quiet(cmd):
    r = run(PY + cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout


def sums(path):
    """(size, CRC32, SHA-1)"""
    crc, sha = 0, hashlib.sha1()
    with open(ROOT / path, "rb") as f:
        while chunk := f.read(1 << 24):
            crc, _ = zlib.crc32(chunk, crc), sha.update(chunk)
    return (ROOT / path).stat().st_size, f"{crc:08X}", sha.hexdigest()


def build():
    return run(PY + ["build.py"]).returncode and "build.py failed"


def checks():
    failed = []
    with ThreadPoolExecutor(WORKERS) as pool:
        for name, (code, out) in zip(CHECKS, pool.map(quiet, CHECKS.values())):
            lines = out.rstrip().splitlines()
            print(f"-- {name}: {'FAILED' if code else 'ok'}\n" + "\n".join(lines[-40:] if code else lines[-1:]), flush=True)
            failed += [name] if code else []
    return failed and ", ".join(failed)


def reviews():
    """Every manifest under work/qa/ (manifest.tsv.retired is skipped), the story pass on the script as it is now."""
    found = sorted(glob.glob(str(ROOT / "work/qa/**/manifest.tsv"), recursive=True))
    for need in ("disc1", "disc2", "story"):
        if str(ROOT / "work/qa" / need / "manifest.tsv") not in found:
            return f"no work/qa/{need}/manifest.tsv"
    for cmd in (["tools/batches.py", "chapters"],
                [f"{SCRIPTS}/qa_gate.py", "init", "work/qa/story/manifest.tsv", "work/qa/story/chapters", "--glob", "*.txt"]):
        code, out = quiet(cmd)
        if code:
            return f"{' '.join(cmd[:2])}: {out[-400:]}"
    ours = {p for _, b in PAIRS for p in ((ROOT / b).resolve(), (ROOT / b).resolve().with_suffix(".cue"))}
    ours.add((ROOT / qa_all.SUMS).resolve())  # both discs in one file: the gate for both, work/qa/manifest.tsv
    for m in map(Path, found):
        record = Path(f"{m}.build")
        if record.exists():
            named = (m.parent / record.read_text(encoding="utf-8").rstrip("\n").split("\t", 1)[-1]).resolve()
            if named not in ours:
                return f"{record.relative_to(ROOT)} names {named.name}, which is not what the release ships"
        code, out = quiet([f"{SCRIPTS}/qa_gate.py", "check", str(m), str(m.parent / "verdicts")])
        if code:
            return f"{m.relative_to(ROOT)}: {out[-600:]}"
        print(f"-- {m.relative_to(ROOT).as_posix()}: ok")


def ticked():
    for name in ("docs/polish.md", "docs/bugs.md"):
        path = ROOT / name
        if not path.exists():
            return f"no {name}"
        if left := re.findall(r"(?m)^\s*[-*]\s*\[ \].*$", path.read_text(encoding="utf-8")):
            return f"{len(left)} open in {name}, first: {left[0].strip()}"


def readme():
    sys.path.append(f"{SCRIPTS}/hooks")
    from guard_bash import PLACEHOLDER
    for name in ("README.md", ZIP_README):
        if not (ROOT / name).exists():
            return f"no {name}"
        if left := sorted(set(PLACEHOLDER.findall((ROOT / name).read_text(encoding="utf-8")))):
            return f"{name} still has {' '.join(f'<{x}>' for x in left[:8])}"


def debug_off():
    """The debug tool is a Lua script outside the discs. What a build could carry are the marker texts: "101001B the lazy"."""
    import arc
    import gktext
    import jpleft
    import ranges
    for n in (1, 2):
        image = ranges.image(ROOT / f"build/gatekeepers_en_disc{n}.bin")
        exe, main = (image[at:at + size, jpleft.DATA].tobytes()
                     for at, size in ((arc.EXE_LBA[n], arc.EXE_SECTORS), (arc.MAIN_LBA, arc.MAIN_SECTORS)))
        story = gktext.archive_file(main, arc.entries(exe, arc.MAIN_SECTORS), 35, 1)
        if marks := re.findall(rb"101[0-9A-F]{4}", story):
            return f"disc {n} holds marker texts, like {marks[0].decode()}"
        if b"So, how was your first battle?" not in story:
            return f"disc {n}: story 2 doesn't open with its first line; is this check still looking at the right file?"
    print("-- no marker texts; the debug tool (tools/debug/warp.lua) is not part of the discs")


def xdelta():
    exe = next(iter(sorted((ROOT / "tools/xdelta3").glob("xdelta3*.exe"))), None) or shutil.which("xdelta3")
    if not exe:
        sys.exit("release stopped at patch: no xdelta3 (fetch_emu.py xdelta3)")
    return str(exe)


def make_patch(orig, built, out):
    pins = {ln.split()[0].lower() for ln in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("#")}
    if sums(orig)[2] not in pins:
        return f"{orig} is not a dump rom.sha1 pins"
    # A window of 256 MB is enough, both discs keep the original's layout. The whole disc as window (-B 628 MB) with a
    # deeper search (-C) took 6.5 GB of memory and swapped; audit() is what tells whether the search missed a block.
    return run([xdelta(), "-f", "-e", "-9", "-S", "lzma", "-B", WINDOW, "-A", "-s", ROOT / orig, ROOT / built, out]
               ).returncode and "xdelta3 failed"


def reapply(orig, built, patch):
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp, "out.bin")
        if run([xdelta(), "-f", "-d", "-s", ROOT / orig, patch, out]).returncode:  # no -B: as a player's tool does it
            return "applying the patch failed"
        if not filecmp.cmp(out, ROOT / built, shallow=False):
            return "the patch applied to the clean original does not give the build"


def audit(orig, built, patch):
    return run(PY + [f"{SCRIPTS}/patchaudit.py", ROOT / orig, patch, "--built", ROOT / built, "--max-carry", MAX_CARRY_MB,
                     "--xdelta", xdelta()]).returncode and "the patch carries original data (above)"


def make_zip(patches, path, version):
    def ids(i):
        return "\n".join("- `{}`: {:,} bytes, CRC32 {}, SHA-1 {}".format(Path(p[i]).name, *sums(p[i])) for p in PAIRS)
    text = (ROOT / ZIP_README).read_text(encoding="utf-8")
    text = text.replace("{VERSION}", version).replace("{BASE}", ids(0)).replace("{PATCHED}", ids(1))
    if left := re.findall(r"\{[A-Z][A-Z0-9_]*\}", text):
        return f"{ZIP_README} has {' '.join(left)}; only {{VERSION}} {{BASE}} {{PATCHED}} are filled"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as z:  # the patches are compressed already
        for patch in patches:
            z.write(patch, patch.name)
        z.writestr("README.md", text, zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(path) as z:
        if z.testzip() or z.namelist() != [*(p.name for p in patches), "README.md"]:
            return "the zip doesn't read back"
    print(f"{path.relative_to(ROOT).as_posix()}: {path.stat().st_size:,} bytes, SHA-1 {sums(path)[2]}\n  "
          + "\n  ".join(z.namelist()))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", required=True, help="X.Y, used in the file names")
    ap.add_argument("--force", action="store_true", help="make this version's files again")
    a = ap.parse_args(argv)
    out = ROOT / "release"
    stem = f"{GAME}_v{a.version}"
    if (out / f"{stem}.zip").exists() and not a.force:
        sys.exit(f"release/{stem}.zip exists: a new --version, or --force")

    def step(name, call):
        print(f"== {name}", flush=True)
        if err := call():
            sys.exit(f"release stopped at {name}: {err}")

    for name, call in (("readme", readme), ("ticked", ticked), ("build", build), ("checks", checks), ("reviews", reviews),
                       ("debug off", debug_off)):
        step(name, call)
    out.mkdir(exist_ok=True)
    patches = []
    for n, (orig, built) in enumerate(PAIRS, 1):  # one after the other: xdelta3 needs a gigabyte or two each
        patch = out / f"{stem}_Disc{n}.xdelta"
        step(f"patch, disc {n}", lambda: make_patch(orig, built, patch))
        step(f"apply it, disc {n}", lambda: reapply(orig, built, patch))
        step(f"audit, disc {n}", lambda: audit(orig, built, patch))
        patches.append(patch)
    step("zip", lambda: make_zip(patches, out / f"{stem}.zip", a.version))


if __name__ == "__main__":
    main()
