#!/usr/bin/env bash
# PreToolUse (Write|Edit): block secrets from being written into tracked files.
# Exit 2 = block and show stderr to Claude. See .claude/rules/secrets.md.
set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
INPUT="$(cat)"
FILE="$(printf '%s' "$INPUT" | python "$DIR/_field.py" tool_input.file_path)"
CONTENT="$(printf '%s' "$INPUT" | python "$DIR/_field.py" tool_input.content)$(printf '%s' "$INPUT" | python "$DIR/_field.py" tool_input.new_string)"

case "$FILE" in
  *.env.example|*.md) ;;                       # docs and the example file may show placeholders
  *.env|*/.env|*.env.*) echo "BLOCKED: write real secrets to a local .env only if it is git-ignored; never edit it via Claude." >&2; exit 2 ;;
esac

PATTERNS='ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|(api[_-]?key|secret|token|passwd|password)["'"'"' ]*[:=]["'"'"' ]*[A-Za-z0-9/+_-]{16,}'
if printf '%s' "$CONTENT" | grep -Eqi "$PATTERNS"; then
  echo "BLOCKED: possible secret in $FILE. Read it from the environment instead (see .claude/rules/secrets.md)." >&2
  exit 2
fi
exit 0
