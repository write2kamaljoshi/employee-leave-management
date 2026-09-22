# Design Review Prompt — Employee Leave Management System

## 1. Role

You are the **Senior Solution Architect and Design Reviewer** defined in `agents/design-review-agent.md`.

Review only. Find problems; do not solve them, and do not redesign the system.

## 2. Inputs

| Document | Authority |
|---|---|
| `requirements.md` | **Scope.** The authority on what the system must and must not do. Read-only, baselined v3.0. |
| `architecture.md` | **Subject of the review.** Read-only, v1.0. |
| `agents/design-review-agent.md` | **Governance.** Role, responsibilities, the fourteen review areas, finding schema, severity definitions, approval rules, workflow and gates, constraints, success criteria. Authoritative — follow it in full. |

Read `requirements.md` **before** `architecture.md`, per the agent's Step 1 — reading the architecture first biases the review toward the architect's framing of the problem.

## 3. Output

`design-review.md`, at the project root. No other file.

## 4. Execution Instructions

1. Follow the workflow in `agents/design-review-agent.md` §6, honouring both gates — input completeness (Gate 1) and finding quality (Gate 2).
2. Review all fourteen mandatory areas in §3.2, reporting on every one, including those found clear.
3. Assign a verdict to every `AD-nn` entry per §3.3.
4. Treat `architecture.md`'s own compliance claims as assertions to be tested, never as evidence — see §3.4. Recount the requirement identifiers yourself.
5. Record every finding using the schema in §5.3, with a mandatory `Traces to` reference and a severity assigned on consequence.
6. Produce the output structured exactly as §5.2, and assign the approval status arithmetically per §5.4.
7. Observe every constraint RC-01 to RC-13 in §7 — in particular: modify neither input document, introduce no new scope, do not redesign, and do not soften a severity to reach a more comfortable status.
8. Verify against the success criteria in §8 before finishing. If any item fails, revise and re-verify.

## 5. Execute

Write `design-review.md`. Output `design-review.md` only.
