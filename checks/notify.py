#!/usr/bin/env python3
"""Post a notification to Discord or Slack.

The platform is detected from the webhook URL, so switching providers only
means changing the NOTIFY_WEBHOOK_URL secret — no workflow edits.

usage: notify.py <ok|warn|fail> <title> [body-file]
"""
import json
import os
import re
import sys
import urllib.request

# Messages are authored in Slack mrkdwn (single-asterisk bold, :emoji: names)
# because that is what the check scripts already emit. Discord needs both
# translated, so the conversion happens once, here.
EMOJI = {
    "white_check_mark": "✅", "heavy_check_mark": "✅", "x": "❌",
    "warning": "⚠️", "rotating_light": "🚨", "eyes": "👀", "zzz": "💤",
    "robot_face": "🤖", "bug": "🐛", "package": "📦", "memo": "📝",
    "fire": "🔥", "zap": "⚡", "hourglass": "⌛", "question": "❓",
}
ICON = {"ok": "✅", "warn": "⚠️", "fail": "🚨"}
DISCORD_LIMIT = 1900  # hard API limit is 2000


def to_discord(text):
    text = re.sub(r"<(https?://[^|>]+)\|([^>]+)>", r"[\2](\1)", text)  # <url|label>
    text = re.sub(r"<(https?://[^>]+)>", r"\1", text)                  # <url>
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"**\1**", text, flags=re.S)
    text = re.sub(r":([a-z_]+):", lambda m: EMOJI.get(m.group(1), m.group(0)), text)
    return text


def truncate(text, limit):
    if len(text) <= limit:
        return text
    cut = text[: limit - 20].rstrip()
    # don't split mid-line; drop whole lines until it fits
    if "\n" in cut:
        cut = cut.rsplit("\n", 1)[0]
    return cut + "\n…(truncated)"


def main():
    url = os.environ.get("NOTIFY_WEBHOOK_URL", "")
    status = sys.argv[1] if len(sys.argv) > 1 else "ok"
    title = sys.argv[2] if len(sys.argv) > 2 else "project-ops"
    body_file = sys.argv[3] if len(sys.argv) > 3 else ""

    if not url:
        print("::error::NOTIFY_WEBHOOK_URL secret is not set. Add it under "
              "Settings -> Secrets and variables -> Actions. Message that would have been sent:")
        print(f"  [{status}] {title}")
        if body_file and os.path.isfile(body_file):
            for line in open(body_file, encoding="utf-8"):
                print("  " + line.rstrip())
        sys.exit(1)

    body = ""
    if body_file and os.path.isfile(body_file):
        body = open(body_file, encoding="utf-8").read().strip()

    if "discord" in url:
        text = f"{ICON.get(status, '🤖')} **{title}**"
        if body:
            text += "\n" + to_discord(body)
        payload = {"content": truncate(text, DISCORD_LIMIT)}
    else:
        icon = {"ok": ":white_check_mark:", "warn": ":warning:",
                "fail": ":rotating_light:"}.get(status, ":robot_face:")
        text = f"{icon} *{title}*"
        if body:
            text += "\n" + body
        payload = {"text": truncate(text, 3900)}

    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "project-ops/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            resp.read()
    except urllib.error.HTTPError as e:
        print(f"::error::webhook rejected the message: HTTP {e.code} {e.read().decode()[:300]}")
        sys.exit(1)
    except Exception as e:
        print(f"::error::could not reach webhook: {type(e).__name__}: {e}")
        sys.exit(1)
    print(f"notified via {'discord' if 'discord' in url else 'slack'}")


if __name__ == "__main__":
    main()
