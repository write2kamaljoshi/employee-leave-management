# Employee Leave Management System (ELMS)

Django 5.2 + SQLite capstone, built through an agentic SDLC (Agent -> Prompt -> Artifact).

## Commands
- Tests: `python manage.py test` (Django runner, per-app `tests.py`)
- Checks: `python manage.py check` and `python manage.py makemigrations --check --dry-run`
- Slash commands: `/run-sdlc-workflow`, `/quality-gate`, `/story-status <n>`

## Rules (read before changing code)
@.claude/rules/code-quality.md
@.claude/rules/sdlc-workflow.md
@.claude/rules/git.md
@.claude/rules/secrets.md

## Layout
- `agents/` authoritative phase governance. `prompts/` thin executors. `docs/` generated artifacts.
- `core/domain.py` pure rules (no Django). `*/services.py` use cases. `core/guards.py` object-level authorisation.
- Hooks in `.claude/hooks/` enforce the rules. A hook block means a rule was broken: fix the cause, do not bypass it.
