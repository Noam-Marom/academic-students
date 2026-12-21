"""The description is the brief people see when they browse the skills (owner's call 2026-12-21): English only,
a first sentence that says what the skill does, then when to use it, short enough to read in a tooltip."""
import pathlib
import re

import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
SKILLS = sorted((ROOT / "skills").glob("*/SKILL.md"))
RTL = re.compile(r"[\u0590-\u05FF\u0600-\u06FF]")


def _desc(p):
    return yaml.safe_load(p.read_text(encoding="utf-8").split("---", 2)[1])["description"]


@pytest.mark.parametrize("skill", SKILLS, ids=lambda p: p.parent.name)
def test_brief_is_english_short_and_leads_with_what_it_does(skill):
    d = _desc(skill)
    assert not RTL.search(d), "English only"
    assert len(d) <= 640, len(d)
    first = re.split(r"(?<=[.!?])\s", d, maxsplit=1)[0]
    assert 40 <= len(first) <= 240, first
    assert re.match(r"[A-Z][a-z]+s\b", first), f"opens with what it does (a verb): {first[:40]}"
    assert "Use when" in d or "Use whenever" in d
