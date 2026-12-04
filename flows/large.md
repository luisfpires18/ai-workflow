# Large task

[Back to guide](guide.md) | [Canonical rules](../WORKFLOW.md)

Illustrative flow; the canonical rules and project overrides govern execution. A diagram is not runtime verification.

```mermaid
flowchart TD
    A["Authorized Large task"] --> B{"Child Issues already defined?"}
    B -->|No| C["Propose split into verifiable linked children"]
    B -->|Yes| D["Read dependencies and parent scope"]
    C --> D
    D --> E{"Eligible child?"}
    E -->|Yes| F["Run child using its task tier"]
    F --> G{"Child outcome?"}
    G -->|Merged| H["Record result"]
    G -->|Blocked| I["Record blocker; skip dependent children"]
    H --> E
    I --> E
    E -->|None| J{"All required children complete?"}
    J -->|Yes| K["Verify combined outcome and report"]
    J -->|No| L["Report incomplete parent and exact blockers"]
```

A Large task is not one giant implementation context. Use linked template Issues in a milestone and one PR per child. A child requiring another split follows the same scope and authorization rules. See [Standard](standard.md), [Milestone](milestone.md), [sessions](sessions.md). Creating or splitting authorized work does not authorize unrelated scope.
