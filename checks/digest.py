#!/usr/bin/env python3
"""Weekly digest: for every project, gathers open PRs (Renovate/Dependabot),
open issues, and last commit from the GitHub API. Prints Slack mrkdwn text."""
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.github.com"


def gh(path):
    req = urllib.request.Request(API + path, headers={
        "User-Agent": "project-ops/1.0", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read())


def main():
    projects = yaml.safe_load((ROOT / "projects.yaml").read_text())["projects"]
    lines = [f"*Weekly project digest* — {datetime.now(timezone.utc):%a %d %b %Y}"]
    for p in projects:
        repo = p["repo"]
        try:
            prs = gh(f"/repos/{repo}/pulls?state=open&per_page=50")
            issues = [i for i in gh(f"/repos/{repo}/issues?state=open&per_page=50")
                      if "pull_request" not in i]
            commit = gh(f"/repos/{repo}/commits?per_page=1")[0]
        except Exception as e:
            lines.append(f"• *{p['name']}* — :warning: API error: {e}")
            continue
        bots = [pr for pr in prs if pr["user"]["login"].endswith("[bot]")]
        human_prs = [pr for pr in prs if not pr["user"]["login"].endswith("[bot]")]
        age_days = (datetime.now(timezone.utc) -
                    datetime.fromisoformat(commit["commit"]["committer"]["date"].replace("Z", "+00:00"))).days
        status = ":white_check_mark:" if not issues and not human_prs else ":eyes:"
        lines.append(
            f"• *{p['name']}* {status} — dep-update PRs: {len(bots)}, "
            f"open PRs: {len(human_prs)}, open issues: {len(issues)}, "
            f"last commit {age_days}d ago"
        )
        for issue in issues[:3]:
            lines.append(f"    - issue #{issue['number']}: {issue['title'][:70]}")
        if age_days > 30:
            lines.append(f"    - :zzz: no commits in {age_days} days")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
