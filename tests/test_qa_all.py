"""tools/qa_all.py: the one gate for both discs passes only what the gate of each disc passes."""
import os
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import qa_all  # noqa: E402
from qa_all import qa_gate  # noqa: E402


@pytest.fixture
def qa(tmp_path):
    """Two discs with a sheet of the same name each, both passed."""
    folder = tmp_path / "work/qa"
    (tmp_path / "build").mkdir()
    for n in (1, 2):
        image = tmp_path / f"build/gatekeepers_en_disc{n}.bin"
        image.write_bytes(b"disc %d" % n)
        (folder / f"disc{n}/tour").mkdir(parents=True)
        (folder / f"disc{n}/tour/title.png").write_bytes(b"sheet %d" % n)
        qa_gate.init(str(folder / f"disc{n}/manifest.tsv"), [str(folder / f"disc{n}/tour")], "*.png", str(image))
        verdict(folder, n, "ok", 0)
    sums(tmp_path)
    return folder


def sums(top):
    images = sorted((top / "build").glob("*.bin"))
    (top / "build/both.sha1").write_text("".join(f"{qa_gate.sha1(p)} {p.name}\n" for p in images), encoding="utf-8")


def verdict(folder, n, word, ahead):
    out = folder / f"disc{n}/verdicts/{word}.tsv"
    out.parent.mkdir(exist_ok=True)
    out.write_text(f"title\t{word}\tnote\n", encoding="utf-8")
    os.utime(out, (time.time() + ahead,) * 2)


def gate(folder):
    qa_all.merge(folder, folder.parents[1] / "build/both.sha1")
    return qa_gate.check(str(folder / "manifest.tsv"), str(folder / "verdicts"))


def test_both_discs_passed(qa):
    assert gate(qa) == 0 and gate(qa) == 0
    assert sorted(qa_gate.read_manifest(str(qa / "manifest.tsv"))) == ["disc1/title", "disc2/title"]


def test_an_issue_on_one_disc_fails(qa):
    verdict(qa, 2, "issue", 10)
    assert gate(qa) == 1


def test_a_verdict_older_than_its_sheet_fails(qa):
    (qa / "disc1/tour/title.png").write_bytes(b"drawn again")
    assert gate(qa) == 1
    time.sleep(0.05)
    qa_gate.init(str(qa / "disc1/manifest.tsv"), [str(qa / "disc1/tour")], "*.png")
    assert gate(qa) == 1


def test_a_new_build_makes_the_sheets_stale(qa):
    assert gate(qa) == 0
    top = qa.parents[1]
    (top / "build/gatekeepers_en_disc2.bin").write_bytes(b"changed")
    sums(top)
    assert qa_gate.check(str(qa / "manifest.tsv"), str(qa / "verdicts")) == 1  # before the next merge
    assert gate(qa) == 1  # and after it


def test_no_sheets_is_an_error(qa):
    (qa / "disc2/manifest.tsv").unlink()
    with pytest.raises(ValueError):
        gate(qa)
