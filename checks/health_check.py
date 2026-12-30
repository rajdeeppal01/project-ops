#!/usr/bin/env python3
"""Daily uptime check: hits every URL in projects.yaml, verifies content,
prints a JSON report on stdout. Exit 1 if anything is down."""
import json
import sys
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
TIMEOUT = 20


def check(url, expect):
    req = urllib.request.Request(url, headers={"User-Agent": "project-ops/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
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
    report = []
    for p in projects:
        for target in p.get("urls", []):
            result = check(target["url"], target.get("expect", ""))
            report.append({"project": p["name"], "url": target["url"], **result})
    print(json.dumps(report, indent=2))
    sys.exit(0 if all(r["ok"] for r in report) else 1)


if __name__ == "__main__":
    main()
