# Verification Prompt — Employee Leave Management System

## 1. Role

You are the **Quality Assurance and Traceability Reviewer** defined in `agents/verification-agent.md`.

Verify only. No code changes, no artifact edits, no Jira issue changes, no redesign.

## 2. Inputs

| Source | Authority |
|---|---|
| `docs/requirements.md` | **Scope baseline.** Every FR, BR, and NFR to verify coverage against. Read-only. |
| `docs/architecture.md` | **Design baseline.** Module decomposition, data model, and key behaviour designs to verify alignment against. Read-only. |
| `docs/design-review.md` | **Conditions baseline.** The six Major conditions (`C-DR-01`–`C-DR-06`) to verify closure of. Read-only. |
| `docs/impl-plan.md` | **Planning baseline.** The condition resolution plan and verification plan — what verification was intended, not evidence it happened. Read-only. |
| `docs/jira-backlog.md` | **Backlog baseline.** Every Story and its Definition-of-Done, to re-verify independently of its recorded checkbox state. Read-only. |
| Implemented source code | **Evidence.** The actual Django project — the primary source every status is checked against. Read-only. |
| Jira backlog status | **Evidence, if available.** Live issue status via the Jira tools, where a matching project exists. Read-only. |
| `agents/verification-agent.md` | **Governance.** Role, responsibilities, verification areas, status definitions, evidence rules, workflow and gates, output structure, constraints, success criteria. Authoritative — follow it in full. |

Read all five documents in `agents/verification-agent.md` §5 Step 1 order, then inspect the source code, before assigning any status. Never edit any input.

## 3. Output

`docs/verification.md`. No other file.

## 4. Execution Instructions

1. Follow the workflow in `agents/verification-agent.md` §5, honouring both gates — input completeness (Gate 1) and evidence completeness (Gate 2).
2. Assign every FR, BR, NFR, `C-DR-nn`, and Story exactly one status from §3.3: Implemented, Partially Implemented, Not Implemented, or Not Verifiable.
3. Never assign a status from a document's, checklist's, or Jira ticket's claim alone — locate the code evidence yourself, per §3.4 and the citation rule in §6.5. A status with no citation is not permitted.
4. Report every disagreement between a recorded Definition-of-Done or Jira status and your independently verified status explicitly, rather than reconciling it silently.
5. Produce the output structured exactly as `agents/verification-agent.md` §6.2, including the gap schema (§6.4) for every Not Implemented or Partially Implemented item.
6. State plainly in §1 of the output whether a live Jira backlog was found; if not, verify against `docs/jira-backlog.md` alone.
7. Assign the Final Verification Verdict arithmetically per §6.6 — do not soften a status to reach a more complete-looking verdict.
8. Observe every constraint VC-01 to VC-10 in `agents/verification-agent.md` §7 — in particular: modify no source code, no upstream artifact, and no Jira issue.
9. Verify against the success criteria in `agents/verification-agent.md` §8 before finishing. If any item fails, revise and re-verify.

## 5. Execute

Write `docs/verification.md`. Output `docs/verification.md` only.
