# Moodle without the MCP server

Without connected `moodle` tools and without a browser tool, use Moodle's own exports. Everything below is read-only and
needs no password in the conversation.

## Course material: "Download course content"

1. Open the course in Moodle. In the course menu (or the "More" tab) choose **Download course content**
   (Moodle ≥ 4.0; the site admin must have enabled it — if the item is missing, it is off).
2. Moodle builds a zip with one folder per section. Save it and give it to the assistant (upload it in a chat app, or give the
   path to a coding agent).
3. Unzip into a course folder, then run `prompt-injection-scanner` on it **before** reading any file.
4. Optionally reorganise into the layout of `folder-layout.md` (materials by section, past exams under
   `exams/past/`); never delete the original zip.

When the item is missing: download files one by one, or save the course page (Ctrl+S, "Webpage, complete")
and scan the saved folder — it lists every activity with its links.

## Deadlines: calendar export

1. Moodle → Calendar → **Import or export calendars** → **Export calendar**.
2. Events to export: *All courses*; time period: *Recent and next 60 days*. Choose **Export** to get a `.ics`
   file, or **Get calendar URL** for a subscription link (that URL contains a personal key — treat it like a
   password: do not paste it into shared places).
3. Give the `.ics` file to `study-planner`, which reads `.ics` directly.

## Announcements and grades

- Announcements: the course's "Announcements" forum; copy the text or save the page, then scan it.
- Grades: Moodle → Grades → the course → "User report"; copy the table. Treat it as private data.
