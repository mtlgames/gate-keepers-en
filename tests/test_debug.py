"""The debug tool's parts that need no emulator: scene lists, text ids, save editing (docs/re/engine.md)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "debug")]
import save  # noqa: E402
import scenes  # noqa: E402
import viewer  # noqa: E402


@pytest.mark.parametrize("disc", [1, 2])
def test_scene_list_is_current(disc):
    lines = Path(scenes.tsv(disc)).read_text(encoding="utf-8").splitlines()[1:]
    assert lines == [f"{n}\t{a:08X}={v:02X}\t{f}" for n, a, v, f in scenes.rows(disc)], "run scenes.py --write"


def test_every_story_and_battle_has_a_scene():
    names = [r[0] for d in (1, 2) for r in scenes.rows(d)]
    for want in [f"story_{n:02d}" for n in range(1, 59)] + [f"battle_{n:02d}" for n in range(30)]:
        assert names.count(want) == 1, want


def test_viewer_ids_cover_the_scripts():
    ids = viewer.ids()
    flat = [x for v in ids.values() for x in v]
    assert len(flat) == len(set(flat))
    assert sum(len(v) for k, v in ids.items() if k.startswith("story")) == 7074 + 131  # script.md
    assert len([k for k in ids if k.startswith("battle") and len(ids[k]) > 11]) == 30


def card():
    d = bytearray(0x20000)
    d[save.BLOCK + 0x22B:save.BLOCK + 0x236] = b"GATEKEEPERS"
    d[save.LIST_BATTLE:save.LIST_BATTLE + 15] = b"\x30" * 15
    for (end, *_), distance in zip(save.KEYS, (9, 13, 28)):
        d[end] = 0x80 + distance
    return bytes(d)


def test_edited_save_repeats_its_fields_in_the_keys():
    d = save.edit(card(), story=14, level=25, affection=100, name="早乙女慎太郎", family=3, flags=[0x145], clear=True)
    name = "早乙女慎太郎||".encode("cp932").ljust(16, b"\0")
    assert d[save.GAME:save.GAME + 16] == name
    assert d[save.FLAGS + 0x28] == 1 << 5
    # each save has its keys in another place, behind the mark: 0x80 + distance
    game, files = d[save.GAME + 0x145 + 28:save.GAME + 0x145 + 44], d[save.BLOCK + 0x3C8 + 13:save.BLOCK + 0x3C8 + 29]
    assert game == bytes([1, 14, 0, 0, 24, 0, 100, 0]) + name[1::2]
    assert files == bytes([13]) + b"\x30" * 14 + b"\0"


def test_a_card_without_a_save_is_refused():
    with pytest.raises(ValueError):
        save.edit(bytes(0x20000), story=2)
