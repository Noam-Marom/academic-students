"""The time zone for Moodle dates. Windows has no system time-zone database, so `tzdata` ships with the server;
if the zone still cannot be loaded, fall back to the computer's own local time zone instead of crashing."""
from __future__ import annotations

from datetime import datetime, tzinfo
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

NAME = "Asia/Jerusalem"


def course_tz() -> tzinfo:
    try:
        return ZoneInfo(NAME)
    except ZoneInfoNotFoundError:
        return datetime.now().astimezone().tzinfo  # the computer's local zone (fixed offset)
