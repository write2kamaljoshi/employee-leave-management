#!/usr/bin/env bash
# PreToolUse (Write|Edit|mcp jira create): enforce the SDLC gates in .claude/rules/sdlc-workflow.md.
set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$DIR/../.." && pwd)"
INPUT="$(cat)"
TOOL="$(printf '%s' "$INPUT" | python "$DIR/_field.py" tool_name)"
FILE="$(printf '%s' "$INPUT" | python "$DIR/_field.py" tool_input.file_path)"

# Gate 1: Jira planning needs all four upstream artifacts.
case "$TOOL" in
  mcp__epam-jira__jira_create_issue|mcp__epam-jira__jira_update_issue|mcp__epam-jira__jira_create_*)
    MISSING=""
    for f in requirements architecture design-review impl-plan; do
      [ -f "$ROOT/docs/$f.md" ] || MISSING="$MISSING docs/$f.md"
    done
    if [ -n "$MISSING" ]; then
      echo "BLOCKED: Jira planning is gated. Missing:$MISSING" >&2
      exit 2
    fi
    exit 0 ;;
esac

# Gate 2: a phase artifact needs its agent and prompt first.
case "$FILE" in
  */docs/requirements.md)  PHASE=requirements ;;
  */docs/architecture.md)  PHASE=architecture ;;
  */docs/design-review.md) PHASE=design-review ;;
  */docs/impl-plan.md|*/docs/jira-backlog.md) PHASE=planning ;;
  */docs/verification.md)  PHASE=verification ;;
  *) exit 0 ;;
esac
for p in "agents/$PHASE-agent.md" "prompts/$PHASE-prompt.md"; do
  if [ ! -f "$ROOT/$p" ]; then
    echo "BLOCKED: cannot write $(basename "$FILE") before $p exists (Agent -> Prompt -> Artifact)." >&2
    exit 2
  fi
done

# Gate 3: verification report needs a passing-capable test phase to have run; remind, don't block.
exit 0
