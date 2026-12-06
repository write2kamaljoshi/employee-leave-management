#!/usr/bin/env bash
# PostToolUse (Write|Edit): flag architecture violations in Python files. See .claude/rules/code-quality.md.
set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
INPUT="$(cat)"
FILE="$(printf '%s' "$INPUT" | python "$DIR/_field.py" tool_input.file_path)"
case "$FILE" in *.py) ;; *) exit 0 ;; esac
[ -f "$FILE" ] || exit 0
NORM="$(printf '%s' "$FILE" | tr '\\' '/')"
FAIL=0

# AD-11: the domain layer imports nothing from Django.
case "$NORM" in
  */core/domain.py|*/core/domain/*.py)
    if grep -nEi '^\s*(from|import)\s+(django|balances|leaverequests|administration|accounts|approvals)' "$FILE"; then
      echo "VIOLATION AD-11: core/domain must be standard-library only (architecture.md §4.2)." >&2; FAIL=1
    fi ;;
esac

# §7.3: consumed_days may be assigned only in balances/services.py (tests and migrations excepted).
case "$NORM" in
  */balances/services.py|*/tests.py|*/test_support.py|*/migrations/*) ;;
  *)
    if grep -nE 'consumed_days\s*(\+|-)?=[^=]|consumed_days__\w+\s*=|update\([^)]*consumed_days' "$FILE"; then
      echo "VIOLATION §7.3: consumed_days must change only via balances.services.apply_movement." >&2; FAIL=1
    fi ;;
esac

# §8.1: guards live in the service layer, not in views.
case "$NORM" in
  */views.py)
    if grep -nE 'from core\.guards import|assert_(owns_request|is_direct_manager|can_view_activity)\(' "$FILE"; then
      echo "VIOLATION §8.1: call object guards from services.py, not views.py." >&2; FAIL=1
    fi ;;
esac

[ "$FAIL" -eq 1 ] && exit 2
exit 0
