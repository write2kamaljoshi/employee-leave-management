#!/usr/bin/env bash
# Stop: if Python source changed, run the suite and block the stop on failure so it gets fixed.
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT" || exit 0
INPUT="$(cat)"
# Avoid loops: if a stop hook already forced a continuation, let it end.
echo "$INPUT" | grep -q '"stop_hook_active": *true' && exit 0
git status --porcelain | grep -Eq '\.py$' || exit 0
PY="$ROOT/.venv/Scripts/python.exe"; [ -x "$PY" ] || PY=python
OUT="$("$PY" manage.py test 2>&1)"; RC=$?
if [ $RC -ne 0 ]; then
  echo "Tests failed after Python changes. Fix before finishing:" >&2
  echo "$OUT" | tail -25 >&2
  exit 2
fi
exit 0
