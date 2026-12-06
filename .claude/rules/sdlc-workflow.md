# SDLC Workflow Rules

Every phase is **Agent -> Prompt -> Artifact**.

- `agents/<phase>-agent.md` is authoritative: workflow, gates, guardrails, success criteria.
- `prompts/<phase>-prompt.md` is a thin executor (50-100 lines): role, inputs, outputs, instructions. It defers to the agent by reference and does not duplicate it.
- The artifact in `docs/` is generated only after both the agent and the prompt exist.

## Phase order
| # | Phase | Agent / Prompt | Artifact |
|---|---|---|---|
| 1 | Requirements | requirements | `docs/requirements.md` |
| 2 | Architecture | architecture | `docs/architecture.md` |
| 3 | Design Review | design-review | `docs/design-review.md` |
| 4 | Implementation Planning | planning | `docs/impl-plan.md` |
| 5 | Jira MCP Planning | planning | `docs/jira-backlog.md` + Jira issues |
| 6 | Implementation | (per story) | source code |
| 7 | Testing | mandatory | test suite green |
| 8 | Verification | verification | `docs/verification.md` |
| 9 | Pull Request | pr | GitHub PR |

## Gates
- **Jira gate:** do not call any Jira MCP create/update tool until `requirements.md`, `architecture.md`, `design-review.md` and `impl-plan.md` all exist. The `check-sdlc-gates.sh` hook enforces this.
- **Artifact gate:** do not write a `docs/*.md` phase artifact before its agent and prompt exist. The same hook enforces this.
- **Testing and verification are mandatory.** Neither is optional or skippable.
- **PR gate:** `docs/verification.md` must exist, and the branch must be clean and pushed.

## Traceability
- `FR-`, `BR-`, `NFR-`, `A-`, `C-`, `O-` identifiers are the linking key across all artifacts and Jira. Preserve them verbatim and never renumber.
- An upstream artifact is read-only to downstream phases. Raise a gap instead of editing it.

## Workflow state
- Run progress is tracked in `context/workflow-context.json` by `/run-sdlc-workflow`. Update it after each phase finishes, never before.
- Do not mark a phase complete on the strength of a document. Check that the artifact exists and, from phase 6 on, that tests pass.
