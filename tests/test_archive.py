"""The archive packer, its index writer and the LZSS packer give the game's own bytes back (the discs: test_identity.py)."""
import concurrent.futures
import hashlib

import pytest

import arc
import lzss


def test_archive_repacks_byte_identical(whole, every_file):
    assert arc.pack(*whole[:2], every_file) == whole[:2]


def test_index_times_are_written_as_the_game_wrote_them(whole):
    exe, _, ents = whole
    for g, i, a, s, n in ents:
        assert arc.msf(s) + bytes((n,)) == exe[arc.off(a):arc.off(a) + 4], (g, i)


def test_a_longer_file_moves_to_the_filler_for_every_entry_that_shares_it(whole):
    exe, data, ents = whole
    before = {(g, i): (s, n) for g, i, _, s, n in ents}
    old = before[11, 0]
    shared = {k for k, v in before.items() if v == old}
    assert (11, 9) in shared
    text = arc.payload(data, *old) + b"x" * 2048
    exe2, data2 = arc.pack(exe, data, {(11, 0): text})
    after = {(g, i): (s, n) for g, i, _, s, n in arc.entries(exe2, arc.MAIN_SECTORS)}
    assert {k for k in before if before[k] != after[k]} == shared
    assert {after[k] for k in shared} == {(arc.FREE[0], old[1] + 1)}
    assert arc.payload(data2, *after[11, 0]) == text and len(data2) == len(data) and len(exe2) == len(exe)
    used = {k for s, n in before.values() for k in range(s, s + n)}
    assert used.isdisjoint(range(*arc.FREE))


def test_pack_refuses_what_the_game_could_not_load(whole):
    exe, data, _ = whole
    with pytest.raises(ValueError, match="different data"):
        arc.pack(exe, data, {(11, 0): b"a", (11, 9): b"b"})
    with pytest.raises(ValueError, match="hold 255"):
        arc.pack(exe, data, {(11, 0): b"a" * 255 * 2048})
    with pytest.raises(ValueError, match="needs 201 sectors, the largest of the . holes has"):
        arc.pack(exe, data, {(11, 0): b"a" * 200 * 2048, (11, 1): b"a" * 200 * 2048})


def test_longer_files_reuse_old_places_and_no_file_overwrites_another(whole):
    exe, data, ents = whole
    before = {(g, i): (s, n) for g, i, _, s, n in ents}
    new = {k: arc.payload(data, *p) + b"x" * 2048 for k, p in before.items() if k[0] in (14, 35)}
    need = sum(len(new[k]) // 2048 + 1 for k in {before[k]: k for k in new}.values())
    assert need > arc.FREE[1] - arc.FREE[0], "this has to need more than the filler to test anything"
    exe2, data2 = arc.pack(exe, data, new)
    after = {(g, i): (s, n) for g, i, _, s, n in arc.entries(exe2, arc.MAIN_SECTORS)}
    places = sorted(set(after.values()))
    assert all(a[0] + a[1] <= b[0] for a, b in zip(places, places[1:]))
    for k, p in before.items():
        assert arc.payload(data2, *after[k]) == new.get(k, arc.payload(data, *p)), k


def repack(job):
    group, d = job
    return lzss.join([u for _, u in lzss.blocks(d, group)], group) == d


def test_every_packed_file_packs_to_its_original_bytes(every_file):
    jobs = {k: (k[0], d) for k, d in every_file.items() if k[0] in (23, 24, 25, 26)}
    assert len(jobs) == 87
    with concurrent.futures.ProcessPoolExecutor(8) as pool:
        same = list(pool.map(repack, jobs.values()))
    assert [k for k, ok in zip(jobs, same) if not ok] == []


def test_lzss_roundtrips_data_the_game_does_not_have():
    noise = b"".join(hashlib.sha256(bytes((i,))).digest() for i in range(200))
    for d in (b"a", b"ab", b"\0" * 17, b"\0" * 9000, b"abc" * 3000, noise, noise + noise[:5000], noise[:1000] * 7):
        assert lzss.unpack(lzss.pack(d)) == d
