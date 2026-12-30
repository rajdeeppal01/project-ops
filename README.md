# project-ops

Autonomous maintenance bot for rajdeeppal01's projects (TrackrAI, Q, SecureOnboard, Visualize). Runs entirely on GitHub Actions — no local machine, no paid services. Reports to Slack.

## What it does

| Workflow | Schedule | Job |
|---|---|---|
| `daily-health` | 09:00 IST daily | Hits every live URL, verifies page content (not just HTTP 200). Slack alert only on failure; "all healthy" ping on Mondays. |
| `weekly-deep` | Sunday 10:30 IST | Clones each repo, auto-detects stack (npm / python), runs install + build + test + lint. Failures → GitHub issue with logs + Slack. Then posts a digest: open dep-update PRs, open issues, days since last commit. |

Dependency updates themselves are handled by **Renovate** (see setup) — it opens PRs on each project repo; policy is *propose, human merges*.

## One-time setup

1. **Create this repo** under `rajdeeppal01/project-ops` and push these files.

2. **Slack webhook** (free tier is enough):
   - In your Slack workspace: *Apps → Incoming Webhooks → Add to Slack*, pick a channel (e.g. `#project-ops`).
   - Copy the webhook URL.
   - In this repo: *Settings → Secrets and variables → Actions → New repository secret*:
     - Name: `SLACK_WEBHOOK_URL`, Value: the webhook URL.

3. **Renovate** (dependency-update PRs on each project repo):
   - Install the [Renovate GitHub App](https://github.com/apps/renovate) on `trackrai`, `Q`, `secureonboard`, `visualize` (or "All repositories").
   - Done — it opens grouped dep PRs automatically within a day.

4. **First run**: *Actions → daily-health → Run workflow* to verify Slack messages arrive.

## Adding a project

Append an entry to `projects.yaml` — name, repo, live URLs (+ expected text). Build commands are auto-detected; add a `build:` key only to override.

## Known limitation

Checks run from GitHub's network only, so region-specific outages are invisible. Observed on 2026-12-30: `secureonb.vercel.app` returned 200 to Actions runners while returning 404 on a residential connection in India. If a demo "works" here but users report it broken, suspect DNS/edge routing or Vercel deployment protection rather than the app.

## Layout

```
projects.yaml            project registry (edit this)
checks/health_check.py   daily uptime + content checks
checks/build_check.py    weekly clone/install/build/test
checks/digest.py         weekly activity digest (PRs, issues, staleness)
checks/notify_slack.sh   Slack webhook poster
```
