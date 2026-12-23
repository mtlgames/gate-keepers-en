"""The one-command check (the pre-commit hook runs it): dump hashes, tests, then the script lint once script/ has text.

Exit 1 if any step fails. A clone without the dumps skips the hash step; a wrong dump still fails.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    steps = [[sys.executable, "-X", "utf8", "-m", "pytest", "-q", "tests"]]
    if any((ROOT / "rom").glob("*.bin")):
        steps.insert(0, [sys.executable, "-X", "utf8", "tools/check_rom.py"])
    else:
        print("no dumps in rom/: hash check skipped")
    if any((ROOT / "script").glob("*.tsv")):
        steps.append([sys.executable, "-X", "utf8", "tools/batches.py", "check"])
    failed = [" ".join(s[3:]) for s in steps if subprocess.run(s, cwd=ROOT).returncode]
    print("check: " + (f"FAILED ({'; '.join(failed)})" if failed else "ok"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
