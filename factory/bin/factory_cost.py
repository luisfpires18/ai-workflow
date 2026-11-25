"""API-equivalent cost of a job's agents, from Claude Code subagent transcripts (upstream logic)."""

import json
import os
import re
from pathlib import Path


def transcripts_dir(repo):
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude"))
    return config / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(repo))


def prompt_text(line):
    content = json.loads(line)["message"]["content"]
    if isinstance(content, str):
        return content
    return " ".join(b.get("text", "") for b in content if isinstance(b, dict))


def cost_usd(folder, repo, prices, die):
    """API-equivalent cost of every subagent whose prompt names this job's folder.

    Claude Code writes each subagent's messages, with model and token usage, to
    <config>/projects/<project>/<session>/subagents/agent-<id>.jsonl. Every
    factory prompt starts with `Job folder: <path>`, which ties a transcript to
    its job across sessions.
    """
    needle = f"Job folder: {folder.as_posix()}/"  # posix: matches `git rev-parse --show-toplevel` on Windows too
    total = 0.0
    for path in transcripts_dir(repo).glob("*/subagents/agent-*.jsonl"):
        with path.open(encoding="utf-8") as f:
            first = f.readline()
            if not first or needle not in prompt_text(first):
                continue
            usage_by_message = {}
            for line in f:
                entry = json.loads(line)
                msg = entry.get("message")
                if entry.get("type") == "assistant" and isinstance(msg, dict) and msg.get("usage"):
                    usage_by_message[msg["id"]] = (msg["model"], msg["usage"])
        for model, u in usage_by_message.values():
            tokens = (u.get("input_tokens", 0) + u.get("output_tokens", 0)
                      + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0))
            if tokens == 0:
                continue
            if model not in prices:
                die(f"no price for model {model} in factory/config.json prices_usd_per_mtok")
            p = prices[model]
            split = u.get("cache_creation") or {}
            write_1h = split.get("ephemeral_1h_input_tokens", 0)
            write_5m = u.get("cache_creation_input_tokens", 0) - write_1h
            total += (u.get("input_tokens", 0) * p["input"]
                      + u.get("output_tokens", 0) * p["output"]
                      + write_5m * p["cache_write_5m"]
                      + write_1h * p["cache_write_1h"]
                      + u.get("cache_read_input_tokens", 0) * p["cache_read"]) / 1e6
    return round(total, 2)
