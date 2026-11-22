#!/usr/bin/env python3
"""Claude Code PreToolUse hook for Write/Edit/MultiEdit: blocks a UI file edit until the
session has opened the repository's UI rules doc, named in .ai/PROJECT.md as
"- UI rules doc: `<path>`". Repositories without that line are not affected.
Exit 2 blocks with the reason on stderr; any other problem lets the tool run (fail open).
Self-check: python scripts/ui-rules-hook.py --test
"""
import json, os, re, sys

UI = {".tsx", ".jsx", ".vue", ".svelte", ".css", ".scss", ".html", ".razor", ".cshtml"}
FIELD = re.compile(r"^- UI rules doc: `([^`]+)`", re.M)


def norm(p):
    return p.replace("\\", "/").lower()


def ui_doc(path):
    """Returns (repo root, doc path relative to it) for a UI file, or None."""
    if os.path.splitext(path)[1].lower() not in UI:
        return None
    d = os.path.dirname(os.path.abspath(path))
    while True:
        project = os.path.join(d, ".ai", "PROJECT.md")
        if os.path.isfile(project):
            with open(project, encoding="utf-8", errors="replace") as f:
                m = FIELD.search(f.read())
            return (d, m.group(1)) if m else None
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent


def opened(transcript, doc):
    """True if any tool call in the transcript names the doc (Read, cat, ctx_execute...)."""
    want = norm(doc)
    with open(transcript, encoding="utf-8", errors="replace") as f:
        for line in f:
            if '"tool_use"' not in line:
                continue
            try:
                content = json.loads(line).get("message", {}).get("content", [])
            except ValueError:
                continue
            for c in content if isinstance(content, list) else []:
                if c.get("type") == "tool_use" and want in norm(json.dumps(c.get("input", {}))).replace("//", "/"):
                    return True
    return False


def main():
    try:
        data = json.load(sys.stdin)
        if data.get("tool_name") not in ("Write", "Edit", "MultiEdit"):
            return 0
        found = ui_doc(data.get("tool_input", {}).get("file_path", ""))
        transcript = data.get("transcript_path", "")
        if not found or not os.path.isfile(transcript) or opened(transcript, found[1]):
            return 0
    except Exception:
        return 0
    print(f"Read {found[1]} (this repository's UI rules, .ai/PROJECT.md) before changing UI files, then retry. Reuse what it lists.", file=sys.stderr)
    return 2


def test():
    import tempfile
    root = tempfile.mkdtemp()
    os.makedirs(os.path.join(root, ".ai"))
    os.makedirs(os.path.join(root, "src"))
    with open(os.path.join(root, ".ai", "PROJECT.md"), "w") as f:
        f.write("- UI rules doc: `docs/design/ui-components.md`\n")
    ui = os.path.join(root, "src", "Page.tsx")
    assert ui_doc(ui) == (os.path.abspath(root), "docs/design/ui-components.md")
    assert ui_doc(os.path.join(root, "src", "api.py")) is None
    t = os.path.join(root, "t.jsonl")
    with open(t, "w") as f:
        f.write(json.dumps({"message": {"content": [{"type": "tool_use", "name": "Read", "input": {"file_path": "C:\\x\\README.md"}}]}}) + "\n")
    assert not opened(t, "docs/design/ui-components.md")
    with open(t, "a") as f:
        f.write(json.dumps({"message": {"content": [{"type": "tool_use", "name": "Read", "input": {"file_path": root + "\\docs\\design\\ui-components.md"}}]}}) + "\n")
    assert opened(t, "docs/design/ui-components.md")
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        test()
    else:
        sys.exit(main())
