#!/usr/bin/env python3
"""Daily uptime check: hits every URL in projects.yaml, verifies content,
prints a JSON report on stdout. Exit 1 if anything is down."""
import http.cookiejar
import json
import sys
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
TIMEOUT = 20

# Auth-gated apps only treat a request as a page load if it looks like one.
# Clerk's auth.protect() answers a bare non-document request with 404 by
# design, and its handshake needs a cookie jar to settle — so probing with
# urllib's defaults reports a perfectly healthy protected route as down.
BROWSER_HEADERS = {
    "User-Agent": ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 "
                   "project-ops-healthcheck/1.0"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
}


def make_opener():
    """One jar for the whole run: cookies are domain-scoped, and reusing the
    jar lets an auth handshake complete instead of looping."""
    return urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
    )


def check(url, expect, op):
    req = urllib.request.Request(url, headers=BROWSER_HEADERS)
    try:
        with op.open(req, timeout=TIMEOUT) as resp:
            body = resp.read(200_000).decode("utf-8", "replace")
            status = resp.status
    except Exception as e:
        return {"ok": False, "status": None, "error": f"{type(e).__name__}: {e}"}
    if expect and expect not in body:
        return {"ok": False, "status": status,
                "error": f"body missing expected text {expect!r} (possible error page)"}
    return {"ok": True, "status": status, "error": None}


def main():
    projects = yaml.safe_load((ROOT / "projects.yaml").read_text())["projects"]
    op = make_opener()
    report = []
    for p in projects:
        for target in p.get("urls", []):
            result = check(target["url"], target.get("expect", ""), op)
            report.append({"project": p["name"], "url": target["url"], **result})
    print(json.dumps(report, indent=2))
    sys.exit(0 if all(r["ok"] for r in report) else 1)


if __name__ == "__main__":
    main()
