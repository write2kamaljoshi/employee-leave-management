# Secrets Rules

- Never write credentials, tokens, API keys, private keys or passwords into any tracked file. The `check-secrets.sh` hook blocks the obvious patterns.
- Real values live in a local `.env` (git-ignored). Commit only `.env.example` with placeholders.
- `GITHUB_PERSONAL_ACCESS_TOKEN`, Jira credentials and `ANTHROPIC_*` values are read from the environment. Never echo them in output, docs or PR text.
- `.mcp.json` must reference env vars (`${VAR}`), not literal tokens.
- `.claude/settings.local.json` is personal and git-ignored. Do not commit it.
- Known debt: `config/settings.py` holds a development-only `django-insecure-` `SECRET_KEY` and `DEBUG = True`. Do not copy this pattern. Anything beyond local dev must read both from the environment.
- Never seed real passwords in migrations or fixtures. Test users get throwaway passwords created inside test code.
- If a secret is found committed, stop and tell the user. It must be rotated, since deleting it does not remove it from history.
