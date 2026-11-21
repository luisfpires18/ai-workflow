#!/usr/bin/env python3
"""Claude Code PreToolUse hook for Write/Edit/MultiEdit: blocks a change that takes a code
file past 500 lines, or grows a file already past it (WORKFLOW.md "Keep files small").
Exit 2 blocks with the reason on stderr; any other problem lets the tool run (fail open).
Self-check: python scripts/file-size-hook.py --test
"""
import json, os, sys

LIMIT = 500
CODE = {".py", ".cs", ".gd", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte",
        ".css", ".scss", ".html", ".razor", ".cshtml", ".c", ".h", ".cpp", ".hpp", ".go",
        ".rs", ".java", ".kt", ".sh", ".ps1", ".lua", ".hlsl", ".glsl", ".gdshader", ".shader"}
EXEMPT_DIRS = {"node_modules", "vendor", "dist", "build", "generated", "migrations", "skills",
               "mods", "Library", "Packages", "third_party", ".git"}


def lines(text):
    return text.count("\n") + (1 if text and not text.endswith("\n") else 0)


def exempt(path):
    parts = path.replace("\\", "/").split("/")
    name = parts[-1].lower()
    ext = os.path.splitext(name)[1]
    return ext not in CODE or ".min." in name or any(p in EXEMPT_DIRS for p in parts[:-1])


def after(tool, inp, old):
    if tool == "Write":
        return inp.get("content", "")
    edits = inp.get("edits") if tool == "MultiEdit" else [inp]
    new = old
    for e in edits or []:
        o, n = e.get("old_string", ""), e.get("new_string", "")
        new = new.replace(o, n) if e.get("replace_all") else new.replace(o, n, 1)
    return new


def verdict(tool, inp, old):
    """Returns a block reason, or None to allow."""
    path = inp.get("file_path", "")
    if not path or exempt(path):
        return None
    before, now = lines(old), lines(after(tool, inp, old))
    if now <= LIMIT or now <= before:
        return None
    if before > LIMIT:
        return f"{path} is already {before} lines (limit {LIMIT}); this change grows it to {now}. Do not grow it: split it if the Issue covers that, otherwise name it in the PR report (WORKFLOW.md \"Keep files small\")."
    return f"{path} would be {now} lines (limit {LIMIT}). Split it by responsibility into smaller files first (WORKFLOW.md \"Keep files small\")."


def main():
    try:
        data = json.load(sys.stdin)
        tool, inp = data.get("tool_name", ""), data.get("tool_input", {})
        if tool not in ("Write", "Edit", "MultiEdit"):
            return 0
        path = inp.get("file_path", "")
        old = ""
        if path and os.path.isfile(path):
            with open(path, encoding="utf-8", errors="replace") as f:
                old = f.read()
        reason = verdict(tool, inp, old)
    except Exception:
        return 0
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


def test():
    big, small = "x\n" * 501, "x\n" * 10
    assert verdict("Write", {"file_path": "a/b.ts", "content": big}, "")
    assert not verdict("Write", {"file_path": "a/b.md", "content": big}, "")
    assert not verdict("Write", {"file_path": "node_modules/b.ts", "content": big}, "")
    assert not verdict("Write", {"file_path": "a/b.ts", "content": small}, "")
    # already over: shrinking or same size is fine, growing is not
    assert not verdict("Edit", {"file_path": "a.py", "old_string": "x\nx\n", "new_string": "x\n"}, big)
    assert verdict("Edit", {"file_path": "a.py", "old_string": "x\n", "new_string": "x\ny\n"}, big)
    assert verdict("MultiEdit", {"file_path": "a.cs", "edits": [{"old_string": "x\n", "new_string": "x\n" * 600}]}, small)
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        test()
    else:
        sys.exit(main())
