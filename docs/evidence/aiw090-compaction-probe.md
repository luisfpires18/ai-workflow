# AIW-090 compaction probe (autoCompactWindow 100000)

Head under test: 451e1b0 (branch aiw-090-session-hierarchy). Claude Code 2.1.334, model haiku (claude-haiku-5-5, 200k window). Real login, one live stream-json session in a scratch directory under the OS temp dir. Nothing was written under ~/.claude. The session transcript under ~/.claude/projects was only read, never written.

## Command

```
claude -p --model haiku --setting-sources "" --settings <scratch>/settings.json \
  --output-format stream-json --input-format stream-json --verbose --include-hook-events \
  --permission-mode bypassPermissions
```

Run with cwd set to the scratch directory. A driver sent up to 40 turns of "read these 4 largest repo .md/.py/.sh files, reply done", stopped at the first turn that showed a compact_boundary, then sent one "Reply 'ok'" turn. It stopped after 3 turns.

Scratch settings.json:

```json
{"autoCompactWindow":100000,
 "hooks":{"PreToolUse":[{"matcher":".*","hooks":[{"type":"command","command":"python <repo>/scripts/context-hook.py","timeout":10}]}],
  "UserPromptSubmit":[{"matcher":"","hooks":[{"type":"command","command":"python <repo>/scripts/context-hook.py","timeout":10}]}]}}
```

`<repo>` is this checkout at 451e1b0.

## Result (REAL)

| Item | Value |
|---|---|
| sessionId count | 1, no restart |
| compact_boundary 1 | auto, pre 85,563, post 9,510 |
| compact_boundary 2 | auto, pre 70,066, post 9,827 (second compaction in the same turn) |
| Overshoot, first boundary | 85,563 - 71,000 = 14,563 (trigger = 100000 - 29000) |
| Hook events | UserPromptSubmit 3 started / 3 exit 0 success; PreToolUse 8 / 8 exit 0 success |
| Peak tokens (assistant usage in the stream, 13 messages) | 82,969; last 53,120. Hook message at peak: "Context is 83k (42%). Native auto-compaction will run" |
| Hard-cap deny count | 0 |
| start_session calls | 0 |
| preTokens < 100000? | Yes (85,563 and 70,066), and below the 200k-model hard cap of 100,000 with 14,437 headroom |

Earlier probe4 on head ee32591 gave 83,454 and 66,912, overshoot 12,454. The test uses OVERSHOOT = 15100 (max measured 15,045 on an unrecorded intermediate run, rounded up) and asserts at least 10,000 headroom to the hard cap.

## Status of related claims

| Claim | Label | Note |
|---|---|---|
| autoCompactWindow 100000 compacts below the 200k hard cap | REAL | This file |
| autoCompactWindow 120000, probes 2-3 | REAL, rejected | Compacted at about 103k, past the 100k hard cap |
| Pointer N1/N2 (CLAUDE.md pointer is loaded and followed) | UNVERIFIED | Scratch CLAUDE.md was never loaded in probes 2-3 |
| User-level ~/.claude pointer | UNVERIFIED | Needs a real apply on the owner machine |
| VICTUS machine | UNVERIFIED | Owner-deferred |
