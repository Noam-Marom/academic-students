"""Windows has no system time-zone database: the server must start there (it crashed on 'Asia/Jerusalem')."""
from __future__ import annotations

import pathlib
import pytest
tomllib = pytest.importorskip("tomllib")  # Python 3.11+

import pytest

from moodle_mcp import tz

HERE = pathlib.Path(__file__).resolve().parents[1]


def test_tzdata_ships_with_the_server_so_zoneinfo_works_on_windows():
    deps = tomllib.loads((HERE / "pyproject.toml").read_text())["project"]["dependencies"]
    assert any(d.startswith("tzdata") for d in deps)
    assert 'name = "tzdata"' in (HERE / "uv.lock").read_text()


def test_a_missing_time_zone_database_falls_back_instead_of_crashing(monkeypatch):
    from zoneinfo import ZoneInfoNotFoundError

    def boom(key):
        raise ZoneInfoNotFoundError(key)

    monkeypatch.setattr(tz, "ZoneInfo", boom)
    zone = tz.course_tz()
    assert zone is not None and zone.utcoffset(None) is not None
