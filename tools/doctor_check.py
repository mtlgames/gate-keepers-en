"""Phase 0 check: the skill's doctor with --guard, plus a smoke boot of each original disc.

`python -X utf8 tools/doctor_check.py`: no "$(...)" in the command, so a harness without a POSIX shell can run it.
Both boots follow tools/routes/boot.txt and must end on a drawn screen (the title menu). Exit 1 on any failure.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS

EMU = (Path(SCRIPTS) / "emu.py").as_posix()


def smoke(disc):
    return [sys.executable, "-X", "utf8", EMU, f"rom/Gate Keepers (Japan) (Disc {disc}).cue",
            "--out", f"work/qa/smoke_jp{disc}", "--route", "tools/routes/boot.txt", "--smoke"]


if __name__ == "__main__":
    # Doctor takes one smoke command (disc 1's); disc 2 boots beside it, in its own output folder.
    disc2 = subprocess.Popen(smoke(2), cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace")
    doctor = subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "doctor.py"), str(ROOT), "--guard",
                             "--smoke", " ".join(f'"{a}"' for a in smoke(1))], cwd=ROOT).returncode
    out = disc2.communicate()[0]
    print(f"{'PASS' if disc2.returncode == 0 else 'FAIL'}  disc 2 smoke")
    if disc2.returncode:
        print(out)
    sys.exit(1 if doctor or disc2.returncode else 0)
