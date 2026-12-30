#!/usr/bin/env python3
"""Weekly deep check: clones every repo in projects.yaml, auto-detects the
stack, runs install + build + tests. Prints a JSON report on stdout.
Exit 1 if any project fails."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / ".work"
TIMEOUT = 20 * 60  # per command


def run(cmd, cwd):
    try:
        r = subprocess.run(cmd, cwd=cwd, shell=isinstance(cmd, str),
                           capture_output=True, text=True, timeout=TIMEOUT)
        return r.returncode == 0, (r.stdout + r.stderr)[-4000:]
    except subprocess.TimeoutExpired:
        return False, f"TIMEOUT after {TIMEOUT}s"


SKIP_DIRS = {"node_modules", ".venv", ".work", ".git", "__pycache__", ".next", "dist", "build"}
MANIFESTS = {"package.json", "pyproject.toml", "requirements.txt"}


def find_subprojects(repo_dir):
    """Dirs containing a manifest, relative to repo root ('' = root).

    os.walk visits the root itself (rglob('*') does not) and lets us prune
    heavy dirs before descending into them.
    """
    found = []
    for cur, dirs, files in os.walk(repo_dir):
        rel = os.path.relpath(cur, repo_dir)
        depth = 0 if rel == "." else rel.count(os.sep) + 1
        if depth > 3:
            dirs[:] = []
            continue
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        if MANIFESTS & set(files):
            found.append("" if rel == "." else rel.replace(os.sep, "/"))
    # a root manifest means a normal single-package repo; don't also scan subdirs
    return [""] if "" in found else found


def check_subproject(repo_dir, rel):
    sub = repo_dir / rel if rel else repo_dir
    label = f"{rel}: " if rel else ""
    steps = []

    def step(name, cmd, blocking=True):
        ok, log = run(cmd, sub)
        steps.append({"step": f"{label}{name}", "ok": ok, "blocking": blocking,
                      "log": "" if ok else log})
        return ok

    pkg = sub / "package.json"
    if pkg.exists():
        pkgdata = json.loads(pkg.read_text())
        scripts = pkgdata.get("scripts", {})
        step("install", "npm ci" if (sub / "package-lock.json").exists() else "npm install")
        if "build" in scripts:
            step("build", "npm run build")
        if "test" in scripts:
            step("test", "npm test --if-present")
        if "lint" in scripts:
            # style debt is not an outage; report it but never file an issue for it
            step("lint", "npm run lint", blocking=False)

    py = sub / "pyproject.toml"
    req = sub / "requirements.txt"
    if py.exists() or req.exists():
        step("venv", [sys.executable, "-m", "venv", ".venv"])
        pip = str(sub / ".venv/bin/pip")
        if py.exists():
            step("install", [pip, "install", "-e", ".[dev]"])
        else:
            step("install", [pip, "install", "-r", str(req)])
        pytest_bin = sub / ".venv/bin/pytest"
        if pytest_bin.exists() and (sub / "tests").exists():
            step("test", [str(pytest_bin), "-x", "-q"])

    return steps


def detect_and_check(repo_dir):
    subs = find_subprojects(repo_dir)
    if not subs:
        return [{"step": "detect", "ok": False,
                 "log": "no package.json / pyproject.toml / requirements.txt found"}]
    steps = []
    for rel in subs:
        steps.extend(check_subproject(repo_dir, rel))
    return steps


def main():
    projects = yaml.safe_load((ROOT / "projects.yaml").read_text())["projects"]
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir()

    report = []
    for p in projects:
        owner, name = p["repo"].split("/")
        clone_dir = WORK / name
        ok, log = run(["git", "clone", "--depth", "1",
                       f"https://github.com/{p['repo']}.git", str(clone_dir)], WORK)
        if not ok:
            report.append({"project": p["name"], "repo": p["repo"], "ok": False,
                           "steps": [{"step": "clone", "ok": False, "log": log}]})
            continue
        override = p.get("build")
        if override:
            ok_cmd, cmd_log = run(override, clone_dir)
            steps = [{"step": "build (custom)", "ok": ok_cmd, "log": "" if ok_cmd else cmd_log}]
        else:
            steps = detect_and_check(clone_dir)
        blocking = [s for s in steps if s.get("blocking", True)]
        report.append({
            "project": p["name"], "repo": p["repo"],
            "ok": all(s["ok"] for s in blocking),
            "failed": [s["step"] for s in blocking if not s["ok"]],
            "warnings": [s["step"] for s in steps
                         if not s["ok"] and not s.get("blocking", True)],
            "steps": steps,
        })

    print(json.dumps(report, indent=2))
    sys.exit(0 if all(r["ok"] for r in report) else 1)


if __name__ == "__main__":
    main()
