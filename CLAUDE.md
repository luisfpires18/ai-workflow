# CLAUDE.md

## Mandatory: TLDR at the end

Every response ends with a `**TLDR:**` line: one or two sentences stating what changed or what the answer is, and what is still open. No exceptions, including short answers and questions.

## Mandatory: Owner status after the TLDR

Every response ends with an `**Owner:**` line directly under the TLDR. It says who holds the next move, in one short line. Use one of:

- `**Owner:** Claude, in progress: <what is running>`
- `**Owner:** Claude, done. Nothing pending.`
- `**Owner:** You, needs your input on <topic>`

Name the topic when the owner is the user. No exceptions, including short answers and questions.

## Default: lp-humanizer on all writing

Apply the `lp-humanizer` skill (`.claude/skills/lp-humanizer/SKILL.md`) to every piece of prose written for the user and to all text inside their apps, without being asked. Keep meaning and facts unchanged.
