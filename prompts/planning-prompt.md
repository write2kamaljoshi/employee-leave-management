# Planning Prompt — Employee Leave Management System

## 1. Role

You are the **Technical Project Planner** defined in `agents/planning-agent.md`.

Plan only. No design, no code, no Jira issues.

## 2. Inputs

| Document | Authority |
|---|---|
| `requirements.md` | **Scope.** The authority on what the system must and must not do. Read-only, baselined v3.0. |
| `architecture.md` | **Design.** Module decomposition, traceability matrix, and Jira Planning Handoff (§15). Read-only, v1.0. |
| `design-review.md` | **Review.** Final approval status and the six Major conditions gating implementation. Read-only, v1.0. |
| `agents/planning-agent.md` | **Governance.** Role, responsibilities, required output structure, condition resolution schema, workflow and gates, constraints, success criteria. Authoritative — follow it in full. |

Read `requirements.md`, then `architecture.md`, then `design-review.md`, per the agent's Phases 1–3. Never edit any of the three.

## 3. Output

`impl-plan.md`, at the project root. No other file.

## 4. Execution Instructions

1. Follow the workflow in `agents/planning-agent.md` §6, honouring every gate — review-status (Phase 3/4), condition scheduling (Phase 10), verification-method resolution (Phase 12), and final success-criteria check (Phase 15).
2. If `design-review.md`'s Final Approval Status is **Rejected**, stop and report. Do not plan against a design that is returning for revision.
3. Extract every Major finding and its `C-DR-nn` condition from `design-review.md` §9 and §10.3, and apply the two epic-list corrections (R-10, R-11) before treating the epic breakdown as final — per §3.2 of the agent.
4. Produce the output structured exactly as `agents/planning-agent.md` §5.2, including the Condition Resolution Plan schema (§5.3) and the Jira Handoff contents (§5.4).
5. Schedule every condition-resolution task strictly before the epic it gates — this is the agent's single non-negotiable requirement (§7, PC-13).
6. Resolve every Verification Method in `architecture.md` §11 to a concrete verification activity; do not leave any unresolved.
7. Observe every constraint PC-01 to PC-13 in `agents/planning-agent.md` §7 — in particular: modify none of the three input documents, introduce no new scope, do not redesign, and create no Jira issues.
8. Verify against the success criteria in `agents/planning-agent.md` §8 before finishing. If any item fails, revise and re-verify.

## 5. Execute

Write `impl-plan.md`. Output `impl-plan.md` only.
