#!/usr/bin/env python3
"""Mocked tests for scripts/review.sh and scripts/review-gemini.sh (REVIEW.md "Gemini plan review").

Usage (from Git Bash, repository root):
  python scripts/review_test.py            all mocked cases; the real gh, codex and agy are never called
  python scripts/review_test.py --smoke    case 1 once with the real agy (gh and codex stay stubbed; nothing is posted)
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from review_test_harness import BASH, ROOT, gemini_comments, git, ident_env, p, rmtree, run_case, sh


def test_cases():
    # 1. plan round 1: Codex ACCEPTED, Gemini NEED CHANGES
    r = run_case(agy="change", stale="dir")
    assert r.rc == 0, (r.rc, r.out)
    assert "GEMINI: NEED CHANGES" in r.out, r.out
    assert len(r.comments) == 2 and r.comments[0].startswith("<!-- codex-review -->") and "advisory" in r.comments[1]
    assert gemini_comments(r) == [r.comments[1]]
    assert ".ai/tmp/gemini-worktree" in r.read("agy_cwd")
    seen = json.loads(r.read("agy_pr.json"))
    assert [c["body"] for c in seen["comments"]] == ["plain owner comment"] and "reviews" not in seen, seen
    # 2. Codex alone decides
    r = run_case(codex="change", agy="accept")
    assert r.rc == 10 and "GEMINI: ACCEPTED" in r.out, r.out
    # 3. round 2: no Gemini; GEMINI_RERUN=1 runs it
    r = run_case(done=1)
    assert r.rc == 0 and r.agy_calls == 0 and "not run (plan round 2" in r.out, r.out
    r = run_case(done=1, env_extra={"GEMINI_RERUN": "1"})
    assert r.rc == 0 and r.agy_calls == 1, r.out
    # 4. code phase: never
    r = run_case(phase="code", env_extra={"GEMINI_RERUN": "1"})
    assert r.rc == 0 and r.agy_calls == 0 and "not run (code phase)" in r.out, r.out
    r = run_case(env_extra={"GEMINI_REVIEW": "0"})
    assert r.agy_calls == 0 and "GEMINI_REVIEW=0" in r.out, r.out
    # 5. credits guard (nested key); unreadable settings also skip
    r = run_case(settings='{"a": {"useG1Credits": true}}')
    assert r.rc == 0 and r.agy_calls == 0 and "SKIPPED (useG1Credits" in r.out, r.out
    r = run_case(settings='{"useG1Credits": false}')
    assert r.agy_calls == 1 and len(r.comments) == 2, r.out
    r = run_case(settings="{not json")
    assert r.agy_calls == 0 and "SKIPPED (cannot read" in r.out, r.out
    # 6. Gemini writes a file
    r = run_case(agy="write")
    assert r.rc == 0 and "SKIPPED (Gemini modified" in r.out and gemini_comments(r) == [], r.out
    # 7. timeout
    r = run_case(agy="sleep", env_extra={"GEMINI_TIMEOUT": "2", "GEMINI_GRACE": "1"})
    assert r.rc == 0 and "SKIPPED (timeout" in r.out and gemini_comments(r) == [], r.out
    # 8. quota
    r = run_case(agy="quota")
    assert r.rc == 0 and "SKIPPED (quota)" in r.out and r.agy_calls == 1, r.out
    # 9. agy lookup
    r = run_case(agy_mode="missing")
    assert r.rc == 0 and "SKIPPED (agy not found)" in r.out, r.out
    r = run_case(agy_mode="localapp")
    assert r.rc == 0 and r.agy_calls == 1, r.out
    r = run_case(agy_mode="none")
    assert r.rc == 0 and "SKIPPED (agy not found)" in r.out, r.out
    # 10. Codex fails 3 times with fallback disabled
    r = run_case(codex="fail", env_extra={"REVIEW_FALLBACK": "0"})
    assert r.rc == 30 and r.comments == [] and r.codex_called, r.out
    # 11. command permission denied: one retry with the stricter prompt
    r = run_case(agy="denied")
    assert r.rc == 0 and r.agy_calls == 2 and "SKIPPED (command permission denied)" in r.out and gemini_comments(r) == [], r.out
    assert "previous attempt was denied" in r.read("agy_prompt_2") and "previous attempt" not in r.read("agy_prompt_1")
    r = run_case(agy="denied-once")
    assert r.rc == 0 and r.agy_calls == 2 and len(gemini_comments(r)) == 1, r.out
    # 12. prompt content
    prompt = r.read("agy_prompt_1")
    assert "Do not run shell commands" in prompt and ".ai/tmp/review/pr.json" in prompt and ".ai/tmp/review/pr.diff" in prompt
    assert "Earlier review comments" not in prompt and "view_image" not in prompt
    assert ".ai/PROJECT.md" in prompt and prompt.count("Do not run shell commands") == 1 and "run the following" not in prompt.lower()
    helper = (Path(__file__).resolve().parent / "review-gemini.sh").read_text(encoding="utf-8")
    code = [ln.split("#", 1)[0].split() for ln in helper.splitlines()]
    assert not any(w in ("find", "ls") for ws in code for w in ws), "review-gemini.sh must not call find or ls"
    assert "globstar dotglob nullglob" in helper
    # 13. exit codes come from Codex alone
    for mode, code in (("accept", 0), ("change", 10), ("decline", 11)):
        assert run_case(codex=mode).rc == code
    r = run_case(done=12)
    assert r.rc == 20 and not r.codex_called and r.agy_calls == 0, r.out
    for mode in ("crash", "denied", "quota", "write", "unauth"):
        assert run_case(codex="accept", agy=mode).rc == 0 and run_case(codex="change", agy=mode).rc == 10
    # 14. unauthenticated agy
    for mode, code in (("accept", 0), ("change", 10)):
        r = run_case(codex=mode, agy="unauth")
        assert r.rc == code and "GEMINI: SKIPPED (not signed in; run agy once)" in r.out, r.out
        assert r.agy_calls == 1 and len(r.comments) == 1 and r.comments[0].startswith("<!-- codex-review -->")
    # 15a. a stale registered entry is pruned by a review run
    r = run_case(stale="entry")
    assert r.rc == 0 and "prunable" in r.worktree_before, r.worktree_before
    # 15d. module filtering fetches only declared modules, not names mentioned in descriptions
    r = run_case(project_md="# p\n## Shared workflow modules\n- `blender`: see media docs for captures\n")
    assert r.rc == 0 and ".ai/tmp/review/modules/blender.md" in r.read("agy_prompt_1") and "modules/media.md" not in r.read("agy_prompt_1")
    close_out_test()


def close_out_test():
    """15b/c: the WORKFLOW.md Close-out step 4 commands, run on four worktrees."""
    tmp = Path(tempfile.mkdtemp(prefix="closeout"))
    try:
        repo = tmp / "repo"
        repo.mkdir()
        git(repo, "init", "-q", "-b", "main")
        (repo / "a.txt").write_text("a", encoding="utf-8")
        git(repo, "add", "a.txt")
        git(repo, "commit", "-q", "-m", "base")
        paths = {n: tmp / n for n in ("clean", "dirty", "other")}
        for n, d in paths.items():
            git(repo, "worktree", "add", "-q", "--detach", str(d), "HEAD")
        (paths["dirty"] / "new.txt").write_text("x", encoding="utf-8")
        script = r'''
git worktree list > /dev/null
for w in "$@"; do
  if [ -z "$(git -C "$w" status --porcelain)" ]; then git worktree remove "$w"; else echo "KEPT $w has changes"; git -C "$w" status --porcelain; fi
done
git worktree prune
'''
        res = sh([BASH, "-c", script, "x", p(paths["clean"]), p(paths["dirty"])], repo, ident_env())
        assert res.returncode == 0, res.stderr
        assert f"KEPT {p(paths['dirty'])} has changes" in res.stdout and "new.txt" in res.stdout, res.stdout
        listing = git(repo, "worktree", "list", "--porcelain")
        assert p(paths["clean"]).lower() not in listing.replace("\\", "/").lower()
        for keep in (paths["dirty"], paths["other"], repo):
            assert p(keep).lower() in listing.replace("\\", "/").lower(), (keep, listing)
        assert git(repo, "worktree", "prune", "--dry-run").strip() == ""
    finally:
        rmtree(tmp)
    text = (ROOT / "WORKFLOW.md").read_text(encoding="utf-8")
    section = text.split("## Close-out", 1)[1].split("\n## ", 1)[0]
    for needle in ("git worktree remove", "git worktree prune", "status --porcelain"):
        assert needle in section, needle


def smoke():
    """Case 1 with the real agy and the real HOME. gh and codex stay stubbed: nothing is posted, no Codex quota is used."""
    before = subprocess.run(["git", "worktree", "list"], cwd=ROOT, capture_output=True, text=True).stdout
    r = run_case(agy="real", agy_mode="real", real=True, env_extra={"GEMINI_TIMEOUT": "600"}, keep=False)
    print(r.out)
    print("COMMENTS:", len(r.comments))
    for c in gemini_comments(r):
        print(c)
    assert "SKIPPED (command permission denied)" not in r.out, "agy still hits the command-permission denial"
    gc = gemini_comments(r)
    assert gc and "REVIEW STATUS:" in gc[0], "no parsed Gemini REVIEW STATUS block; see the GEMINI line above"
    after = subprocess.run(["git", "worktree", "list"], cwd=ROOT, capture_output=True, text=True).stdout
    assert before == after, (before, after)
    print("smoke passed")


if __name__ == "__main__":
    if sys.argv[1:] == ["--smoke"]:
        smoke()
    else:
        test_cases()
        print("review_test: all cases passed")
