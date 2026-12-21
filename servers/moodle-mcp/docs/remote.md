# Moodle on claude.ai, on the web and the phone

The local Moodle server runs only where Claude can start programs on your computer (Claude Code, the desktop
app). To use Moodle from claude.ai in a browser or from the Claude phone app, run the same read-only server on
a free host **under your own account**, and add it to Claude as a custom connector. It takes about 15 minutes,
once.

The project runs no shared server: your token lives only in your own host's settings.

## What you get, and what you don't

- The same read-only tools: courses, course contents, assignments and due dates, upcoming events, grades,
  forum announcements, notifications, quiz open and close times.
- No file downloads from the phone: tools that save files are left out remotely (the files would land on the
  host, not on your phone). Claude names the file and its Moodle page; open it there.
- Nothing that writes to Moodle: no submissions, no quiz attempts, no posts. The function list is pinned by a test.

## 1. Get a Moodle token (never your password)

Pick one:

- **In Moodle:** your profile menu → **Preferences** → **Security keys** → copy the key of
  **Moodle mobile web service**. No such row? Sign in once with the official Moodle app on your phone, then
  look again.
- **On a computer:** log in with the local command (the password is typed in your terminal only), then write the
  token into a private file:

  ```
  moodle-mcp login https://moodle.your-university.ac.il
  moodle-mcp export-env https://moodle.your-university.ac.il --out moodle.env
  ```

  `moodle.env` holds `MOODLE_SITE` and `MOODLE_TOKEN`. Copy the two values into the host (step 2), then delete
  the file. The command never prints the token.

Your university may have Moodle's mobile service turned off. Then there is no token; use the browser path
instead (Claude in Chrome on a computer).

## 2. Deploy for free

**Render (one click):** open
[render.com/deploy?repo=https://github.com/Noam-Marom/academic-students](https://render.com/deploy?repo=https://github.com/Noam-Marom/academic-students),
sign in, and fill in:

| Setting | Value |
|---|---|
| `MOODLE_SITE` | your Moodle address, e.g. `https://moodle.your-university.ac.il` |
| `MOODLE_TOKEN` | the token from step 1 |
| `MCP_API_KEY` | filled in for you with a random value; copy it from the service's **Environment** page |

The blueprint (`render.yaml`) uses the **free** plan and checks `/healthz`. A free service sleeps after a
while without requests; the first request after that can take about a minute. If Claude reports a timeout,
ask again.

**Any other host** that builds a Dockerfile and serves HTTPS on port 443 works too: build context
`servers/moodle-mcp`, the three variables above as secrets, health check `/healthz`.

Check it: open `https://<your-service>.onrender.com/healthz` → `{"ok": true}`.

## 3. Add it to Claude

claude.ai → **Plugins** (or **Settings → Connectors**) → **Add custom connector**:

- **URL:** `https://<your-service>.onrender.com/mcp`
- **Authentication:** API key, sent as `Authorization: Bearer <key>`; paste your `MCP_API_KEY`.

Free plans can add one custom connector. The connector belongs to your account and its requests come from
Anthropic's cloud, so it is not tied to one device; check Anthropic's
[custom connector guide](https://support.claude.com/en/articles/11175166-getting-started-with-custom-connectors-using-remote-mcp)
for which apps currently list custom connectors. Then say "what's due this week on Moodle?" or `/moodle-sync`.

## Privacy and safety

- **Your password is never involved**: never paste it into a chat, a host or a file.
- The token sits in your host's secret settings. Whoever controls that host account could read it, so use a
  strong password and two-step sign-in there.
- Every request to `/mcp` needs the `Bearer` key; without it the server answers 401. Keep the key private.
- To revoke the token at any time: Moodle → Preferences → Security keys → reset the mobile key, then delete the service.
- The server is read-only toward Moodle and keeps nothing: no logs of course data, no files.
