"""Remote mode: `moodle-mcp serve --http` on a host the student deploys, used as a claude.ai custom connector
(web and phone). Credentials come from environment variables, every request needs the bearer key, and no tool
writes to the host's disk."""
from __future__ import annotations

import os
import pathlib
import stat

import pytest

httpx = pytest.importorskip("httpx")
pytest.importorskip("mcp")
pytest.importorskip("starlette")

from starlette.testclient import TestClient  # noqa: E402

from moodle_mcp import cli, remote  # noqa: E402
from moodle_mcp.server import build_server  # noqa: E402
from moodle_mcp.store import Credentials, Store  # noqa: E402

from moodle_fixtures import SITE, TOKEN  # noqa: E402

KEY = "k" * 40
ENV = {"MOODLE_SITE": SITE, "MOODLE_TOKEN": TOKEN, "MCP_API_KEY": KEY}
SERVER_DIR = pathlib.Path(__file__).resolve().parents[1]
REPO = SERVER_DIR.parents[1]
INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                   "clientInfo": {"name": "test", "version": "0"}}}
HEADERS = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}


@pytest.mark.parametrize("missing", ["MOODLE_SITE", "MOODLE_TOKEN", "MCP_API_KEY"])
def test_config_names_each_missing_variable(missing):
    env = {k: v for k, v in ENV.items() if k != missing}
    assert any(missing in p for p in remote.check_config(env))


def test_config_refuses_a_short_api_key_and_accepts_a_full_one():
    assert any("32" in p for p in remote.check_config({**ENV, "MCP_API_KEY": "short"}))
    assert remote.check_config(ENV) == []


def test_env_client_reads_site_and_token_from_the_environment_only():
    client = remote.env_client_factory(ENV)()
    assert client.site == SITE and client.token == TOKEN


def test_remote_server_has_no_tool_that_writes_to_the_hosts_disk():
    local = build_server(client_factory=lambda: None).tools
    far = build_server(client_factory=lambda: None, remote=True).tools
    assert remote.REMOTE_EXCLUDED == {"download_file", "export_calendar_ics", "sync_course"}
    assert remote.REMOTE_EXCLUDED <= set(local)
    assert not remote.REMOTE_EXCLUDED & set(far)
    assert {"list_assignments", "get_upcoming_events", "get_grades", "list_courses"} <= set(far)


@pytest.fixture
def app_client():
    server = build_server(client_factory=remote.env_client_factory(ENV), remote=True)
    with TestClient(remote.http_app(server, KEY)) as c:
        yield c


def test_health_check_needs_no_key(app_client):
    assert app_client.get("/healthz").status_code == 200


@pytest.mark.parametrize("auth", [None, "Bearer wrong-key", f"Basic {KEY}", KEY])
def test_requests_without_the_right_bearer_key_are_refused(app_client, auth):
    headers = dict(HEADERS, **({"Authorization": auth} if auth else {}))
    r = app_client.post("/mcp", json=INIT, headers=headers)
    assert r.status_code == 401
    assert TOKEN not in r.text and KEY not in r.text


def test_the_right_key_reaches_the_mcp_server(app_client):
    r = app_client.post("/mcp", json=INIT, headers=dict(HEADERS, Authorization=f"Bearer {KEY}"))
    assert r.status_code == 200, r.text
    assert "moodle" in r.text


def test_serve_http_refuses_to_start_on_bad_config(capsys, monkeypatch):
    for k in ENV:
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("MOODLE_TOKEN", TOKEN)
    code = cli.main(["serve", "--http"], run_fn=lambda *a, **k: pytest.fail("must not start"))
    err = capsys.readouterr().err
    assert code == 2 and "MCP_API_KEY" in err and TOKEN not in err


def test_serve_http_starts_on_the_port_the_host_gives(monkeypatch):
    for k, v in ENV.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setenv("PORT", "10000")
    seen = {}
    code = cli.main(["serve", "--http"], run_fn=lambda app, host, port: seen.update(host=host, port=port))
    assert code == 0 and seen == {"host": "0.0.0.0", "port": 10000}


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr("moodle_mcp.store.keyring", None)
    s = Store(backend="file", path=tmp_path / "credentials.json")
    s.save(Credentials(site=SITE, token=TOKEN, privatetoken=None, userid=7, username="student01",
                       created="2026-12-21T10:00:00+02:00"))
    return s


def test_export_env_writes_a_private_file_and_never_prints_the_token(store, tmp_path, capsys):
    out = tmp_path / "moodle.env"
    code = cli.main(["export-env", SITE, "--out", str(out)], store=store)
    printed = capsys.readouterr()
    assert code == 0
    assert out.read_text() == f"MOODLE_SITE={SITE}\nMOODLE_TOKEN={TOKEN}\n"
    assert stat.S_IMODE(os.stat(out).st_mode) == 0o600
    assert TOKEN not in printed.out + printed.err


def test_export_env_never_overwrites(store, tmp_path, capsys):
    out = tmp_path / "moodle.env"
    out.write_text("keep me")
    assert cli.main(["export-env", SITE, "--out", str(out)], store=store) == 1
    assert out.read_text() == "keep me"
    assert TOKEN not in "".join(capsys.readouterr())


def test_export_env_without_a_login_says_how_to_log_in(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr("moodle_mcp.store.keyring", None)
    empty = Store(backend="file", path=tmp_path / "none.json")
    assert cli.main(["export-env", SITE, "--out", str(tmp_path / "x.env")], store=empty) == 1
    assert "moodle-mcp login" in capsys.readouterr().err


def test_dockerfile_runs_the_locked_server_as_a_normal_user():
    text = (SERVER_DIR / "Dockerfile").read_text()
    assert "uv sync --frozen" in text and "\nUSER " in text
    assert '"serve", "--http"' in text


def test_render_blueprint_keeps_secrets_out_of_the_repo():
    yaml = pytest.importorskip("yaml")
    bp = yaml.safe_load((REPO / "render.yaml").read_text())
    svc = bp["services"][0]
    assert svc["plan"] == "free" and svc["healthCheckPath"] == "/healthz"
    env = {e["key"]: e for e in svc["envVars"]}
    assert env["MOODLE_SITE"]["sync"] is False and env["MOODLE_TOKEN"]["sync"] is False
    assert env["MCP_API_KEY"].get("generateValue") is True


def test_remote_server_tells_the_student_how_to_fix_a_token_on_the_host():
    server = build_server(client_factory=remote.env_client_factory(ENV), remote=True)
    assert "MOODLE_TOKEN" in server.instructions and "terminal" not in server.instructions
    remote_hint = remote.REMOTE_HOW_TO_LOGIN
    assert "MOODLE_TOKEN" in remote_hint and "password" not in remote_hint.lower().replace("never a password", "")


def test_a_websocket_never_reaches_the_app_without_the_key():
    import asyncio
    reached, sent = [], []

    async def app(scope, receive, send):
        reached.append(scope["type"])

    async def send(msg):
        sent.append(msg)

    async def receive():
        return {"type": "websocket.connect"}

    asyncio.run(remote.BearerAuth(app, KEY)({"type": "websocket", "path": "/mcp", "headers": []}, receive, send))
    assert reached == [] and sent and sent[0]["type"] == "websocket.close"
