---
description: Show or advance the ELMS agentic SDLC (Agent -> Prompt -> Artifact). Optional arg - a phase name or "status".
argument-hint: [status | requirements | architecture | design-review | planning | verification | pr]
---

Drive the SDLC workflow defined in `.claude/rules/sdlc-workflow.md`. Argument: `$ARGUMENTS` (empty means `status`).

## 1. Derive state from the repo
Do not trust `context/workflow-context.json` alone. For each phase check:
- `agents/<phase>-agent.md` and `prompts/<phase>-prompt.md` exist
- the artifact in `docs/` exists
- from implementation on: `git log master..HEAD`, and `python manage.py test` results

Then reconcile `context/workflow-context.json` with what you found.

## 2. Report
Print one table: phase, agent, prompt, artifact, status. Name the **next** phase and any gate blocking it.

## 3. If a phase was requested
1. Check its gate. If it fails, stop and say exactly what is missing.
   - Jira planning needs `requirements`, `architecture`, `design-review`, `impl-plan`.
   - PR needs `docs/verification.md`, a clean tree and a pushed branch.
2. Read `agents/<phase>-agent.md` (authoritative), then `prompts/<phase>-prompt.md`, and execute the prompt.
3. Do not edit upstream artifacts. Report gaps instead.
4. Update `context/workflow-context.json` only after the artifact exists and, for testing, the suite is green.

## 4. Never
- Commit, push or merge. The user does that.
- Create a Jira issue or PR before its gate is satisfied.
