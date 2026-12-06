#!/usr/bin/env bash
# PreToolUse (Bash): enforce .claude/rules/git.md.
set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
CMD="$(cat | python "$DIR/_field.py" tool_input.command)"
case "$CMD" in *git*) ;; *) exit 0 ;; esac

block() { echo "BLOCKED by git rules: $1" >&2; exit 2; }

echo "$CMD" | grep -Eq -- '--no-verify|--no-gpg-sign'                       && block "never skip hooks or signing."
echo "$CMD" | grep -Eq 'git +push.*(--force|-f( |$)|--force-with-lease)'    && block "no force-push."
echo "$CMD" | grep -Eq 'git +push[^|;&]* (origin +)?(HEAD:)?master( |$)'    && block "no direct push to master."
echo "$CMD" | grep -Eq 'git +(reset +--hard|clean +-[a-z]*f|checkout +--? *\.)' && block "destructive command needs explicit user confirmation first."
echo "$CMD" | grep -Eq 'git +branch +-D'                                    && block "branch deletion needs explicit user confirmation."
exit 0
