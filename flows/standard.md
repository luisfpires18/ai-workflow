# Standard task

[Back to guide](guide.md) | [Canonical rules](../WORKFLOW.md)

Illustrative flow; the canonical rules and project overrides govern execution. A diagram is not runtime verification.

```mermaid
flowchart TD
    A["Authorized Issue; lint and lock"] --> B{"Large or unfamiliar area?"}
    B -->|Optional| C["Read-only investigation: Gemini, Codex, Claude"]
    B -->|Known area| D["Fresh planner"]
    C --> D
    D --> E["Draft PR with empty commit and plan"]
    E --> F{"Plan review required?"}
    F -->|Yes| G["Plan review loop"]
    F -->|Docs-only| H["Approved scope and plan"]
    G -->|Accepted| H
    G -->|Fix| D
    G -->|Stop| X["Record blocker"]
    H --> I["Fresh coder: Sonnet or Opus"]
    I --> J["Filtered tests, gate, push, CI"]
    J -->|Fail| I
    J -->|Pass| K{"Code review required?"}
    K -->|No| L["Close-out"]
    K -->|Yes| M["Code review loop"]
    M -->|Accepted| L
    M -->|Fix| I
    M -->|Stop| X
    L --> N["Update STATE, merge, close Issue, clean own worktrees"]
    N --> O["Next eligible task only if authorized"]
```

Plan and code share one PR. Code review counts restart at first code push. The plan reviewer checks the current revision; when Gemini advisory findings exist, consolidate before implementing and re-review material changes. See [review](review.md), [models](models.md), [recovery](recovery.md). Owner-approval criteria and investigation-only authorization remain exceptions to automatic merge. The gate/test exemption applies to docs/workflow/settings-only pushes.
