"""The one-command check (the pre-commit hook runs it): dump hashes, tests, then the script lint once tools/batches.py exists.

The steps run side by side, one per test file: a test file must not write where another one reads or writes.
Exit 1 if any step fails. A clone without the dumps skips the hash step; a wrong dump still fails.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(step):
    return subprocess.run([sys.executable, "-X", "utf8", *step], cwd=ROOT, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")


def main():
    steps = [["-m", "pytest", "-q", p.relative_to(ROOT).as_posix()] for p in sorted((ROOT / "tests").glob("test_*.py"))]
    if not steps:
        sys.exit("check: no tests found")
    if any((ROOT / "rom").glob("*.bin")):
        steps.insert(0, ["tools/check_rom.py"])
    else:
        print("no dumps in rom/: hash check skipped")
    if (ROOT / "tools/batches.py").exists():
        steps.append(["tools/batches.py", "check"])
    if (ROOT / "work/disc1/tree").is_dir():
        steps.append(["tools/gfx.py"])
    failed = []
    with ThreadPoolExecutor(6) as pool:
        for step, r in zip(steps, pool.map(run, steps)):
            print(f"== {' '.join(step)}\n{r.stdout.rstrip()}", flush=True)
            if r.returncode:
                failed.append(" ".join(step))
    print("check: " + (f"FAILED ({'; '.join(failed)})" if failed else "ok"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
