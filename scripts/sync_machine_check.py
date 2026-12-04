#!/usr/bin/env python3
"""Pure drift check: state (from sync_machine_io.read_state) plus manifest give a list of drift lines.
No writes. A line ending in "(optional)" or ": ok" is reported but does not fail the check."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import gate
import sync_machine_claude as cl
import sync_machine_io as io
import sync_machine_sources as sources

GITHUB_MCP_CMD = ('claude mcp add -s user -t http github https://api.githubcopilot.com/mcp/readonly '
                  '-H "Authorization: Bearer <your GitHub PAT>"')


def is_failure(line: str) -> bool:
    return not line.endswith(("(optional)", ": ok", "NOT APPLICABLE")) and not line.startswith("local-skill-copy ")


def check_hooks(state: dict, manifest: dict) -> list[str]:
    out = []
    want_dir = tools_dir(state["clone"])
    hooks = state["settings"].get("hooks", {})
    for h in manifest.get("hooks", []):
        found = find_hook(hooks, h["event"], h["matcher"], h["script"])
        label = f"{h['event']} {h['matcher'] or '(all)'} {h['script']}"
        if found is None:
            out.append(f"missing-hook {label}")
        elif found[0] != want_dir:
            out.append(f"stale-hook-path {label}: {found[0]}")
    return out


def tools_dir(clone: Path) -> str:
    return io.tools_loading._norm_path(Path(clone) / "scripts")


def find_hook(hooks: dict, event: str, matcher: str, script: str) -> tuple[str, str] | None:
    """(dir, command) of the registered hook whose command runs `script` under this event and matcher."""
    for block in hooks.get(event, []):
        if (block.get("matcher") or "") != matcher:
            continue
        for entry in block.get("hooks", []):
            parsed = io.script_of(entry.get("command", ""))
            if parsed and parsed[1] == script:
                return parsed[0], entry["command"]
    return None


def _source_ok(spec: dict, src: dict, home: Path) -> bool:
    if "github" in spec:
        return src.get("source") == "github" and src.get("repo") == spec["github"]
    if "git" in spec:
        return src.get("source") == "git" and src.get("url") == spec["git"]
    if "directory" in spec:
        want = spec["directory"].replace("${HOME}", str(home))
        return src.get("source") == "directory" and io.tools_loading._norm_path(src.get("path", "")) == io.tools_loading._norm_path(want)
    return True


def check_marketplaces(state: dict, manifest: dict) -> list[str]:
    out, known = [], state["marketplaces"]
    for name, spec in manifest.get("marketplaces", {}).items():
        opt = " (optional)" if spec.get("optional") else ""
        if name not in known:
            out.append(f"unsupported marketplace {name}: built-in source does not resolve" if spec.get("builtin")
                       else f"missing-marketplace {name}{opt}")
        elif not _source_ok(spec, known[name].get("source", {}), state["home"]):
            out.append(f"wrong-source {name}")
    return out


def check_plugins(state: dict, manifest: dict) -> list[str]:
    p = manifest.get("plugins", {})
    enabled = state["settings"].get("enabledPlugins", {})
    installed = state["installed"]
    builtin = {n for n, s in manifest.get("marketplaces", {}).items() if s.get("builtin")}
    retired_markets = set(manifest.get("retired_marketplaces", []))
    out = []
    for pid in sorted(installed | set(enabled)):
        name, _, market = pid.partition("@")
        present = pid in installed or enabled.get(pid) is True
        new = next((pid.replace(old, nw) for old, nw in p.get("renamed", {}).items() if pid.endswith(old)), None)
        if new:
            if enabled.get(pid) is True or new not in installed:
                out.append(f"renamed-plugin {pid} -> {new}")
        elif present and (name in p.get("retired_names", []) or market in retired_markets):
            out.append(f"retired-plugin {pid}")
    excluded = state.get("excluded_plugins", set())
    for pid, want in [(x, True) for x in p.get("core_on", [])] + [(x, False) for x in p.get("domain_off", [])]:
        if not want and pid in excluded:
            out.append(f"excluded-plugin {pid}: NOT APPLICABLE")
        elif pid.partition("@")[2] in builtin and pid.partition("@")[2] not in state["marketplaces"]:
            out.append(f"unsupported plugin {pid}: built-in source does not resolve")
        elif pid not in installed:
            out.append(f"missing-plugin {pid}")
        elif bool(enabled.get(pid)) != want:
            out.append(f"plugin-state {pid}: want {'on' if want else 'off'}")
    for pid in p.get("optional_off", []):
        if enabled.get(pid) is True:
            out.append(f"plugin-state {pid}: want off")
    return out


def check_skills(state: dict, manifest: dict) -> list[str]:
    return sources.check_sources(state, manifest)


def check_agents(state: dict, manifest: dict) -> list[str]:
    out, have = [], state.get("agents", {})
    for name in manifest.get("agents", []):
        src = state["clone"] / "agents" / f"{name}.md"
        if not src.is_file():
            out.append(f"missing-agent-source {name}")
        elif name not in have:
            out.append(f"missing-agent {name}")
        elif have[name] != src.read_bytes():
            out.append(f"stale-agent {name}")
    return out


def check_mcp(state: dict, manifest: dict) -> list[str]:
    mcp, out = manifest.get("mcp", {}), []
    have = state["claude_mcp"]
    for name, want in mcp.get("claude_user", {}).items():
        cur = have.get(name)
        if cur is None:
            out.append(f"missing-mcp {name}")
        else:
            if cur["type"] != want["type"] or cur["url"] != want["url"]:
                out.append(f"incomplete-mcp {name}: url")
            out += [f"incomplete-mcp {name}: header {h}" for h in want["header_names"] if h not in cur["header_names"]]
        if any(line.startswith(("missing-mcp " + name, f"incomplete-mcp {name}:")) for line in out):
            out.append(f"needs-setup mcp {name}: run once in your own shell: {GITHUB_MCP_CMD}")
    out += [f"extra-mcp {n}" for n in sorted(have) if n not in mcp.get("claude_user", {})]
    for name, want in mcp.get("codex", {}).items():
        cur = state["codex"].get(name)
        if cur is None:
            out.append(f"missing-mcp {name}")
        else:
            bad = [k for k, v in want.items() if cur.get(k) != v]
            if bad:
                out.append(f"incomplete-mcp {name}: {', '.join(bad)}")
        env = want.get("bearer_token_env_var")
        if env and env not in state["env_set"]:
            out.append(f"missing-env {env}")
    return out


def check_revision(state: dict) -> list[str]:
    rev, out = state["revision"], []
    if rev["behind"]:
        out.append(f"stale-clone: {rev['behind']} commits behind origin/master (last fetch {io.fmt_age(rev['fetch_age'])})")
    if rev["dirty"]:
        out.append("dirty-clone: uncommitted changes in the ai-workflow clone")
    applied = state["machine"].get("manifest_sha256")
    if applied != state["manifest_sha256"]:
        out.append("unapplied-manifest: " + ("never applied on this PC" if not applied else "manifest changed since last apply"))
    return out


def check(state: dict, manifest: dict) -> list[str]:
    bins = [f"missing-binary {b} ({kind})" for b, kind in manifest.get("binaries", {}).items() if not state["binaries"].get(b)]
    return (check_hooks(state, manifest) + check_marketplaces(state, manifest) + check_plugins(state, manifest)
            + check_skills(state, manifest) + check_agents(state, manifest) + check_mcp(state, manifest) + cl.check_claude(state, manifest)
            + bins + check_revision(state))


# --- check --hooks: replay real events through the registered commands (no model calls) ---

def _ctx(tmp: Path, n: int | None) -> str:
    t = tmp / f"t{n}.jsonl"
    if n is not None:
        usage = {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
        t.write_text(json.dumps({"type": "assistant", "message": {"model": "claude-opus-5", "usage": usage}}) + "\n", encoding="utf-8")
    return t.as_posix()


def hook_cases(tmp: Path) -> list[tuple]:
    """(label, script, event, payload, role, exit code, stream, text prefix or None for no output)."""
    (tmp / ".ai").mkdir(exist_ok=True)
    (tmp / ".ai" / "PROJECT.md").write_text("- UI rules doc: `docs/ui.md`\n", encoding="utf-8")
    seen, unseen = tmp / "seen.jsonl", tmp / "unseen.jsonl"
    unseen.write_text("", encoding="utf-8")
    read = {"message": {"content": [{"type": "tool_use", "name": "Read", "input": {"file_path": (tmp / "docs/ui.md").as_posix()}}]}}
    seen.write_text(json.dumps(read) + "\n", encoding="utf-8")
    big, page = (tmp / "big.py").as_posix(), (tmp / "src" / "Page.tsx").as_posix()
    pre = "PreToolUse"
    cases = [
        ("file-size 501 lines", "file-size-hook.py", pre, {"tool_name": "Write", "tool_input": {"file_path": big, "content": "x\n" * 501}}, None, 2, "stderr", None),
        ("file-size 10 lines", "file-size-hook.py", pre, {"tool_name": "Write", "tool_input": {"file_path": big, "content": "x\n" * 10}}, None, 0, "", None),
        ("ui-rules doc unread", "ui-rules-hook.py", pre, {"tool_name": "Write", "tool_input": {"file_path": page, "content": "x"}, "transcript_path": unseen.as_posix()}, None, 2, "stderr", "Read docs/ui.md"),
        ("ui-rules doc read", "ui-rules-hook.py", pre, {"tool_name": "Write", "tool_input": {"file_path": page, "content": "x"}, "transcript_path": seen.as_posix()}, None, 0, "", None),
        ("agent-model no model", "agent-model-hook.py", pre, {"tool_name": "Agent", "tool_input": {"prompt": "x", "subagent_type": "general-purpose"}}, None, 2, "stderr", "Agent call has no `model`"),
        ("agent-model haiku", "agent-model-hook.py", pre, {"tool_name": "Agent", "tool_input": {"prompt": "x", "subagent_type": "general-purpose", "model": "haiku"}}, None, 0, "", None),
    ]
    read_tool = {"tool_name": "Read", "tool_input": {"file_path": "x"}}
    for n, role, code, prefix in ((50000, "task", 0, None), (120000, "task", 0, "Context is 120k (12%). Commit and push WIP"),
                                  (120000, None, 0, None), (150000, None, 0, "Context is 150k (15%). Native auto-compaction will run")):
        for ev in (pre, "UserPromptSubmit"):
            extra = read_tool if ev == pre else {}
            cases.append((f"context {n // 1000}k {role or 'master'} {ev}", "context-hook.py", ev,
                          {"transcript_path": _ctx(tmp, n), **extra}, role, code, "stdout" if prefix else "", prefix))
    t190 = _ctx(tmp, 190000)
    cases += [
        ("context 190k master Read", "context-hook.py", pre, {"transcript_path": t190, **read_tool}, None, 2, "stderr", "Context is 190k (19%), past the 180k cap"),
        ("context 190k master Bash git status", "context-hook.py", pre, {"transcript_path": t190, "tool_name": "Bash", "tool_input": {"command": "git status"}}, None, 0, "stdout", "Context is 190k (19%). Native auto-compaction will run"),
        ("context 190k master UserPromptSubmit", "context-hook.py", "UserPromptSubmit", {"transcript_path": t190}, None, 0, "stdout", "Context is 190k (19%). Native auto-compaction will run"),
        ("context missing transcript", "context-hook.py", pre, {"transcript_path": _ctx(tmp, None), **read_tool}, None, 0, "", None),
    ]
    return cases


def _verdict(r, event: str, code: int, stream: str, prefix: str | None) -> str | None:
    if r.returncode != code:
        return f"exit {r.returncode}, want {code}"
    if not stream:
        return None if not (r.stdout.strip() or r.stderr.strip()) else "unexpected output"
    text = getattr(r, stream).strip()
    if stream == "stdout":
        try:
            spec = json.loads(text)["hookSpecificOutput"]
        except (ValueError, KeyError, TypeError):
            return "stdout is not hook JSON"
        if spec.get("hookEventName") != event:
            return "wrong hookEventName"
        text = spec.get("additionalContext", "")
    if stream == "stderr" and prefix is None:
        return None if "limit 500" in text else "stderr does not name limit 500"
    return None if text.startswith(prefix or "") else "unexpected text"


def replay_hooks(settings: dict, manifest: dict, run=subprocess.run) -> list[tuple[str, str | None]]:
    """(case label, failure or None) for every probe case. Runs the registered command via Git Bash (never WSL)."""
    bash = gate.find_bash()
    if not bash:
        return [("hook replay", "Git Bash not found")]
    hooks, results = settings.get("hooks", {}), []
    env = {k: v for k, v in os.environ.items() if not k.startswith("AI_CONTEXT_") and k != "AI_ROLE"}
    env["AI_CONTEXT_WINDOW"] = "1000000"
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        for label, script, event, payload, role, code, stream, prefix in hook_cases(tmp):
            h = next((x for x in manifest.get("hooks", []) if x["script"] == script and x["event"] == event), None)
            found = h and find_hook(hooks, event, h["matcher"], script)
            if not found:
                results.append((label, "not registered"))
                continue
            data = {"hook_event_name": event, "cwd": tmp.as_posix(), **payload}
            child = dict(env, **({"AI_ROLE": role} if role else {}))
            r = run([bash, "-c", found[1]], input=json.dumps(data), cwd=tmp, env=child,
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
            results.append((label, _verdict(r, event, code, stream, prefix)))
    return results
