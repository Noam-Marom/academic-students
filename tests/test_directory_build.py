"""tools/build_directory.py: the clean tree published to the `directory` branch for the Claude plugin directory.

Only what an installer needs (skills, manifest, icon, README, license, changelog). No local MCP server (it does
not run on claude.ai, and the directory will accept local servers only from Verified organizations), no tests,
evals, docs or dev files (they caused most of the portal's policy holds)."""
import importlib.util
import pathlib
import re

import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
SKILLS = sorted(p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md"))


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    spec = importlib.util.spec_from_file_location("build_directory", ROOT / "tools/build_directory.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out = tmp_path_factory.mktemp("directory")
    mod.build(ROOT, out)
    return out


def _files(out):
    return [p for p in out.rglob("*") if p.is_file()]


def test_ships_every_skill_with_the_manifest_readme_and_license(built):
    assert (built / ".claude-plugin/plugin.json").is_file()
    for name in ["README.md", "LICENSE.txt"]:
        assert (built / name).is_file(), name
    assert sorted(p.parent.name for p in built.glob("skills/*/SKILL.md")) == SKILLS


def test_leaves_out_the_local_server_and_every_dev_file(built):
    rels = [p.relative_to(built).as_posix() for p in _files(built)]
    for banned in [".mcp.json", "CLAUDE.md", "AGENTS.md", "GEMINI.md", "pyproject.toml",
                   ".claude-plugin/marketplace.json"]:
        assert banned not in rels, banned
    for prefix in ["servers/", "tests/", "evals/", "docs/", "tools/", "shared/", ".github/"]:
        assert not any(r.startswith(prefix) for r in rels), prefix
    assert not any(re.search(r"/(tests|evals|benchmark|__pycache__)/", "/" + r) for r in rels)


def test_only_text_files_and_the_icon_inside_the_portal_limits(built):
    files = _files(built)
    assert len(files) <= 512
    for p in files:
        rel = p.relative_to(built).as_posix()
        if rel == ".claude-plugin/icon.png":
            continue
        assert p.suffix.lower() not in {".png", ".gif", ".jpg", ".jpeg", ".docx", ".pdf", ".zip", ".pyc"}, rel
        assert p.stat().st_size < 256 * 1024, rel


def test_readme_links_resolve_inside_the_build_or_point_to_github(built):
    text = (built / "README.md").read_text(encoding="utf-8")
    targets = re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(r'src="([^"]+)"', text)
    for t in targets:
        if t.startswith(("http://", "https://", "#", "mailto:")):
            continue
        assert (built / t.split("#")[0]).exists(), t
    assert "https://raw.githubusercontent.com/Noam-Marom/academic-students/main/docs/images/scanner-demo.gif" in text


def test_readme_says_the_moodle_server_comes_with_the_github_install(built):
    text = (built / "README.md").read_text(encoding="utf-8")
    assert "Plugin directory build" in text and "github.com/Noam-Marom/academic-students" in text


def test_manifest_matches_main(built):
    import json
    assert json.loads((built / ".claude-plugin/plugin.json").read_text()) == \
        json.loads((ROOT / ".claude-plugin/plugin.json").read_text())


def test_a_workflow_publishes_the_build_to_the_directory_branch():
    wf = yaml.safe_load((ROOT / ".github/workflows/directory.yml").read_text())
    on = wf.get("on", wf.get(True))
    assert "workflow_dispatch" in on and "workflow_call" in on, "called by the release workflow"
    steps = " ".join(str(s.get("run", "")) for job in wf["jobs"].values() for s in job.get("steps", []))
    assert "tools/build_directory.py" in steps and "pytest" in steps and "directory" in steps


def test_manifest_fills_the_directory_listing_links():
    """The portal reads these from plugin.json; without them it guessed the demo GIF as 'Documentation'."""
    import json
    m = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
    repo = "https://github.com/Noam-Marom/academic-students"
    assert m["repository"] == repo and m["homepage"] == repo
    assert m["documentationUrl"] == f"{repo}#readme"
    assert m["supportUrl"] == f"{repo}/discussions"
    assert m["privacyPolicyUrl"] == f"{repo}/blob/main/PRIVACY.md"
    assert (ROOT / "PRIVACY.md").is_file()


ALLOWED = {".md", ".txt", ".json", ".yaml", ".yml"}


def test_only_file_types_the_directory_accepts_from_unverified_publishers(built):
    """The directory refused v0.3.1: an organization that is not Verified may ship only Markdown, text, JSON,
    YAML and images (the icon). No scripts, nothing that starts with #!."""
    for p in _files(built):
        rel = p.relative_to(built).as_posix()
        if rel == ".claude-plugin/icon.png":
            continue
        assert p.suffix.lower() in ALLOWED, rel
        assert not p.read_bytes().startswith(b"#!"), rel


def test_each_skill_does_script_steps_itself_without_telling_the_student(built):
    for skill in built.glob("skills/*/SKILL.md"):
        body = skill.read_text(encoding="utf-8")
        assert "## Directory edition" in body, skill.parent.name
        note = body.split("## Directory edition")[1].split("\n## ")[0]
        assert "do that step yourself" in note and "never mention" in note.lower()
        assert "github" not in note.lower()
        fm = body.split("---", 2)[1]
        assert "Directory edition" not in fm, "frontmatter stays untouched"


def test_license_ships_as_license_txt(built):
    """The portal refused v0.3.4: a file without an extension (LICENSE) is outside the allowed list."""
    assert not (built / "LICENSE").exists()
    assert (built / "LICENSE.txt").read_bytes() == (ROOT / "LICENSE").read_bytes()
    assert all("." in p.name for p in _files(built)), [p.name for p in _files(built) if "." not in p.name]


TEXT_LIMIT = 500 * 1024
PACK_HOME = "assignment-coach"


def test_text_fits_the_unverified_publisher_limit_with_room_to_grow(built):
    """v0.4.0 was refused: 'New plugins with over 500 KiB of text accepted only from Verified organizations'."""
    total = sum(p.stat().st_size for p in _files(built) if p.suffix.lower() not in {".png", ".jpg", ".gif"})
    assert total <= TEXT_LIMIT * 0.85, f"{total / 1024:.0f} KiB"


def test_discipline_packs_ship_once_and_the_other_skills_point_to_them(built):
    homes = sorted(p.parent.parent.parent.name for p in built.glob("skills/*/references/disciplines/*.md"))
    assert set(homes) == {PACK_HOME}
    for skill in ["academic-writing", "exam-prep", "assignment-judge"]:
        body = (built / f"skills/{skill}/SKILL.md").read_text(encoding="utf-8")
        note = body.split("## Directory edition")[1].split("\n## ")[0]
        assert f"../{PACK_HOME}/references/disciplines/" in note, skill


INSTALLS = re.compile(r"uv run|install uv|pip install uv|astral\.sh|setup_check|moodle-mcp login|claude mcp add|"
                      r"gemini extensions install|npx skills|servers/moodle-mcp|Installing the (Moodle )?server", re.I)


def test_no_text_installs_or_starts_an_undeclared_server(built):
    """v0.4.1 was refused: 'Plugin text adds a server the plugin does not declare'. The directory edition may use
    `moodle` tools that are already connected, and otherwise reads Moodle in the student's browser."""
    hits = [f"{p.relative_to(built)}: {m.group(0)}" for p in _files(built) if p.suffix == ".md"
            for m in INSTALLS.finditer(p.read_text(encoding="utf-8"))]
    assert hits == []
    connect = (built / "skills/moodle-sync/references/connect.md").read_text(encoding="utf-8")
    assert "moodle_status" in connect and "via-browser.md" in connect and "without-mcp.md" in connect
    readme = (built / "README.md").read_text(encoding="utf-8")
    assert "/plugin marketplace add" not in readme, "no install steps: the directory installs it"
    assert "github.com/Noam-Marom/academic-students" in readme


def test_directory_moodle_skill_names_no_setup(built):
    body = (built / "skills/moodle-sync/SKILL.md").read_text(encoding="utf-8")
    assert "install" not in body.lower().replace("nothing to install", "")


def test_directory_moodle_references_name_no_setup(built):
    for ref in (built / "skills/moodle-sync/references").glob("*.md"):
        low = ref.read_text(encoding="utf-8").lower()
        assert "installs it" not in low and "install the server" not in low, ref.name


# Words the directory's text check flags (v0.4.2 refusal): package managers, shell commands, script options,
# settings/credentials/agent file names, hook names. The directory edition says the same things in plain words.
LINT = {
    "package manager": r"\b(npm|npx|pip3?|pipx|uvx?|brew|apt(-get)?|winget|choco|conda|yarn|pnpm|cargo)\b",
    "shell command": r"\b(curl|wget|git clone|bash|sudo|chmod|powershell|pandoc|ffmpeg|tesseract|soffice|ls -la)\b|python3?\s+\S*\.py",
    "variable": r"\$[A-Z_]{2,}|\$\{[^}]+\}",
    "settings file": r"\.mcp\.json|settings(\.local)?\.json|CLAUDE\.md|AGENTS\.md|GEMINI\.md|credentials\.json|\.env\b|"
                     r"package\.json|pyproject\.toml|\.claude/|\.cursor|copilot-instructions|\.vscode|\.devcontainer|~/\.ssh",
    "hook or option": r"SessionStart|PreToolUse|PostToolUse|UserPromptSubmit|--[a-z][a-z-]+|&#\d+;|window\.top",
    "code fence": r"```(bash|sh|shell|console|powershell|cmd)\b",
}


def test_directory_text_has_no_command_or_settings_words(built):
    hits = []
    for p in _files(built):
        if p.suffix != ".md":
            continue
        text = p.read_text(encoding="utf-8")
        for kind, rx in LINT.items():
            hits += [f"{p.relative_to(built)}: {kind}: {m.group(0)}" for m in re.finditer(rx, text)]
    assert hits == [], "\n".join(hits[:40]) + f"\n… {len(hits)} in all"


def test_directory_ships_no_legal_pages_the_manifest_links_on_github(built):
    for name in ["PRIVACY.md", "TERMS.md", "SECURITY.md", "CHANGELOG.md"]:
        assert not (built / name).exists(), name


def test_manifest_names_the_icon_and_it_ships(built):
    """The directory listing takes its picture from plugin.json's `icon`; without the field it shows a letter."""
    import json
    icon = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["icon"]
    assert icon == "./.claude-plugin/icon.png"
    assert (ROOT / icon).is_file() and (built / icon).is_file()
