"""Shared by test_identity.py and test_archive.py: the game's data, or a skip in a clone without the dumps."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.append(str(ROOT / "tools"))


def pytest_addoption(parser):
    parser.addoption("--no-skips", action="store_true",
                     help="missing dumps or disc tools fail the identity tests instead of skipping them (the phase check)")


@pytest.fixture(scope="session")
def need(request):
    def check(ok, what):
        if not ok:
            (pytest.fail if request.config.getoption("--no-skips") else pytest.skip)(what)
    return check


@pytest.fixture(scope="session")
def whole(need):
    """(program, MAIN.TIM, index entries) of the dump."""
    import arc
    need(all((ROOT / f"rom/Gate Keepers (Japan) (Disc {n}).bin").exists() for n in (1, 2)), "no dumps in rom/")
    return arc.load()


@pytest.fixture(scope="session")
def every_file(whole):
    """{(group, index): payload} of the whole archive."""
    import arc
    _, data, ents = whole
    return {(g, i): arc.payload(data, s, n) for g, i, _, s, n in ents}
