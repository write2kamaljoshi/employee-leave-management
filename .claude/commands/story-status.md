---
description: Compare one Jira backlog story's Definition of Done against the code. Arg - story number 1-6.
argument-hint: <story number>
---

Story `$ARGUMENTS` from `docs/jira-backlog.md`.

1. Read the story's requirements and Definition of Done.
2. For each DoD item, find evidence in the code or tests (file and line). Mark it Met, Partial or Not met. A document or Jira status is not evidence.
3. Cross-check against `docs/verification.md` and say where they disagree.
4. Report in a table, then list the smallest set of work that would close the gaps.

Read-only. Do not edit files or Jira.
