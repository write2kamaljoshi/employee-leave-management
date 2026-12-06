---
description: Run the ELMS architecture and test checks before a story is called done.
---

Run each check and report pass or fail with evidence. Fix nothing unless asked.

1. **Tests:** `python manage.py test`. Report totals and any failure.
2. **Domain purity (AD-11):** search `core/domain.py` for `django` or other app imports. Expect none.
3. **Balance write path (§7.3):** search for assignments to `consumed_days` outside `balances/services.py`, tests and migrations. Expect none.
4. **Guards in services (§8.1):** search `*/views.py` for `core.guards` use. Expect none.
5. **Migrations:** `python manage.py makemigrations --check --dry-run`. Expect no changes.
6. **Django checks:** `python manage.py check`.
7. **Traceability:** list public functions in the diff against `master` with no `FR-`/`BR-`/`NFR-` reference in docstring or comment.
8. **Secrets:** scan the diff for credential patterns (see `.claude/rules/secrets.md`).

End with a one-line verdict: READY or NOT READY, plus the failing items.
