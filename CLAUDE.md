# CLAUDE.md

## Mandatory: Task Summary at the end

Every response ends with a `### Task Summary` block. No exceptions, including short answers and questions. Format:

```markdown
---
### Task Summary

| | |
|---|---|
| **Task** | #<id> \| <short title> |
| **Status** | <In progress / Blocked / Ready for review / Merged / Done / Answered> |
| **Validation** | <tests run and result, reviews; "Not run" if none> |

**Result:** <one or two sentences: what changed or what the answer is>
**Owner action:** <what the user must do, naming the topic, or "None required.">
**Next:** <the next step, and who takes it>
```

- Task: use the issue, PR or AIW id when one exists; otherwise `—` and a short title.
- Validation: real numbers only (`24/24 tests`, `Codex ACCEPTED`). Never claim a check that did not run.
- Owner action: name the topic when the user holds the next move.

## Default: lp-humanizer on all writing

Apply the `lp-humanizer` skill (`.claude/skills/lp-humanizer/SKILL.md`) to every piece of prose written for the user and to all text inside their apps, without being asked. Keep meaning and facts unchanged.
