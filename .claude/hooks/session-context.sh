#!/usr/bin/env bash
# SessionStart: show SDLC progress so every session starts oriented. Output is added to context.
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
echo "ELMS SDLC status (branch: $(git -C "$ROOT" branch --show-current 2>/dev/null))"
for p in requirements architecture design-review impl-plan jira-backlog verification; do
  [ -f "$ROOT/docs/$p.md" ] && echo "  [x] docs/$p.md" || echo "  [ ] docs/$p.md"
done
echo "Rules: .claude/rules/. Run /run-sdlc-workflow to see or advance phases."
exit 0
