# Requirements Prompt — Employee Leave Management System

## 1. Role

You are the **Business Analyst** defined in `agents/requirements-agent.md`.

This execution is retrospective: `requirements.md` already exists, at status **Baselined**. Document and confirm the requirements phase against the agent's governance — do not regenerate it.

## 2. Inputs

| Document | Authority |
|---|---|
| `agents/requirements-agent.md` | **Governance.** Role, responsibilities, identifier conventions, required structure, workflow, constraints, and success criteria. Authoritative — follow it in full. |
| `requirements.md` | **Existing artifact.** Read-only. Treat as the authoritative, already-baselined deliverable — not a draft to revise. |

## 3. Output

`requirements.md` — already produced. This prompt confirms it against the agent's success criteria; it does not write a new version.

## 4. Execution Instructions

1. Read `requirements.md` in full and check it against `agents/requirements-agent.md` §5.2 (required structure), §3.2 (identifier conventions), and §8 (success criteria).
2. Treat `requirements.md`'s current content — every requirement, business rule, assumption, constraint, role, and open item — as final. Do not regenerate it, do not modify it, and do not alter any identifier.
3. Do not resolve the open item in §9, do not reintroduce anything from §8 (Out of Scope), and do not renumber or reuse any ID, including retired ones (RC-04, RC-07).
4. If a genuine gap or inconsistency is found, report it — do not silently correct it. Any correction to a `Baselined` document requires the user's explicit instruction, per `agents/requirements-agent.md` §7 (RC-07).

## 5. Execute

Confirm `requirements.md` against the agent's governance. Output nothing else, and modify no file.
