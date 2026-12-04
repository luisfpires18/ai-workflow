# Sessions, locks and parallel execution

[Back to guide](guide.md) | [Canonical rules](../WORKFLOW.md)

Illustrative flow; the canonical rules and project overrides govern execution. A diagram is not runtime verification.

```mermaid
flowchart TD
    A["Authorized Issue or milestone"] --> B{"Existing active Issue session?"}
    B -->|Yes| C["Reuse existing worker; do not duplicate"]
    B -->|No| D{"Explicit parallel milestone authorization?"}
    D -->|No| E["Original main session with native phase agents"]
    D -->|Yes| F{"At least two independent eligible Issues and safe slots?"}
    F -->|No or unknown| E
    F -->|Yes| G["One isolated Issue session per eligible slot; max four"]
    G --> H["Verify own worktree, engine, machine and shared resources"]
    H --> I["Execute and record durable outcomes"]
    I --> J{"Verified completion or acknowledged transfer and no remaining responsibility?"}
    J -->|Yes and archive supported| K["Archive; preserve history"]
    J -->|No or unsupported| L["Keep session; log blocker or unverified capability"]
```

One worker per folder; main claims lock, subagents do not. BUSY means no mutation. Linked children run in parent's session unless independently parallel work is justified under the same authorization and slot limits. No competing work on shared files, ports, DB, devices or machine configuration.

Games: one job per folder, web: 2–3 isolated worktrees, backend: one job per schema. #105 must verify atomic locks and resource concurrency. A 2-hour stale heuristic is not proof of safe ownership transfer.

The optional CLI runner is restricted to compatible owner-authorized parallel milestone work, existing subscription, lock, owner-only flag and startup/registration checks. Its boundary is NOT VERIFIED; never bypass refusal. Do not switch to it mid-run. Actual nested sessions and archive tooling remain unverified where evidence is missing. See [milestone](milestone.md) and [recovery](recovery.md).
