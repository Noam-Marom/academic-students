"""Short slash commands: one file per everyday request, each routing to a skill and its mode."""
import importlib.util
import pathlib
import re

import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
COMMANDS = {
    "solve": "assignment-coach", "hint": "assignment-coach", "check": "assignment-coach",
    "grade": "assignment-judge", "write": "academic-writing", "cite": "academic-writing",
    "exam": "exam-prep", "notes": "lecture-notes", "plan": "study-planner", "moodle": "moodle-sync",
    "scan": "prompt-injection-scanner", "rtl": "rtl-writing",
}


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / f"tools/{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize("cmd,skill", sorted(COMMANDS.items()))
def test_command_routes_to_its_skill(cmd, skill):
    text = (ROOT / f"commands/{cmd}.md").read_text(encoding="utf-8")
    _, fm, body = text.split("---", 2)
    meta = yaml.safe_load(fm)
    assert set(meta) == {"description"}, "description only: other keys break some installers"
    assert len(meta["description"]) <= 120
    assert f"`{skill}`" in body and (ROOT / f"skills/{skill}/SKILL.md").is_file()
    assert "$ARGUMENTS" in body
    assert len(body.strip().splitlines()) <= 12


def test_no_stray_commands():
    assert sorted(p.stem for p in (ROOT / "commands").glob("*.md")) == sorted(COMMANDS)


def test_readme_lists_every_command():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for cmd in COMMANDS:
        assert re.search(rf"`/{cmd}\b", readme), cmd


def test_commands_ship_in_the_directory_build_and_the_zip(tmp_path):
    out = tmp_path / "dir"
    _load("build_directory").build(ROOT, out)
    assert sorted(p.stem for p in (out / "commands").glob("*.md")) == sorted(COMMANDS)
    assert "commands" in _load("package").TOP_LEVEL
