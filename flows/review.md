# Reviews and provider fallback

[Back to guide](guide.md) | [Canonical rules](../REVIEW.md)

Illustrative flow; the canonical rules and project overrides govern execution. A diagram is not runtime verification.

```mermaid
flowchart TD
    A["Classify task and risk"] --> B{"Docs-only?"}
    B -->|Yes| N["No Codex"]
    B -->|No| C{"Save, networking or security?"}
    C -->|Yes| D["Plan and code review"]
    C -->|No| E{"Standard or Large?"}
    E -->|Yes| F["Plan review; code review if medium or high risk"]
    E -->|No| G{"Medium or high risk?"}
    G -->|Yes| H["Code review"]
    G -->|No| N
```

## Review cycle

```mermaid
flowchart TD
    A["Gate as applicable; stage exact pushed head"] --> B["Review with available provider"]
    B --> C{"Verdict?"}
    C -->|Accepted| D["Advance phase or close-out"]
    C -->|Declined| E["Stop affected task"]
    C -->|Need changes| F{"Same finding unresolved twice?"}
    F -->|Yes| G["Escalate to owner; stop affected task"]
    F -->|No| H{"Cap reached?"}
    H -->|No| I["Fresh agent fixes in-scope findings"]
    I --> A
    H -->|Yes| J["One final read-only Claude review"]
    J -->|Accepted| D
    J -->|Not accepted| E
```

Current cap: 12 valid reviews per phase. Codex ladder: Luna low (1–3), Terra low (4–9), Sol medium (10–12). Final Claude review is separate; Fable by merged rule, Opus if unavailable or under the current no-Fable restriction. Failed invocations do not count as verdicts. The script retries failed runs, then follows configured fallback/error handling.

Plan round 1 has advisory Gemini in parallel unless disabled/unavailable. If a Gemini comment exists, a fresh planner consolidates. Material changes to accepted plans require another independent review. Gemini advisory is not acceptance authority.

## Provider fallback

```mermaid
flowchart TD
    A{"Codex available and weekly below 97 percent?"} -->|Yes| B["Codex read-only"]
    A -->|No| C{"Gemini available and eligible?"}
    B -->|Execution failures exhausted| C
    C -->|Yes| D["Gemini acting reviewer"]
    C -->|No| E["Claude read-only acting reviewer"]
    D -->|Fails| E
    E -->|All fail| F["Stop required review"]
    E -->|Accepted; low or medium risk| G["May advance or merge"]
    E -->|Accepted; high-risk merge| H["Owner approval required"]
```

Normal valid NEED CHANGES or DECLINED is not a reason to switch providers. Strict Codex pause is an explicit runner option. Proposed #128 caps (4 plan, 5 code) are not yet merged. See [authorization](authorization.md).
