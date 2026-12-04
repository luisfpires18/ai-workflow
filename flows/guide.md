# Workflow flow guide

Visual index for humans. GitHub renders the Mermaid diagrams in each guide.

**Source of truth:** [WORKFLOW.md](../WORKFLOW.md), [REVIEW.md](../REVIEW.md), [OWNER.md](../OWNER.md), and the adopting project's `.ai/PROJECT.md`. These guides are explanatory, not additional agent startup instructions. If a guide differs from the rules, follow the rules.

## Choose a flow

```mermaid
flowchart TD
    A["Owner request"] --> B{"Authorized scope?"}
    B -->|No| C["Read-only inspection or request authorization"]
    B -->|Yes| D{"Milestone run?"}
    D -->|Yes| M["Milestone"]
    D -->|No| E{"Task type?"}
    E -->|Investigation only| I["Investigation"]
    E -->|Implementation| F{"Size and risk?"}
    F -->|Small| S["Small task"]
    F -->|Standard| T["Standard task"]
    F -->|Large| L["Large task: child Issues"]
```

| Flow | Use it for |
|---|---|
| [Small](small.md) | One or two files, obvious change, no design choice |
| [Standard](standard.md) | Issue-based implementation with a reviewed plan |
| [Large](large.md) | Work split into independently verifiable child Issues |
| [Milestone](milestone.md) | Ordered Issues, dependency handling and close-out |
| [Investigation](investigation.md) | Read-only research or design without implementation |
| [Review and provider fallback](review.md) | Risk rules, verdict loops, caps, provider availability |
| [Models and delegation](models.md) | Master, native agents, escalation and overflow |
| [Context and recovery](recovery.md) | Compaction, checkpointing and emergency handoffs |
| [Sessions and parallel work](sessions.md) | Locks, ownership, authorized parallelism and archival |
| [Authorization and safety](authorization.md) | Owner decisions, gates, verification and stop conditions |

## Status and maintenance

Snapshot of merged rules at [c945a90](https://github.com/luisfpires18/ai-workflow/commit/c945a905db6224ec9d8db045e6fb6cc8c52d7d90), after #124. Merged policy does not prove runtime autonomy.

- [#123](https://github.com/luisfpires18/ai-workflow/issues/123): automatic progression and emergency recovery verification.
- [#128](https://github.com/luisfpires18/ai-workflow/issues/128): proposed review caps of 4 plan / 5 code and cleanup; not yet the current rules.
- [#105](https://github.com/luisfpires18/ai-workflow/issues/105): atomic locking and engine concurrency.
- [#107](https://github.com/luisfpires18/ai-workflow/issues/107): watchdog; not implemented at this snapshot.
- [#102](https://github.com/luisfpires18/ai-workflow/issues/102): optional CLI runner; runtime boundary unverified.

When canonical rules change, update only affected diagrams. Do not copy these guides into every repository or add them to mandatory startup context. No new workflow rules are defined here.
