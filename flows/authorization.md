# Authorization, validation and stop conditions

[Back to guide](guide.md) | [Canonical rules](../WORKFLOW.md)

Illustrative flow; the canonical rules and project overrides govern execution. A diagram is not runtime verification.

```mermaid
flowchart TD
    A["Next proposed action"] --> B{"Already authorized and in scope?"}
    B -->|No| C["Seek owner authorization or stop affected work"]
    B -->|Yes| D{"Explicit owner-only action?"}
    D -->|Yes| C
    D -->|No| E{"Unsettled technical choice?"}
    E -->|Yes| F["Ask Terra, then Gemini, then Claude or documented default"]
    F -->|Settled within scope| G["Continue"]
    F -->|Genuine owner decision remains| C
    E -->|No| G
    G --> H{"Lock, checks, gate and required reviews satisfied?"}
    H -->|No| I["Fix within scope or record exact blocker"]
    H -->|Yes| J["Merge authorized work; report verified results"]
    I -->|Fixable| G
    I -->|Stuck| K["Stop affected task; continue independent authorized work"]
```

Explicit owner decisions include scope changes, starting a milestone, production releases, repository settings, destructive operations, stuck tasks and unresolved capped reviews. Game feel/fun and milestone closure are owner checks. Investigation-only authorization cannot become implementation authorization.

Do not re-ask for routine in-scope implementation, testing, fixes or accepted integration merge. Gate failure is not bypassable; protected paths use the documented workflow-only exemption separately. Live persistent machine settings require exact-head acceptance. Distinguish tests, runtime and visual evidence; never claim an unrun check. No heavy builds, unsolicited performance work, paid calls or destructive cleanup. See [OWNER.md](../OWNER.md), [review](review.md).
