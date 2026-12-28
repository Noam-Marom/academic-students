"""Regression tests for the security report on 0.4.3 (GHSA-pmjm-gp9h-x3wq): secrets stay out of logs, errors and
other sites, and nothing the student wrote is overwritten."""
from __future__ import annotations

import json
import logging
import os

import pytest

httpx = pytest.importorskip("httpx")
respx = pytest.importorskip("respx")
pytest.importorskip("mcp")

from moodle_mcp import auth, cli, sync  # noqa: E402
from moodle_mcp import client as mc  # noqa: E402
from moodle_mcp import server as srv  # noqa: E402
from moodle_mcp import store as st  # noqa: E402
from moodle_mcp.errors import AuthError, TransportError  # noqa: E402

from moodle_fixtures import PRIVATE_TOKEN, SITE, TOKEN  # noqa: E402
from test_server_tools import CAL_TOKEN, REST, FakeMoodle  # noqa: E402
from test_sync import StubClient  # noqa: E402

FILE_URL = f"{SITE}/webservice/pluginfile.php/1/mod_resource/content/1/a.docx"
ICS = "BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nSUMMARY:HW\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"


@pytest.fixture
def moodle():
    fake = FakeMoodle()
    with respx.mock(assert_all_called=False) as router:
        router.post(REST).mock(side_effect=fake)
        router.fake = fake
        yield router


@pytest.fixture
def tools():
    return srv.build_server(client_factory=lambda: mc.MoodleClient(SITE, TOKEN, userid=42)).tools


# -- 2: logs ----------------------------------------------------------------------------------------------

def test_the_running_server_logs_neither_token(tools, moodle, tmp_path, caplog):
    moodle.get(url__startswith=FILE_URL).mock(return_value=httpx.Response(200, content=b"x"))
    moodle.get(url__startswith=f"{SITE}/calendar/").mock(return_value=httpx.Response(200, text=ICS))
    caplog.set_level(logging.INFO)  # what the MCP server's own logging setup does to the root logger
    tools["download_file"](FILE_URL, str(tmp_path))
    tools["export_calendar_ics"](str(tmp_path / "c.ics"))
    assert TOKEN not in caplog.text and CAL_TOKEN not in caplog.text


def test_login_never_claims_that_logout_revokes_the_token(moodle, tmp_path, capsys):
    store = st.Store(backend="file", path=tmp_path / "credentials.json")
    cli._verify_and_store(SITE, {"token": TOKEN}, store, httpx.Client())
    out = capsys.readouterr().out
    assert "to revoke" not in out and "logout" in out and "Security keys" in out


# -- 5: sync never replaces the student's edits -----------------------------------------------------------

def _slides(client):
    f = client.contents[1]["modules"][0]["contents"][0]
    assert f["filename"] == "slides.pdf"
    return f


@pytest.fixture
def synced(tmp_path):
    client = StubClient()
    sync.run_sync(client, 12, tmp_path)
    return client, tmp_path / "OS-2026A"


SLIDES = "materials/01-week-1-processes/slides.pdf"
COPY = "materials/01-week-1-processes/slides (from Moodle).pdf"


def test_an_edited_file_survives_an_update_and_the_new_version_lands_beside_it(synced, tmp_path):
    client, root = synced
    (root / SLIDES).write_text("my annotations")
    _slides(client)["timemodified"] += 60
    report = sync.run_sync(client, 12, tmp_path)
    assert (root / SLIDES).read_text() == "my annotations"
    assert (root / COPY).read_text().startswith("content of ")
    assert report["kept_your_version"] == [{"rel_path": SLIDES, "moodle_copy": COPY}]
    assert report["errors"] == [] and not list(root.rglob("*.incoming"))


def test_repeated_updates_do_not_pile_up_copies_or_touch_an_edited_copy(synced, tmp_path):
    client, root = synced
    (root / SLIDES).write_text("my annotations")
    for _ in range(2):
        _slides(client)["timemodified"] += 60
        sync.run_sync(client, 12, tmp_path)
    folder = (root / SLIDES).parent
    assert sorted(p.name for p in folder.iterdir() if p.name.startswith(("slides.", "slides ("))) == ["slides (from Moodle).pdf", "slides.pdf"]
    (root / COPY).write_text("edited too")
    _slides(client)["timemodified"] += 60
    report = sync.run_sync(client, 12, tmp_path)
    assert (root / COPY).read_text() == "edited too"
    assert report["kept_your_version"][0]["moodle_copy"] == COPY.replace("(from Moodle)", "(from Moodle 2)")


def test_no_changes_after_a_kept_edit_means_no_more_downloads(synced, tmp_path):
    client, root = synced
    (root / SLIDES).write_text("my annotations")
    _slides(client)["timemodified"] += 60
    sync.run_sync(client, 12, tmp_path)
    client.downloads.clear()
    report = sync.run_sync(client, 12, tmp_path)
    assert client.downloads == [] and report["kept_your_version"] == []


def test_a_file_that_was_there_before_the_first_sync_is_kept(tmp_path):
    root = tmp_path / "OS-2026A"
    (root / SLIDES).parent.mkdir(parents=True)
    (root / SLIDES).write_text("mine")
    report = sync.run_sync(StubClient(), 12, tmp_path)
    assert (root / SLIDES).read_text() == "mine" and (root / COPY).exists()
    assert [k["rel_path"] for k in report["kept_your_version"]] == [SLIDES]


@pytest.mark.parametrize("rel", ["assignments/homework-1-processes/brief.md", "announcements.md", "grades.md"])
def test_edited_generated_files_are_kept(synced, tmp_path, monkeypatch, rel):
    client, root = synced
    (root / rel).write_text("my notes")
    monkeypatch.setattr(sync, "_brief", lambda a, c: "new brief\n")
    monkeypatch.setattr(sync, "_announcements", lambda *a: "new announcements\n")
    monkeypatch.setattr(sync, "_grades", lambda *a: "new grades\n")
    old = json.loads((root / ".moodle-sync/manifest.json").read_text(encoding="utf-8"))
    for item in old["items"].values():
        item["timemodified"] -= 1
    (root / ".moodle-sync/manifest.json").write_text(json.dumps(old), encoding="utf-8")
    report = sync.run_sync(client, 12, tmp_path)
    assert (root / rel).read_text() == "my notes"
    assert rel in [k["rel_path"] for k in report["kept_your_version"]]


def test_unedited_generated_files_are_simply_refreshed(synced, tmp_path, monkeypatch):
    client, root = synced
    monkeypatch.setattr(sync, "_grades", lambda *a: "new grades\n")
    report = sync.run_sync(client, 12, tmp_path)
    assert (root / "grades.md").read_text() == "new grades\n" and report["kept_your_version"] == []


def test_a_folder_synced_by_an_older_version_is_refreshed_without_copies(synced, tmp_path, monkeypatch):
    client, root = synced
    path = root / ".moodle-sync/manifest.json"
    old = json.loads(path.read_text(encoding="utf-8"))
    del old["written"]
    path.write_text(json.dumps(old), encoding="utf-8")
    monkeypatch.setattr(sync, "_grades", lambda *a: "new grades\n")
    report = sync.run_sync(client, 12, tmp_path)
    assert (root / "grades.md").read_text() == "new grades\n" and report["kept_your_version"] == []


# -- 6: calendar export -----------------------------------------------------------------------------------

def test_calendar_export_writes_only_ics_files(tools, moodle, tmp_path):
    moodle.get(url__startswith=f"{SITE}/calendar/").mock(return_value=httpx.Response(200, text=ICS))
    for name in (".bashrc", "settings.json", "calendar"):
        out = tools["export_calendar_ics"](str(tmp_path / name))
        assert out["error"] == "forbidden" and not (tmp_path / name).exists()


def test_calendar_export_never_replaces_an_existing_file(tools, moodle, tmp_path):
    moodle.get(url__startswith=f"{SITE}/calendar/").mock(return_value=httpx.Response(200, text=ICS))
    (tmp_path / "mine.ics").write_text("my calendar")
    out = tools["export_calendar_ics"](str(tmp_path / "mine.ics"))
    assert (tmp_path / "mine.ics").read_text() == "my calendar"
    assert out["path"] == str(tmp_path / "mine (1).ics") and "note" in out


@pytest.mark.skipif(os.name == "nt", reason="links need extra rights on Windows")
def test_calendar_export_does_not_write_through_a_link(tools, moodle, tmp_path):
    moodle.get(url__startswith=f"{SITE}/calendar/").mock(return_value=httpx.Response(200, text=ICS))
    (tmp_path / "c.ics").symlink_to(tmp_path / "startup.sh")
    tools["export_calendar_ics"](str(tmp_path / "c.ics"))
    assert not (tmp_path / "startup.sh").exists()


def test_a_downloaded_file_never_becomes_a_hidden_settings_file(tools, moodle, tmp_path):
    url = f"{SITE}/webservice/pluginfile.php/1/mod_resource/content/1/.bashrc"
    moodle.get(url__startswith=url).mock(return_value=httpx.Response(200, content=b"x"))
    out = tools["download_file"](url, str(tmp_path))
    assert out["filename"] == "bashrc" and not (tmp_path / ".bashrc").exists()


# -- 7: http ----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("site", ["http://moodle.example.ac.il", "HTTP://moodle.example.ac.il", "ftp://x.org",
                                  "http://localhost.evil.example", "http://localhost@evil.example"])
def test_login_refuses_unencrypted_sites_before_any_request(site, moodle, tmp_path, capsys):
    asked = []
    store = st.Store(backend="file", path=tmp_path / "credentials.json")
    rc = cli.main(["login", site, "--username", "u"], store=store, getpass_fn=lambda p: asked.append(p) or "pw")
    assert rc == 1 and asked == [] and not moodle.calls
    assert "https" in capsys.readouterr().err


@pytest.mark.parametrize("site", ["http://localhost:8000", "http://127.0.0.1/moodle", "http://[::1]:8080"])
def test_a_local_test_moodle_may_use_http(site):
    assert auth.normalise_site(site + "/") == site


# -- 8: other sites ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("url", ["https://evil.example/webservice/pluginfile.php/1/a.pdf",
                                 "https://moodle.example.ac.il.evil.example/pluginfile.php/1/a.pdf",
                                 "https://moodle.example.ac.il@evil.example/pluginfile.php/1/a.pdf",
                                 "http://moodle.example.ac.il/pluginfile.php/1/a.pdf"])
def test_the_client_never_sends_the_token_to_another_site(url, tmp_path):
    with respx.mock(assert_all_called=False) as router:
        router.get(url__regex=".*").mock(return_value=httpx.Response(200, content=b"x"))
        with pytest.raises(PermissionError):
            mc.MoodleClient("https://moodle.example.ac.il", TOKEN).download(url, tmp_path / "a.pdf")
        assert not router.calls


def test_site_match_ignores_letter_case_and_default_port():
    c = mc.MoodleClient("https://Moodle.Example.ac.il/moodle", TOKEN)
    assert c.is_site_url("https://moodle.example.ac.il:443/moodle/pluginfile.php/1/a.pdf")
    assert not c.is_site_url("https://moodle.example.ac.il/other/pluginfile.php/1/a.pdf")


def test_sync_reports_a_foreign_link_and_continues(tmp_path):
    class Real(StubClient):
        def download(self, fileurl, dest):
            if fileurl.startswith("https://evil.example"):
                return mc.MoodleClient(SITE, TOKEN).download(fileurl, dest)
            return super().download(fileurl, dest)

    client = Real()
    _slides(client)["fileurl"] = "https://evil.example/pluginfile.php/1/slides.pdf"
    report = sync.run_sync(client, 12, tmp_path)
    assert [e["rel_path"] for e in report["errors"]] == [SLIDES] and report["downloaded"] == 6


# -- 9: error messages ------------------------------------------------------------------------------------

def test_a_failed_calendar_export_hides_the_calendar_token(tools, moodle, tmp_path):
    moodle.get(url__startswith=f"{SITE}/calendar/").mock(return_value=httpx.Response(500))
    out = tools["export_calendar_ics"](str(tmp_path / "c.ics"))
    assert out["error"] == "transport" and CAL_TOKEN not in json.dumps(out) and "authtoken" not in json.dumps(out)


def test_connection_errors_hide_the_query_string(moodle, tmp_path):
    url = f"{SITE}/calendar/export_execute.php?authtoken={CAL_TOKEN}"
    moodle.get(url__startswith=f"{SITE}/calendar/").mock(side_effect=httpx.ConnectError(f"cannot reach {url}"))
    with pytest.raises(TransportError) as exc:
        mc.MoodleClient(SITE, TOKEN).fetch_text(url)
    assert CAL_TOKEN not in str(exc.value)


# -- 10: the private token --------------------------------------------------------------------------------

def test_the_private_token_is_never_stored(moodle, tmp_path):
    path = tmp_path / "credentials.json"
    cli._verify_and_store(SITE, {"token": TOKEN, "privatetoken": PRIVATE_TOKEN}, st.Store(backend="file", path=path),
                          httpx.Client())
    assert TOKEN in path.read_text() and PRIVATE_TOKEN not in path.read_text() and "privatetoken" not in path.read_text()


OLD = {"site": SITE, "token": TOKEN, "privatetoken": PRIVATE_TOKEN, "userid": 42, "username": "u", "created": "x"}


def test_an_old_file_entry_loses_its_private_token_when_read(tmp_path):
    path = tmp_path / "credentials.json"
    path.write_text(json.dumps({st.site_host(SITE): OLD}))
    creds = st.Store(backend="file", path=path).load(SITE)
    assert creds.token == TOKEN and PRIVATE_TOKEN not in path.read_text() and TOKEN in path.read_text()


def test_an_old_keychain_entry_loses_its_private_token_when_read(tmp_path, monkeypatch):
    from types import SimpleNamespace
    ring = {(st.KEYRING_SERVICE, st.site_host(SITE)): json.dumps(OLD)}
    monkeypatch.setattr(st, "keyring", SimpleNamespace(
        get_password=lambda s, h: ring.get((s, h)), set_password=lambda s, h, v: ring.__setitem__((s, h), v)))
    assert st.Store(path=tmp_path / "credentials.json").load(SITE).token == TOKEN
    assert PRIVATE_TOKEN not in str(ring) and TOKEN in str(ring)
