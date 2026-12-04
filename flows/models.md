# Model selection and overflow

[Back to guide](guide.md) | [Canonical rules](../WORKFLOW.md)

Illustrative flow; the canonical rules and project overrides govern execution. A diagram is not runtime verification.

```mermaid
flowchart TD
    A["Sonnet master"] --> B{"Work type?"}
    B -->|Plan or revision| C["wf-planner: Fable or Opus"]
    B -->|Implement or fix| D["wf-coder: Sonnet"]
    B -->|Complex or failed attempt| E["wf-coder: Opus"]
    B -->|Mechanical or read-only| F["Haiku or appropriate role agent"]
    B -->|Assets| G["wf-asset with ai-toolkit"]
    B -->|Tests or gate| H["wf-tester"]
    B -->|Claude review| I["wf-reviewer"]
    C --> J{"Profile missing, insufficient or failed?"}
    D --> J
    E --> J
    J -->|Yes| K["One general-purpose fallback; same model"]
    J -->|No| L["Return brief result to master"]
```

The merged default master is Sonnet, not automatically changed to Opus. Small tasks run in the current session; very short work may skip delegation. Current owner no-Fable restriction takes precedence for M3. Opus-master/Haiku-master exceptions discussed with the owner are recommendations, not merged rules.

## Overflow

```mermaid
flowchart TD
    A{"Weekly Claude usage at least 85 percent and overflow manually enabled?"}
    A -->|No| B["Native Claude"]
    A -->|Yes| C{"Eligible low-risk or docs task without mandatory Codex code review?"}
    C -->|No| B
    C -->|Yes| D{"Fresh Codex quota: weekly below 80 and 5h below 85?"}
    D -->|No or unknown| B
    D -->|Yes| E["Haiku supervises Codex in assigned worktree"]
    E -->|Success| F["Claude verifies, reviews as required, commits and merges"]
    E -->|Failure or scope expands| B
```

Overflow is not activated from token estimates or the Claude five-hour quota. External worker never commits, pushes or merges. Gemini stays read-only. See [review](review.md) for reviewer roles.
