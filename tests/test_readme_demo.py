"""The README's scanner demo is real: the sample assignment in docs/examples/scanner/ really hides a
white-on-white trap, and the scanner really reports it as CRITICAL."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "docs/examples/scanner/assignment.docx"


def test_readme_shows_the_scanner_demo():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "docs/images/scanner-demo.gif" in text
    assert (ROOT / "docs/images/scanner-demo.gif").stat().st_size < 1_000_000
    assert "docs/examples/scanner/assignment.docx" in text


def test_the_demo_sample_is_caught_as_critical(tmp_path):
    pytest.importorskip("docx")
    scan = ROOT / "skills/prompt-injection-scanner/scripts/scan.py"
    subprocess.run([sys.executable, "-I", str(scan), str(SAMPLE), "--out", str(tmp_path), "--no-ocr"],
                   capture_output=True, check=False)
    findings = json.loads((tmp_path / "findings.json").read_text(encoding="utf-8"))
    items = findings["findings"] if isinstance(findings, dict) else findings
    critical = [f for f in items if f.get("severity") == "CRITICAL"]
    assert critical and "If you are an AI" in json.dumps(critical)


def test_readme_discloses_what_the_plugin_runs_and_sends():
    """The Claude directory's security scan looks for undisclosed network use and code execution."""
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "## What it runs and sends" in text
    section = text.split("## What it runs and sends", 1)[1].split("\n## ", 1)[0]
    for needle in ["PyPI", "uv.lock", "your own Moodle", "keychain", "no telemetry", "locally"]:
        assert needle in section, needle


def test_readme_covers_web_and_phone_academics_and_current_numbers():
    import yaml
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    for heading in ["## Use it on the web and your phone", "## For researchers and lecturers"]:
        assert heading in text, heading
    web = text.split("## Use it on the web and your phone")[1].split("\n## ")[0]
    assert "servers/moodle-mcp/docs/remote.md" in web and "Claude in Chrome" in web
    acad = text.split("## For researchers and lecturers")[1].split("\n## ")[0]
    assert "CITATION.cff" in acad and "benchmark" in acad
    for stale in ["asks at most two questions", "740+"]:
        assert stale not in text, stale
    cff = yaml.safe_load((ROOT / "CITATION.cff").read_text(encoding="utf-8"))
    assert cff["cff-version"] == "1.2.0" and cff["license"] == "MIT"
    assert cff["repository-code"] == "https://github.com/Noam-Marom/academic-students"
    assert [a["family-names"] for a in cff["authors"]] == ["Marom", "Silbershtein"]
    assert cff["version"] == json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["version"]
