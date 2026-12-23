"""The repo's wiring: both discs are pinned and the build and the check agree on their names."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_both_discs_are_pinned():
    rows = [l.split(None, 1) for l in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.startswith("#")]
    assert [name for _, name in rows] == [f"rom/Gate Keepers (Japan) (Disc {n}).bin" for n in (1, 2)]
    assert all(re.fullmatch(r"[0-9a-f]{40}", sha) for sha, _ in rows)


def test_boot_route_is_well_formed():
    steps = [l for l in (ROOT / "tools/routes/boot.txt").read_text(encoding="utf-8").splitlines()
             if l.strip() and not l.startswith("#")]
    assert steps and all(re.fullmatch(r"\d+ (-|[a-z0-9+]+)", s) for s in steps)
