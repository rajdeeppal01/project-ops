#!/usr/bin/env bash
# usage: notify_slack.sh <STATUS ok|warn|fail> <TITLE> [body-file]
# Posts to the Slack webhook in $SLACK_WEBHOOK_URL. Body is Slack mrkdwn.
set -euo pipefail

if [[ -z "${SLACK_WEBHOOK_URL:-}" ]]; then
  echo "::error::SLACK_WEBHOOK_URL secret is not set. Add it under Settings -> Secrets and variables -> Actions. Message that would have been sent:"
  echo "  [${1:-ok}] ${2:-}"
  [[ -n "${3:-}" && -f "${3:-}" ]] && sed 's/^/  /' "$3"
  exit 1
fi

status="${1:-ok}"
title="${2:-project-ops}"
body_file="${3:-}"

case "$status" in
  ok)   icon=":white_check_mark:" ;;
  warn) icon=":warning:" ;;
  fail) icon=":rotating_light:" ;;
  *)    icon=":robot_face:" ;;
esac

text="$icon *$title*"
if [[ -n "$body_file" && -f "$body_file" ]]; then
  body=$(head -c 3000 "$body_file")
  text="$text
$body"
fi

payload=$(python3 -c 'import json,sys; print(json.dumps({"text": sys.argv[1]}))' "$text")
curl -sf -X POST -H 'Content-type: application/json' --data "$payload" "$SLACK_WEBHOOK_URL"
