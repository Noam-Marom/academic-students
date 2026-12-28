"""Release jobs can write to the repository, so they must not run third-party code that could change under us
(GHSA-pmjm-gp9h-x3wq, finding 11)."""
import pathlib
import re

import pytest

yaml = pytest.importorskip("yaml")
ROOT = pathlib.Path(__file__).resolve().parent.parent
WORKFLOWS = sorted((ROOT / ".github/workflows").glob("*.yml"))
REQS = ROOT / ".github/requirements-ci.txt"


def jobs(path):
    wf = yaml.safe_load(path.read_text(encoding="utf-8"))
    return wf, wf["jobs"]


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda p: p.name)
def test_actions_are_pinned_to_a_commit(path):
    for ref in re.findall(r"uses:\s*(\S+)", path.read_text(encoding="utf-8")):
        assert ref.startswith("./") or re.fullmatch(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}", ref), ref


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda p: p.name)
def test_write_access_is_given_per_job_and_never_where_packages_are_installed(path):
    wf, all_jobs = jobs(path)
    assert wf.get("permissions") == {"contents": "read"}
    for name, job in all_jobs.items():
        if "write" not in str(job.get("permissions", "")):
            continue
        steps = " ".join(str(s.get("run", "")) for s in job.get("steps", []))
        assert not re.search(r"\b(pip|npm|uv|npx) ", steps), f"{path.name}: {name}"


@pytest.mark.parametrize("name", ["release.yml", "directory.yml"])
def test_nothing_is_published_before_the_tests_pass(name):
    _, all_jobs = jobs(ROOT / ".github/workflows" / name)
    assert "pytest" in str(all_jobs["tests"]["steps"])
    writers = [j for j in all_jobs.values() if "write" in str(j.get("permissions", "")) and "steps" in j]
    assert writers and all("tests" in j["needs"] for j in writers)


def test_python_packages_are_installed_by_hash():
    for path in WORKFLOWS:
        for line in re.findall(r"pip install[^\n]*", path.read_text(encoding="utf-8")):
            assert "--require-hashes" in line and ".github/requirements-ci.txt" in line, line
    text = REQS.read_text(encoding="utf-8")
    pins = re.findall(r"(?m)^[a-z0-9_.\[\]-]+==", text)
    assert len(pins) >= 10 and text.count("--hash=sha256:") >= len(pins)
