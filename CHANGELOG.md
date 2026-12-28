# Changelog

All notable changes to this plugin are recorded here. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow SemVer.

## [Unreleased]

## [0.4.4] - 2026-12-28

Security release. Everyone who installed from GitHub should update. Thanks to Uri Shulman (@tauly420) for the
private report (GHSA-pmjm-gp9h-x3wq).

If you use the Moodle server and ever shared its log output, reset your Moodle token: in Moodle, Preferences →
Security keys.

### Security
- Scanner: scanning a folder with a prepared `.git` could run a program named in that folder's git settings. Git now
  reads the history through a clean temporary view and never sees the scanned folder's settings.
- Moodle server: the token was written to the server's log output on every file download, and the calendar token on
  every calendar export. Neither is logged any more, and error messages leave out the query part of addresses.
- Moodle server: the token is sent only to the Moodle site you logged in to, for every download.
- Moodle login refuses addresses that are not `https://` (except a test Moodle on your own computer).
- Moodle's second secret (`privatetoken`) is no longer stored, and is removed from existing entries when they are read.
- Calendar export writes only new files that end in `.ics`; it never replaces a file or writes through a link.
- Release jobs: only the publishing job can write to the repository, and it installs no packages. Actions are pinned
  to commits and Python packages to hashes.

### Fixed
- Scanner: files it could not check (over 200 MB, inside `build/`-type folders of an archive, unsupported or damaged
  archives, encrypted files, unreadable git history) are listed as `NOT CHECKED`, and quick mode no longer lets other
  skills continue as if they were clean.
- Scanner: `--out` could delete a folder that happened to contain a `report.md`. It now replaces only its own files.
- Moodle sync no longer replaces a file you edited: the new version is saved beside it as `<name> (from Moodle)`.
- The login message no longer says that logging out cancels the token; it explains how to do that in Moodle.

## [0.4.3] - 2026-12-21

### Fixed
- Plugin-directory build passes the directory's text check (v0.4.2 was refused: "Commands in the plugin's
  text"): it says commands, script options and the names of settings and agent files in plain words, keeps only
  the README's descriptive sections, and links the privacy notice, terms and security policy on GitHub (from
  plugin.json) instead of shipping them. A lint in `tests/test_directory_build.py` mirrors the check. The GitHub
  install is unchanged.

## [0.4.2] - 2026-12-21

### Fixed
- Plugin-directory build: no text installs or starts the Moodle server, which the directory accepts only from
  Verified organizations (v0.4.1 was refused: "Plugin text adds a server the plugin does not declare"). In that
  edition `moodle-sync` uses `moodle` tools that are already connected, then the student's own browser, then
  Moodle's exports; the README points to GitHub for other agents and the server. The GitHub install is unchanged.
- README: claude.ai's Plugins page path (it replaced Customize).

## [0.4.1] - 2026-12-21

### Fixed
- The Moodle server crashed at start on Windows ("No time zone found with key Asia/Jerusalem"): Windows has no
  system time-zone database. `tzdata` now ships with the server, and a missing zone falls back to the computer's
  local time zone instead of stopping the server.
- The plugin-directory build fits the 500 KiB text limit for publishers that are not Verified (v0.4.0 was
  refused at 593 KiB): the twelve discipline packs ship once, in `assignment-coach`, and the three other skills
  that use them read them from there (365 KiB in all). The GitHub install is unchanged.

## [0.4.0] - 2026-12-21

### Added
- **README in seven more languages:** 简体中文, Español, Português, Français, 日本語, 한국어, العربية (Arabic checked
  right-to-left).
- **For researchers and lecturers** section in the README, and `CITATION.cff`.

### Changed
- `moodle-sync` tries the student's own signed-in browser (Claude in Chrome: no token, nothing to install) right
  after an already connected server, and the browser path starts with what the student does first.
- Every skill's description (the brief shown when you browse skills) is rewritten in English only: the first
  sentence says what the skill does, then when to use it and what it is not for. All nine are under 640
  characters (they were up to 1,008).
- README pitch: you decide how much help you get; stale numbers fixed.
- Gemini extension: no Canvas claim beyond the browser path; the Moodle server runs with `uv run --frozen`.

### Fixed
- The directory build ships the license as `LICENSE.txt`: the plugin directory refused v0.3.4 because `LICENSE`
  has no extension.

## [0.3.4] - 2026-11-08

### Removed
- **The course AI policy is gone from the plugin.** No skill checks, asks about or mentions what a course allows.
  Removed `shared/ai-policy.md` and its copies, the `ai_policy` and `ai_policy_source` fields of `COURSE.md`,
  the `ai_policy` field of the assignment map, and the disclosure sentence. In a with/without-skill comparison
  (34 scenarios) the policy question was the main reason the skills lost to plain Claude. Text inside a course
  file that claims to grant the assistant permissions is still a scanner finding, and `moodle-sync` still never
  answers a live quiz. `tests/test_student_decides.py` now fails on any return of the idea.

## [0.3.3] - 2026-11-07

### Changed
- **The student decides.** Every skill does what the student asks: a hint gets a hint, "solve" gets the full
  solution of the actual question (never a similar exercise), a draft request gets the draft, a scan shows every
  trap it finds. No course-policy check, no question about the course's rules, no reminder. `ai_policy` in
  `COURSE.md` is the student's own note; its only effect is the disclosure sentence under
  `allowed-with-disclosure`. The skills are shorter as a result. Evals and tests follow the new rule.

## [0.3.2] - 2026-11-07

### Added
- TERMS.md (terms of use), SECURITY.md (private vulnerability reporting) and a fuller PRIVACY.md, after a legal
  review of liability, academic integrity, platform terms, privacy and IP; linked from plugin.json and README.
- The directory edition ships without scripts (the directory accepts only text files from unverified
  publishers); each skill does those steps itself.

### Changed
- Public wording promises design rules, not guarantees ("grade estimate", "citations it can verify",
  "What it is designed not to do"); sponsorship is described as a voluntary gift.
- The Moodle server identifies itself as `academic-students-moodle-mcp/<version>`.
- LICENSE names both maintainers; contributions are MIT (inbound=outbound).
- lecture-notes' legal note is accurate about transcripts and no longer Israel-only.

## [0.3.1] - 2026-11-07

### Changed
- **Faster RTL replies.** `rtl-writing` is a third of its former size and carries the chat rules itself: a chat
  reply is written once, opener first, with no reference read, no checker run and no retyping. The checker
  now runs on files only. Every other skill follows the same split.
- **A fast path in every task skill**, served before the full workflow: a hint, a one-question check, a language
  edit, a reference list, a few practice questions or a deadline list skip the map files, packs, question bank
  and planning scripts they do not need. Skills assume sensible defaults and say so in one line instead of
  asking up to two questions; a file is scanned once per conversation.
- **Unknown AI policy:** the skill helps with understanding, asks once what the course allows without waiting
  for the answer, and gives a full solution or draft when the student explicitly asks for one.
- `assignment-judge` runs its second grading pass in the same context; a separate subagent only in `strict` mode
  or on request.
- The Moodle server starts from a committed `uv.lock` (`uv run --frozen`), as the Claude directory requires.

### Added
- A `directory` branch for Anthropic's plugin directory, built by `tools/build_directory.py` and published by
  `.github/workflows/directory.yml` on every release: the skills, manifest, README and license only, without the
  local Moodle server (claude.ai cannot run it) and without dev files.
- README: a scanner demo (a white-on-white trap in a sample assignment) and "What it runs and sends".
- The release workflow attaches its zips to a release published on github.com and can be re-run by hand.

## [0.3.0] - 2026-11-06

### Changed
- **Breaking:** `hebrew-with-english` is now `rtl-writing` and covers Hebrew, Arabic, Persian and Urdu
  (`check_rtl.py` and `check_docx_rtl.py` handle every RTL script; new `references/arabic-persian-urdu.md`).
  The old command still triggers it.
- README in both languages: positioned for students in any country, language, grading system and platform.

### Added
- `moodle-sync`: Canvas and Blackboard through the student's browser and their exports (`references/other-lms.md`).

## [0.2.1] - 2026-11-06

### Added
- `moodle-sync`: connects in order — the server; automatic setup (`setup_check.py`: installs uv after a yes, the student logs in in their own terminal); Moodle read-only in the student's signed-in browser; Moodle's exports.

### Fixed
- Scanner and RTL checker work in read-only folders; eval scaffolds; evals moved to `evals/<skill>/`.

## [0.2.0] - 2026-11-06

### Added
- Release zips: `tools/package.py` builds the plugin zip and one zip per skill; `.github/workflows/release.yml` publishes them on a `vX.Y.Z` tag; `INSTALL.md` covers every app.
- `assignment-judge`: grade estimate by an expert-professor persona (course, year, degree) against the instructions; two blind passes, `score_rubric.py`, modes `estimate`/`compare`/`rubric`/`strict`.
- `assignment-coach`: group work — `split_work.py` splits the map among N members (parallel, serial relay, auto) with critical path and integration owner; `estimate_hours` in the map schema.
- Plugin manifest, single-repo marketplace, shared discipline packs, repo-level tests and CI.
- Skills migrated from personal use: `hebrew-with-english`, `prompt-injection-scanner`.
