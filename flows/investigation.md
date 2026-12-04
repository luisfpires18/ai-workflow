# Investigation and plan-only task

[Back to guide](guide.md) | [Canonical rules](../WORKFLOW.md)

Illustrative flow; the canonical rules and project overrides govern execution. A diagram is not runtime verification.

```mermaid
flowchart TD
    A["Authorized investigation Issue"] --> B["Inspect scope, repo and evidence read-only"]
    B --> C{"External investigation useful?"}
    C -->|Yes| D["Gemini then Codex then native Claude"]
    C -->|No| E["Native planner researches and designs"]
    D --> E
    E --> F["Report findings and draft plan as authorized"]
    F --> G{"Review applicable?"}
    G -->|Yes| H["Read-only plan review"]
    G -->|No| I["Report outcome and stop"]
    H -->|Accepted| I
    H -->|Changes needed| E
    H -->|Declined or stuck| I
    I --> J["New authorization required for implementation"]
```

Do not write implementation code, commit or push unless explicitly authorized by the Issue. Accepted design alone does not grant implementation scope. Antigravity headless editing is disabled. Outside a milestone run, investigation/planning PRs wait for the owner before merging. See [review](review.md) and [authorization](authorization.md).
