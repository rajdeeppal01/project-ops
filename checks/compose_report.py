#!/usr/bin/env python3
"""Compose an on-demand check report in two formats.

Reads whatever result files exist (health.json, build.json, digest.txt) and
writes issue_body.md (GitHub markdown) plus notify_body.txt (Slack mrkdwn,
which checks/notify.py converts for Discord).

Command comes from the CMD env var: 'full' or 'quick'.
"""
import json
import os

CMD = os.environ.get("CMD", "quick")
TITLE = "Full recheck" if CMD == "full" else "Status check"


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def main():
    gh, sl = [f"### {TITLE}"], [f"*{TITLE}*"]

    health = load("health.json", [])
    if health:
        gh.append("\n**Uptime**")
        sl.append("*Uptime*")
        for r in health:
            if r["ok"]:
                gh.append(f"- ✅ **{r['project']}** — HTTP {r['status']} — {r['url']}")
                sl.append(f"• *{r['project']}* :white_check_mark: HTTP {r['status']} <{r['url']}>")
            else:
                gh.append(f"- ❌ **{r['project']}** — {r['error']} — {r['url']}")
                sl.append(f"• *{r['project']}* :x: {r['error']} <{r['url']}>")

    if CMD == "full":
        build = load("build.json", [])
        if build:
            gh.append("\n**Builds**")
            sl.append("*Builds*")
            for r in build:
                ok = r["ok"]
                failed, warned = r.get("failed", []), r.get("warnings", [])
                detail, sdetail = "", ""
                if failed:
                    detail += f" — failed: {', '.join(failed)}"
                    sdetail += f" — FAILED: {', '.join(failed)}"
                if warned:
                    detail += f" — warnings: {', '.join(warned)}"
                    sdetail += f" — :warning: {', '.join(warned)}"
                gh.append(f"- {'✅' if ok else '❌'} **{r['project']}**{detail}")
                sl.append(f"• *{r['project']}* "
                          f"{':white_check_mark:' if ok else ':x:'}{sdetail}")

    if CMD == "quick" and os.path.exists("digest.txt"):
        txt = open("digest.txt", encoding="utf-8").read().strip()
        if txt:
            gh.append("\n**Activity**\n```\n" + txt + "\n```")
            sl.append(txt)

    with open("issue_body.md", "w", encoding="utf-8") as f:
        f.write("\n".join(gh) + "\n")
    with open("notify_body.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(sl) + "\n")


if __name__ == "__main__":
    main()
