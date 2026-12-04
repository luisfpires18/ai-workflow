# Context limits and recovery

[Back to guide](guide.md) | [Canonical rules](../WORKFLOW.md)

Illustrative flow; the canonical rules and project overrides govern execution. A diagram is not runtime verification.

```mermaid
flowchart TD
    A["Authorized work"] --> B{"Which session?"}
    B -->|Master| C["Native automatic compaction"]
    C -->|Success| D["Resume same session from durable state"]
    B -->|Task subagent| E["Role context threshold"]
    E --> F["Checkpoint and handoff to parent"]
    F --> G{"Progress since last handoff?"}
    G -->|Yes| H["Fresh native agent resumes remaining work"]
    G -->|Two consecutive no-progress handoffs| I["Mark stuck; continue independent work"]
    C -->|Hard cap reached| J["Persist handoff; hard-cap safeguards"]
    J --> K["Existing emergency successor path"]
    K --> L{"Recovery verified and safe?"}
    L -->|Yes| D
    L -->|No| I
    D --> A
    H --> A
```

Merged #124 manages `autoCompactWindow: 100000` via machine sync; environment override takes precedence. Observed real probe compaction below the 200k model's 100k hard cap supports this setting, not a universal trigger guarantee. Master stop threshold remains min(140k, 35%); task threshold min(110k, 30%); hard cap min(180k, 50%). Respect role overrides and actual window. Checkpoint before hard brake; only permitted recovery operations remain.

Handoff fields: Done, Left, Next, Open findings, Issue/PR, Checkpoint (branch, SHA, pushed/local, gate result). GitHub and durable state carry existing authorization. Do not ask for routine manual compaction.

The #126 emergency path is retained; successor qualification, attempt bounds, acknowledgment and safe ownership transfer are not proven by a successful compaction test. #123 owns the remaining progression/recovery verification. Do not treat the diagram as an implemented ownership protocol.
