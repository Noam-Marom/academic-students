# Connecting to Moodle: the order to try

Try each way in order and stop at the first one that works. Never ask for the Moodle password, at any step.

## 1. The `moodle` server is already connected

The `moodle_status` tool exists → call it and continue with the SKILL.md workflow. `logged_in: false` →
the login step below, then reconnect.

## 2. Set the server up (a coding agent or desktop app with a shell on the student's computer)

Needs a shell on the student's own computer (a coding agent's terminal — Claude Code, Codex, Gemini CLI — or a desktop app linked to the
computer). Run, from this skill folder:

```
python3 scripts/setup_check.py --url <the student's Moodle URL> --json
```

`mcp_possible: false` → the server is not bundled here; go to 3. Otherwise do the `steps` in order:

- **install-uv** (`run_by: assistant`, `needs_consent: true`): ask once, in one sentence, naming what is
  installed and from where ("install uv, the Python runner the Moodle server needs, from astral.sh?"). Run
  the command only after a clear yes. No → go to 4.
- **login** (`run_by: student`): give the command exactly as printed for the student to run in **their own
  terminal**. Never run it yourself and never type into it: it asks for the password (or opens the
  university's SSO page) and keeps only a token in the keychain.
- **reconnect** (`run_by: student`): reload the agent's MCP servers (`/mcp` in Claude Code) or restart the app; then back to 1.

The login fails with "web services are not enabled" or "service not available" → the university has not
enabled Moodle's mobile service; go to 4 (a remote connector needs that service too).

## 3. Remote connector (claude.ai on the web or the phone)

No shell and no `moodle` tools, and the student wants Moodle from a browser tab or the phone app → tell them,
in two sentences, that they can deploy the same read-only server for free under their own account and add it as
a custom connector, and link the guide:
https://github.com/Noam-Marom/academic-students/blob/main/servers/moodle-mcp/docs/remote.md
(token from Moodle → Preferences → Security keys, one-click Render deploy, then **Add custom connector**). Never
ask for the token or the password in the chat. Right now, continue with 4 when a browser tool is available.

## 4. Moodle in the student's browser

When the server cannot run (a chat app on the web, a skill uploaded alone, uv declined, mobile service off)
and a browser tool is available (a browser extension or the app's built-in browser) → follow
`via-browser.md`.

## 5. Moodle's own exports

No browser tool either → `without-mcp.md`: the student downloads the course zip and the calendar `.ics`
themselves and hands them over.
