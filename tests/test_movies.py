"""tools/strmovie.py: frames of a movie coded again. The original movies are the reference for every part of the format."""
import struct

import numpy as np
import pytest

import movietext
import staff
import strmovie


@pytest.fixture(scope="module")
def movie(need):
    path = movietext.source("MO19")
    need(path.exists(), "discs not unpacked")
    data = path.read_bytes()
    return data, strmovie.frames(data)


def frame(movie, n):
    return strmovie.coded(movie[0], movie[1][n])


def test_a_frame_without_changes_keeps_every_bit_and_its_header(movie):
    for n in list(movie[1])[::150]:
        old = frame(movie, n)
        new = strmovie.encode(old, {})
        assert old[:len(new)] == new and not any(old[len(new):])


def values(data):
    """[(DC, 64 coefficients)] of every block."""
    quantiser = struct.unpack_from("<H", data, 4)[0]
    return [strmovie.coefficients(b, quantiser) for b in strmovie.parse(data[8:])[0]]


def test_a_changed_block_changes_alone_and_what_follows_is_back_in_its_place(movie):
    old = frame(movie, 300)
    change = np.zeros(64)
    change[[0, 1, 5]] = 200, -150, 90
    new = strmovie.encode(old, {702: change, 703: change})
    before, after = values(old), values(new)
    assert [n for n in range(1440) if (before[n] != after[n]).any()] == [702, 703]
    step = strmovie.QUANT * struct.unpack_from("<H", old, 4)[0] / 8
    assert (np.abs(after[702] - before[702] - change) <= np.maximum(step, 8)).all()
    assert new[-1500:] in old  # the end of the frame, word for word: it can be copied by the patch


def test_the_change_of_a_picture_comes_back_from_its_coefficients():
    old = np.full((240, 256, 3), 90, np.uint8)
    new = old.copy()
    new[100:108, 40:48] = 200                       # grey: the brightness of one place only
    what = strmovie.changes(old, new)
    assert {n % 6 for n in what} <= {2, 3, 4, 5} and {n // 6 for n in what} == {2 * 15 + 6}
    back = np.zeros((16, 16))
    for n, v in what.items():
        block = np.zeros(64)
        block[strmovie.ZIGZAG] = v
        j, i = divmod(n % 6 - 2, 2)
        back[8 * j:8 * j + 8, 8 * i:8 * i + 8] = strmovie.COS.T @ block.reshape(8, 8) @ strmovie.COS
    assert np.allclose(back, (new.astype(float) - old)[96:112, 32:48, 0], atol=1e-6)
    assert strmovie.changes(old, old) == {}


def test_edc_and_ecc_are_those_of_the_original_sectors(movie):
    rows = np.frombuffer(movie[0][:2336 * 40], np.uint8).reshape(-1, 2336)
    rows = rows[(rows[:, 2] & 0x20) == 0]           # form 1: the video sectors
    again = rows.copy()
    again[:, 2056:] = 0
    strmovie.sign(again)
    assert len(rows) > 30 and np.array_equal(again, rows)


def test_a_new_column_of_the_staff_roll_starts_with_large_letters():
    """The game ends small letters only at a new line (FFFE), not at a new column or page: names came out as rubbish."""
    import gfx
    data = gfx.groups()["staff"].layout()
    assert len(staff.pages(data)[0]) == 76
    assert carried_over(data) == (0, 175)
    end = struct.pack("<2H", 0xFFFE, 0xFFFA)
    assert carried_over(data.replace(end, end[2:]))[0] > 0


def carried_over(data):
    """(columns and pages that start while small letters are on, small lines) of a layout."""
    words = [w for w, in struct.iter_unpack("<H", data[:len(data) & ~1])]
    words = words[:len(words) - words[::-1].index(0xFFFB)]  # behind the last page: the widths
    small, bad, count = False, 0, 0
    for w in words:
        if w == 0xFFFE:
            small = False
        elif w in (0xFFF9, 0xFFFA, 0xFFFB):
            bad += small
        elif w in (0xFFFC, 0xFFFD):
            small, count = True, count + 1
    return bad, count
