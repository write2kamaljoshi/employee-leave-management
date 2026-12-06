# Git Rules

## Branching
- Target branch: `master`. Never commit or push directly to it.
- Work happens on `feature/<story-slug>` branches, one per Jira story (e.g. `feature/foundation-access-management`).

## Commits
- Small, single-purpose, imperative subject line, e.g. `Add overlap check to validate_submission`.
- Reference the Jira story key or requirement IDs in the body when they apply.
- Commit only when the user asks. Never `--no-verify`. Never amend published commits.
- Do not commit: `data/`, `db.sqlite3`, `.venv/`, `.env`, `.claude/settings.local.json`.

## Pushing and PRs
- No force-push, and no push to `master`.
- A PR is the **last** SDLC phase. Create it only after `docs/verification.md` exists and the tree is clean and pushed (see `agents/pr-agent.md` §4).
- A PR description may only claim what the `git diff` and `docs/verification.md` support.

## Destructive operations
- `git reset --hard`, `git clean -f`, `git checkout -- .` and branch deletion need explicit user confirmation first.
- Look at what will be lost (`git status`, `git diff`) before running any of them.
