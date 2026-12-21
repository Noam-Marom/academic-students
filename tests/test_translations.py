"""README translations: same sections as the English README, linked both ways; Arabic renders right-to-left."""
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
LANGS = {"zh-CN": "简体中文", "es": "Español", "pt-BR": "Português", "fr": "Français", "ja": "日本語",
         "ko": "한국어", "ar": "العربية"}
EN = (ROOT / "README.md").read_text(encoding="utf-8")


def sections(text):
    return len(re.findall(r"^## ", text, re.M))


@pytest.mark.parametrize("code", sorted(LANGS))
def test_translation_mirrors_the_english_readme(code):
    text = (ROOT / f"README.{code}.md").read_text(encoding="utf-8")
    assert sections(text) == sections(EN)
    assert "](README.md)" in text and f"](README.{code}.md)" in EN
    assert "docs/images/scanner-demo.gif" in text and "servers/moodle-mcp/docs/remote.md" in text
    for skill in ["assignment-coach", "assignment-judge", "prompt-injection-scanner", "moodle-sync"]:
        assert skill in text, skill


def test_every_readme_links_every_language():
    for p in [ROOT / "README.md", ROOT / "README.he.md"] + [ROOT / f"README.{c}.md" for c in LANGS]:
        text = p.read_text(encoding="utf-8")
        for c in LANGS:
            if p.name != f"README.{c}.md":
                assert f"README.{c}.md" in text, (p.name, c)


def test_arabic_readme_renders_right_to_left(check_rtl):
    errors, _ = check_rtl.check((ROOT / "README.ar.md").read_text(encoding="utf-8"))
    assert errors == [], "\n".join(f"line {e['line']}: {e['issue']} :: {e['text'][:70]}" for e in errors)
