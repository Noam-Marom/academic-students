"""Moodle without setup: the student's own signed-in browser comes first; there is no remote server."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
REF = ROOT / "skills/moodle-sync/references"


def test_browser_path_starts_with_what_the_student_does_first():
    text = (REF / "via-browser.md").read_text(encoding="utf-8")
    before = text.split("## Before you start")[1].split("\n## ")[0]
    for must in ["Claude in Chrome", "sign in to Moodle", "1.", "2.", "3."]:
        assert must in before, must
    assert "remote connector" not in text


def test_no_remote_server_ships():
    for gone in ["render.yaml", "servers/moodle-mcp/Dockerfile", "servers/moodle-mcp/docs/remote.md",
                 "servers/moodle-mcp/src/moodle_mcp/remote.py"]:
        assert not (ROOT / gone).exists(), gone
    for doc in sorted(ROOT.glob("README*.md")) + [ROOT / "PRIVACY.md"]:
        text = doc.read_text(encoding="utf-8")
        assert "remote.md" not in text and "render.com" not in text, doc.name
