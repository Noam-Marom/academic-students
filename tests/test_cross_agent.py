"""The skills follow the open Agent Skills format and install in other agents, not only Claude."""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
CLAUDE_ONLY = ["claude.ai", "Claude Code", "Claude in Chrome", "Claude Desktop", "Claude desktop", "desktop app"]


def test_gemini_extension_manifest_matches_the_plugin():
    ext = json.loads((ROOT / "gemini-extension.json").read_text(encoding="utf-8"))
    plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    assert ext["name"] == plugin["name"] and ext["version"] == plugin["version"]
    moodle = ext["mcpServers"]["moodle"]
    assert moodle["command"] == "uv" and "${extensionPath}" in " ".join(moodle["args"])
    assert (ROOT / ext["contextFileName"]).is_file()


def test_agents_md_briefs_any_coding_agent():
    text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "CLAUDE.md" in text and "TDD" in text and "password" in text


def test_skill_bodies_name_no_claude_only_product():
    for skill_md in sorted((ROOT / "skills").glob("*/SKILL.md")):
        body = skill_md.read_text(encoding="utf-8").split("---", 2)[2]
        hits = [t for t in CLAUDE_ONLY if t in body]
        assert not hits, f"{skill_md.parent.name}: {hits}"


def test_readme_installs_in_every_agent():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    for key in ["npx skills add Noam-Marom/academic-students", "gemini extensions install", "Codex", "Gemini CLI",
                "Cursor", "Copilot", "ChatGPT"]:
        assert key in text, key


def test_discussions_are_linked_for_questions_and_improvement_ideas():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "github.com/Noam-Marom/academic-students/discussions" in readme
    cfg = (ROOT / ".github/ISSUE_TEMPLATE/config.yml").read_text(encoding="utf-8")
    assert "/discussions" in cfg and "improve" in cfg.lower()


def test_gemini_extension_claims_only_what_ships_and_runs_the_locked_server():
    ext = json.loads((ROOT / "gemini-extension.json").read_text())
    assert "Moodle/Canvas sync" not in ext["description"]
    assert "--frozen" in ext["mcpServers"]["moodle"]["args"]


def test_versions_agree_and_the_changelog_has_the_release():
    version = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["version"]
    assert json.loads((ROOT / "gemini-extension.json").read_text())["version"] == version
    assert f"version: {version}" in (ROOT / "CITATION.cff").read_text()
    assert f"## [{version}]" in (ROOT / "CHANGELOG.md").read_text()
    assert version == "0.4.3"


def test_an_ai_assistant_given_the_link_knows_how_to_install():
    """A friend pastes the repo link into Claude and says 'install this': the README tells the assistant what to do."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    block = readme.split("### For AI assistants installing this plugin")[1].split("\n## ")[0]
    for must in ["claude plugin marketplace add Noam-Marom/academic-students",
                 "claude plugin install academic-students@noam-academic",
                 "Add marketplace", "npx skills add Noam-Marom/academic-students", "cannot install"]:
        assert must in block, must
    assert "For AI assistants" in (ROOT / "INSTALL.md").read_text(encoding="utf-8")
