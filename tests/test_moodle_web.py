"""Moodle from claude.ai on the web and the phone: a remote connector the student deploys, or their own browser."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
REF = ROOT / "skills/moodle-sync/references"
REMOTE = ROOT / "servers/moodle-mcp/docs/remote.md"
GUIDE_URL = "https://github.com/Noam-Marom/academic-students/blob/main/servers/moodle-mcp/docs/remote.md"


def test_connect_offers_the_remote_connector_before_the_browser():
    text = (REF / "connect.md").read_text(encoding="utf-8")
    assert "Remote connector" in text and GUIDE_URL in text
    assert text.index("Remote connector") < text.index("in the student's browser")
    assert "phone" in text


def test_browser_path_starts_with_what_the_student_does_first():
    text = (REF / "via-browser.md").read_text(encoding="utf-8")
    before = text.split("## Before you start")[1].split("\n## ")[0]
    for must in ["Claude in Chrome", "sign in to Moodle", "1.", "2.", "3."]:
        assert must in before, must


def test_remote_guide_covers_token_deploy_connect_and_privacy():
    text = REMOTE.read_text(encoding="utf-8")
    for must in ["Security keys", "moodle-mcp export-env", "render.com/deploy", "MCP_API_KEY",
                 "custom connector", "/mcp", "Bearer", "/healthz", "free", "revoke", "read-only"]:
        assert must in text, must
    assert "password" in text and "never" in text


def test_remote_guide_does_not_promise_phone_support_beyond_the_docs():
    text = REMOTE.read_text(encoding="utf-8")
    assert "are available in the same account's apps" not in text
    assert "support.claude.com" in text
