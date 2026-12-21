# Connecting to Moodle: the order to try

Try each way in order and stop at the first one that works. Never ask for the Moodle password or a token, at
any step.

## 1. The `moodle` server is already connected

The `moodle_status` tool exists → call it and continue with the SKILL.md workflow. `logged_in: false` →
step 3's login, then reconnect.

## 2. Moodle in the student's own browser (no token, nothing to install)

A browser tool is available (Claude in Chrome, or the app's built-in browser) → follow `via-browser.md`. The
student signs in to Moodle in that browser themselves; it works with SSO, and the same way for Canvas and
Blackboard. This is the default for claude.ai on the web and the desktop app.

## 3. Set the server up (a coding agent or desktop app with a shell on the student's computer)

Only when there is no browser tool, or the student asks for the server (it keeps a manifest of what changed
between syncs). Needs a shell on the student's own computer (Claude Code, Codex, Gemini CLI, or a desktop app
linked to the computer). Run, from this skill folder:

```
python3 scripts/setup_check.py --url <the student's Moodle URL> --json
```

`mcp_possible: false` → the server is not bundled here; go to 4. Otherwise do the `steps` in order:

- **install-uv** (`run_by: assistant`, `needs_consent: true`): ask once, in one sentence, naming what is
  installed and from where ("install uv, the Python runner the Moodle server needs, from astral.sh?"). Run
  the command only after a clear yes. No → go to 4.
- **login** (`run_by: student`): give the command exactly as printed for the student to run in **their own
  terminal**. Never run it yourself and never type into it: it asks for the password (or opens the
  university's SSO page) and keeps only a token in the keychain.
- **reconnect** (`run_by: student`): reload the agent's MCP servers (`/mcp` in Claude Code) or restart the app; then back to 1.

The login fails with "web services are not enabled" or "service not available" → the university has not
enabled Moodle's mobile service; go to 4.

## 4. Moodle's own exports

No browser tool and no server (for example in a phone app) → `without-mcp.md`: the student downloads the course
zip and the calendar `.ics` themselves and hands them over.
