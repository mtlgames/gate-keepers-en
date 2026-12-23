"""tools/built.py must name a text, a picture, a program string or a movie that isn't what the source gives."""
import numpy as np
import pytest

import arc
import built


def garbled(data, at, count=1):
    out = bytearray(data)
    for k in range(at, at + count):
        out[k] ^= 0x55
    return bytes(out)


def test_equal_data_passes(whole):
    exe, data, _ = whole
    assert built.check_program(exe, exe) == [] and built.check_archive(exe, data, data) == []


@pytest.mark.parametrize("group, index, at, count", [(35, 5, 5000, 2), (20, 0, 4000, 8000)], ids=["story line", "picture"])
def test_a_garbled_file_is_named(whole, group, index, at, count):
    exe, data, ents = whole
    s, n = next((s, n) for g, i, _, s, n in ents if (g, i) == (group, index))
    assert at + count < n * 2048
    bad = built.check_archive(exe, data, garbled(data, s * 2048 + at, count))
    assert f"archive: file {group}/{index} is not what the source gives" in bad
    assert not any("in no file" in x for x in bad)


def test_our_own_files_and_the_filler_are_compared(whole):
    exe, data, _ = whole
    at = arc.FREE[1] - 1
    broken = garbled(data, at * 2048 + 7)
    assert built.check_archive(exe, data, broken, {4: (at, 1)}) == [f"archive: file {arc.EXTRA}/4 is not what the source gives"]
    assert built.check_archive(exe, data, broken) == [f"archive: sector {at}, in no file, is not what the source gives"]


def test_a_changed_program_string_is_reported_by_address(whole):
    exe, _, _ = whole
    bad = built.check_program(exe, garbled(garbled(exe, arc.off(0x80013510), 4), arc.off(0x80014000)))
    assert bad == ["program: 80013510-80013513 is not what the source gives", "program: 80014000-80014000 is not what the source gives"]


def test_a_changed_movie_sector_is_reported():
    want = np.arange(3 * 2336, dtype=np.uint32).astype(np.uint8)
    got = want.reshape(3, 2336).copy()
    assert built.check_movie("MO01", want.tobytes(), got) == []
    got[1, 100] ^= 1
    assert built.check_movie("MO01", want.tobytes(), got) == ["MO01: 1 sectors are not what the source gives"]
    assert built.check_movie("MO01", want.tobytes(), got[:2]) == ["MO01: 2 sectors, not 3"]
