# project-ops

Autonomous maintenance bot for rajdeeppal01's projects (TrackrAI, Q, SecureOnboard, Visualize). Runs entirely on GitHub Actions — no local machine, no paid services. Reports to Discord or Slack.

## What it does

| Workflow | Schedule | Job |
|---|---|---|
| `daily-health` | 09:00 IST daily | Hits every live URL, verifies page content (not just HTTP 200). Alerts only on failure; "all healthy" ping on Mondays. |
| `weekly-deep` | Sunday 10:30 IST | Clones each repo, auto-detects stack (npm / python), runs install + build + test + lint. Failures are tracked on a single `ops:build-failure` issue — the first failure opens it, later runs append dated comments, and it closes itself once everything builds again. Also alerts chat, then posts a digest: open dep-update PRs, open issues, days since last commit. |
| `on-command` | on issue comment | Runs checks on demand when you comment `recheck` or `status` — see below. |

Dependency updates themselves are handled by **Renovate** (see setup) — it opens PRs on each project repo; policy is *propose, human merges*.

Lint is reported but never treated as a failure: style debt is not an outage, and re-filing it every week would train you to ignore the bot.

## On-demand commands

Discord is output-only — an incoming webhook cannot read replies. To trigger a check, comment on **any issue in this repo**:

| Comment | Does |
|---|---|
| `recheck` | Uptime + full clone/install/build/test. Posts results to the issue and Discord. |
| `status` | Uptime + activity digest (PRs, issues, staleness). Faster, no builds. |

The comment gets a 👀 reaction as acknowledgement, then the results land as an issue reply and a Discord message. Only `OWNER`/`MEMBER`/`COLLABORATOR` comments are honoured, since this is a public repo and anyone can comment.

## One-time setup

1. **Create this repo** under `rajdeeppal01/project-ops` and push these files.

2. **Notification webhook** — Discord or Slack, whichever you prefer. `checks/notify.py` detects the platform from the URL, so switching later means changing only this secret.

   **Discord** (simplest):
   - In your server: *Server Settings → Integrations → Webhooks → New Webhook*.
   - Pick the channel, click *Copy Webhook URL*.

   **Slack** (free tier is enough):
   - On https://api.slack.com/apps → *Create New App → From scratch*.
   - *Incoming Webhooks* → toggle On → *Add New Webhook to Workspace* → pick a channel → copy the `hooks.slack.com/services/...` URL.

   Then in this repo: *Settings → Secrets and variables → Actions → New repository secret*:
   - Name: `NOTIFY_WEBHOOK_URL`, Value: the webhook URL.

3. **Renovate** (dependency-update PRs on each project repo):
   - Install the [Renovate GitHub App](https://github.com/apps/renovate) on `trackrai`, `Q`, `secureonboard`, `visualize` (or "All repositories").
   - Merge the "chore: Configure Renovate" PR it opens on each repo — until then it files no dependency updates.

4. **First run**: *Actions → daily-health → Run workflow* to verify a message arrives.

## Adding a project

Append an entry to `projects.yaml` — name, repo, live URLs (+ expected text). Build commands are auto-detected; add a `build:` key only to override.

## Known limitation

Checks run from GitHub's network only, so region-specific outages are invisible.

Auth-gated pages need care. `health_check.py` probes with browser-like headers and a cookie jar, because Clerk's `auth.protect()` returns **404 by design** for a request that doesn't look like a page load — a plain `urllib` call reports a perfectly healthy protected route as down. This produced a false SecureOnboard outage on 2026-12-30. If a protected URL starts failing here but works in a browser, compare `curl -sS -H 'Sec-Fetch-Dest: document' -c jar -b jar -L <url>` against a bare request before assuming the app broke.

## Layout

```
projects.yaml            project registry (edit this)
checks/health_check.py   daily uptime + content checks
checks/build_check.py    weekly clone/install/build/test
checks/digest.py         weekly activity digest (PRs, issues, staleness)
checks/compose_report.py formats on-demand results for GitHub + Discord
checks/notify.py         Discord/Slack webhook poster (auto-detects platform)
```
