# Milestone run

[Back to guide](guide.md) | [Canonical rules](../WORKFLOW.md)

Illustrative flow; the canonical rules and project overrides govern execution. A diagram is not runtime verification.

```mermaid
flowchart TD
    A["Owner: Run milestone"] --> B["Read Tasks, dependencies, Run log and preconditions"]
    B --> C{"Startable Issue?"}
    C -->|Yes| D["Reuse active worker or dispatch appropriate task flow"]
    D --> E{"Result?"}
    E -->|Merged| F["Close Issue; append Run log"]
    E -->|Blocked or declined| G["Record reason; skip dependents"]
    F --> H{"Midway checkpoint due?"}
    G --> C
    H -->|Yes: 8 or more tasks| I["Full-suite checkpoint within machine restrictions"]
    H -->|No| C
    I --> C
    C -->|None| J{"All Tasks closed?"}
    J -->|No| K["Run summary: done, blocked, owner checks"]
    J -->|Yes| L["Full checks and project milestone checks"]
    L --> M{"Defects remain?"}
    M -->|Yes and fewer than 3 close-out rounds| N["Create auto-authorized in-scope fix Issues"]
    N --> C
    M -->|No or cap reached| K
    K --> O["Stop; owner closes milestone or starts next"]
```

One authorization covers the milestone's existing scope and in-scope close-out fixes. Skip blocked dependencies, not required verification. Run the full suite/build only within machine-protection restrictions; no unsolicited heavy builds. Game feel/fun and other deferred owner checks stay visible in the summary.

Sequential work stays in the original session under merged #124. Actual uninterrupted parent progression is still #123's verification target. For parallel execution or optional runner limits, see [sessions](sessions.md).
