# Small task

[Back to guide](guide.md) | [Canonical rules](../WORKFLOW.md)

Illustrative flow; the canonical rules and project overrides govern execution. A diagram is not runtime verification.

```mermaid
flowchart TD
    A["Owner request"] --> B["Check authorization, size, risk and folder lock"]
    B --> C{"Obvious one-area change?"}
    C -->|No or plan needed| D["Route to Standard; require Issue"]
    C -->|Yes| E{"Save, networking or security?"}
    E -->|Yes| D
    E -->|No| F["Implement in current session"]
    F --> G["Proportionate checks; gate and push as applicable"]
    G --> H{"Checks pass?"}
    H -->|No| F
    H -->|Yes| I{"Code review required?"}
    I -->|Yes| J["Review loop"]
    I -->|No| K["Update state, merge and report"]
    J -->|Accepted| K
    J -->|In-scope fixes| F
    J -->|Blocked or declined| L["Report and stop"]
    K --> M["Stop unless milestone active"]
```

No Issue or plan by default. PR scope quotes the owner's request. Docs-only skips Codex and gate/tests per canonical exemption; ordinary low risk skips Codex, medium/high risk needs code review. If the task grows or needs a design choice, stop and route through [Standard](standard.md). See [review](review.md) and [authorization](authorization.md).
