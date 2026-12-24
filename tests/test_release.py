"""The release script's own parts that need no discs, and the search for Japanese left in a build (tools/jpleft.py)."""
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import jpleft  # noqa: E402
import release  # noqa: E402

KNOWN = {c.encode("cp932") for c in "作戦目的敵を倒せあいうえお"}


def test_only_quoted_text_of_a_battle_file_counts():
    raw = '作戦 "倒せ" 目的\r\n'.encode("cp932")
    old = raw
    assert [s for _, s in jpleft.runs(raw, old, KNOWN, True)] == ["作戦", "倒せ", "目的"]
    assert [s for _, s in jpleft.runs(jpleft.quoted(raw), old, KNOWN, True)] == ["倒せ"]


def test_text_the_original_does_not_hold_is_not_left_over():
    assert not jpleft.runs("敵を倒せ".encode("cp932"), b"", KNOWN, True)


def test_data_needs_a_longer_run_than_text():
    raw = "敵を倒せ".encode("cp932")
    assert jpleft.runs(raw, raw, KNOWN, True) and not jpleft.runs(raw, raw, KNOWN, False)


def test_open_bug_stops_a_release(tmp_path, monkeypatch):
    monkeypatch.setattr(release, "ROOT", tmp_path)
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/polish.md").write_text("- [x] done\n", encoding="utf-8")
    assert "no docs/bugs.md" in release.ticked()
    (tmp_path / "docs/bugs.md").write_text("- [x] a\n- [ ] step 0012 - text\n", encoding="utf-8")
    assert "step 0012" in release.ticked()
    (tmp_path / "docs/bugs.md").write_text("- [x] a\n", encoding="utf-8")
    assert release.ticked() is None


def test_zip_holds_patches_and_filled_readme(tmp_path, monkeypatch):
    monkeypatch.setattr(release, "ROOT", tmp_path)
    monkeypatch.setattr(release, "PAIRS", [("a.bin", "b.bin")])
    monkeypatch.setattr(release, "ZIP_README", "r.md")
    for name in ("a.bin", "b.bin", "p.xdelta"):
        (tmp_path / name).write_bytes(name.encode())
    (tmp_path / "r.md").write_text("v{VERSION}\n{BASE}\n{PATCHED}", encoding="utf-8")
    assert release.make_zip([tmp_path / "p.xdelta"], tmp_path / "z.zip", "1.0") is None
    with zipfile.ZipFile(tmp_path / "z.zip") as z:
        assert z.namelist() == ["p.xdelta", "README.md"]
        text = z.read("README.md").decode()
    assert text.startswith("v1.0\n- `a.bin`: 5 bytes, CRC32 ") and "`b.bin`" in text
    (tmp_path / "r.md").write_text("{OTHER}", encoding="utf-8")
    assert "{OTHER}" in release.make_zip([tmp_path / "p.xdelta"], tmp_path / "z.zip", "1.0")


@pytest.mark.parametrize("name", ["README.md", "docs/release_readme.md"])
def test_readmes_are_filled_in(name):
    assert (ROOT / name).exists() and release.readme() is None
