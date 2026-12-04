# AIW-090 compaction probe (autoCompactWindow 100000)

Head under test: 25611dc (branch aiw-090-session-hierarchy), probe6. Later commits change only this file. Claude Code 2.1.334, model haiku (claude-haiku-5-5, 200k window). Real login, one live stream-json session in a scratch directory under the OS temp dir. Nothing was written under ~/.claude. The session transcript under ~/.claude/projects was only read, never written.

## Command

```
claude -p --model haiku --setting-sources "" --settings <scratch>/settings.json \
  --output-format stream-json --input-format stream-json --verbose --include-hook-events \
  --permission-mode bypassPermissions
```

Run with cwd set to the scratch directory. A driver sent up to 40 turns of "read these 4 largest repo .md/.py/.sh files, reply done", stopped at the first turn that showed a compact_boundary, then sent one "Reply 'ok'" turn. It stopped after 3 turns.

Probe6 driver and settings are byte copies of probe5's.

Scratch settings.json:

```json
{"autoCompactWindow":100000,
 "hooks":{"PreToolUse":[{"matcher":".*","hooks":[{"type":"command","command":"python <repo>/scripts/context-hook.py","timeout":10}]}],
  "UserPromptSubmit":[{"matcher":"","hooks":[{"type":"command","command":"python <repo>/scripts/context-hook.py","timeout":10}]}]}}
```

`<repo>` is this checkout at 25611dc.

## Result, probe6 on head 25611dc (REAL)

| Item | Value |
|---|---|
| sessionId count | 1, no restart |
| compact_boundary 1 | auto, pre 84,344, post 9,684 |
| compact_boundary 2 | auto, pre 67,121, post 11,200 (second compaction in the same turn) |
| Overshoot, first boundary | 84,344 - 71,000 = 13,344 (trigger = 100000 - 29000) |
| Hook events | UserPromptSubmit 3 / 3 exit 0 success; PreToolUse 8 / 8 exit 0 success |
| Peak tokens (assistant usage in the stream) | 84,065 |
| Hard-cap deny count | 0 |
| start_session calls | 0 |
| preTokens < 100000? | Yes, 15,656 headroom to the 200k-model hard cap of 100,000 |

## Earlier runs at autoCompactWindow 100000 (REAL)

| Probe | Head | First boundary pre | Overshoot | Second boundary pre | Deny | start_session |
|---|---|---|---|---|---|---|
| probe4 | ee32591 | 83,454 | 12,454 | 66,912 | 0 | 0 |
| probe5 | 451e1b0 | 85,563 | 14,563 | 70,066 | 0 | 0 |
| probe6 | 25611dc | 84,344 | 13,344 | 67,121 | 0 | 0 |

The test uses OVERSHOOT = 15100 (max recorded overshoot 14,563, rounded up with margin) and asserts at least 10,000 headroom to the hard cap. Only the runs in this table are recorded; no other value is used.

## Status of related claims

| Claim | Label | Note |
|---|---|---|
| autoCompactWindow 100000 compacts below the 200k hard cap | REAL | This file |
| autoCompactWindow 120000, probes 2-3 | REAL, rejected | Compacted at about 103k, past the 100k hard cap |
| Pointer N1/N2 (CLAUDE.md pointer is loaded and followed) | UNVERIFIED | Scratch CLAUDE.md was never loaded in probes 2-3 |
| User-level ~/.claude pointer | UNVERIFIED | Needs a real apply on the owner machine |
| VICTUS machine | UNVERIFIED | Owner-deferred |
