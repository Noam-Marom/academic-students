# Web and Phone, Short Commands, Translations: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Make the plugin usable from claude.ai on the web and the phone (a free remote Moodle connector and a
clear browser path), give every skill a short slash command, add README translations and a section for
academics, and fix the file that got the directory submission refused.

**Architecture:** The Moodle server gains an HTTP mode (`moodle-mcp serve --http`) for a free host the student
deploys under their own account: credentials from environment variables, bearer-key auth, and only tools that
make sense remotely (no tool writes to the host's disk). Commands are plain `commands/*.md` files that route to a
skill. Translations are full copies of `README.md` with the same sections.

**Tech Stack:** Python 3.10+ (stdlib, `mcp` 2.3 / Starlette / uvicorn already in `uv.lock`), pytest, Docker,
Render blueprint, Markdown.

**Spec:** owner's request of 2026-12-21 (this conversation) + `CLAUDE.md` invariants +
`docs/superpowers/specs/2026-11-02-academic-students-plugin-design.md`.

## Global Constraints

- TDD: failing test first for every code or contract change.
- Never store, log, echo or accept a password; a token is never printed to the screen.
- Moodle stays read-only: the function allowlist in `client.py` is unchanged.
- The remote server is deployed by the student on their own account; the project runs no shared server.
- Directory edition: only `.md .txt .json .yaml .yml` + the icon; no file without an extension.
- Command files: frontmatter key `description` only.
- RTL documents (Hebrew, Arabic) pass `check_rtl.py` with 0 errors.
- No paid model runs.

## Review Focus

1. Remote server started without `MCP_API_KEY` or with a short one → must refuse to start (Task 3).
2. A request with no or a wrong bearer key → 401, no tool runs (Task 3).
3. A tool that writes to disk exposed remotely → must be absent in remote mode (Task 3).
4. `export-env` run twice or onto an existing file → must not overwrite or print the token (Task 3).
5. A translation drifting from the English README sections → parity test fails (Task 6).

---

### Task 1: Directory build ships `LICENSE.txt`

- Files: `tools/build_directory.py`, `editions`-free; `tests/test_directory_build.py`.
- Test: the build has `LICENSE.txt` (same bytes as `LICENSE`), no `LICENSE`, and every file has an allowed suffix
  (the exemption for `LICENSE` is removed).
- Commit: `fix(directory): ship the license as LICENSE.txt (the portal refuses files without an extension)`

### Task 2: Short slash commands

- Files: create `commands/{solve,hint,check,grade,write,cite,exam,notes,plan,moodle,scan,rtl}.md`;
  `tools/build_directory.py` and `tools/package.py` include `commands/`; test `tests/test_commands.py`.
- Each command: frontmatter `description` only; body ≤ 12 lines; names the skill it routes to and the mode;
  passes `$ARGUMENTS`.
- Tests: every command file exists with only `description`; each names an existing skill; directory build and
  plugin zip contain `commands/`; README lists every command.
- Commit: `feat(commands): short slash commands for every skill`

### Task 3: Remote Moodle server

- Files: `servers/moodle-mcp/src/moodle_mcp/remote.py` (new), `cli.py` (`serve --http`, `export-env`),
  `server.py` (`build_server(..., remote=False)`), `servers/moodle-mcp/Dockerfile`, `render.yaml` (repo root),
  tests `servers/moodle-mcp/tests/test_remote.py`.
- Interfaces:
  - `env_client_factory(env: Mapping[str, str]) -> Callable[[], MoodleClient]` (reads `MOODLE_SITE`, `MOODLE_TOKEN`).
  - `build_server(client_factory=None, store=None, remote: bool = False)`; remote omits `download_file`,
    `export_calendar_ics`, `sync_course`.
  - `check_config(env) -> list[str]` (problems; empty = ok; `MCP_API_KEY` ≥ 32 chars).
  - `http_app(server, api_key: str) -> ASGI app` (bearer check, constant-time, 401 otherwise; `/healthz` open).
  - CLI: `moodle-mcp serve --http [--host H] [--port P]` (port default `$PORT` or 8000);
    `moodle-mcp export-env <site> --out FILE` (0600, refuses to overwrite, prints no token).
- Commit: `feat(moodle-mcp): remote HTTP mode for claude.ai on the web and phone, with a free Render blueprint`

### Task 4: moodle-sync connects from the web and the phone

- Files: `skills/moodle-sync/references/connect.md`, `references/via-browser.md`, `servers/moodle-mcp/docs/remote.md`.
- Tests: connect.md names the remote connector path before the browser path; via-browser.md has a "Before you
  start" block telling the student to sign in to Moodle in Chrome first; remote.md covers token, deploy, connect.
- Commit: `docs(moodle-sync): remote connector and a clearer browser path`

### Task 5: README: web and phone, commands, academics; CITATION.cff

- Files: `README.md`, `README.he.md`, `CITATION.cff`, `tests/test_readme_demo.py`.
- Tests: README has "## Use it on the web and your phone", "## For researchers and lecturers", a commands table,
  `CITATION.cff` parses with title/authors/license/repository; no "asks at most two questions", no "740+".
- Commit: `docs(readme): web and phone, short commands, a section for academics, CITATION.cff`

### Task 6: README translations

- Files: `README.{zh-CN,es,pt-BR,fr,ja,ko,ar}.md`, language bar in every README, `tests/test_translations.py`.
- Tests: each exists, same `## ` count as README.md, links to README.md, README.md links to it; Arabic passes
  `check_rtl.py`.
- Commit: `docs(i18n): README in seven more languages`

### Task 7: Release 0.4.0

- Files: `.claude-plugin/plugin.json`, `gemini-extension.json`, `CHANGELOG.md`, `CLAUDE.md` status.
- Test: full suite, server suite, `claude plugin validate .`.
- Commit: `release: 0.4.0`
