#!/usr/bin/env python3
"""Mocked tests for scripts/review-fallback.sh (Codex -> Gemini -> Claude review chain).

Run: python scripts/review_fallback_test.py
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from review_test_harness import run_case


def test_review_fallbacks():
    # 1. Codex >=97% weekly bypasses Codex straight to Backup 1 (Gemini) for both plan and code phases
    for phase in ("plan", "code"):
        r = run_case(phase=phase, codex="accept", agy="accept", codex_week=97)
        assert r.rc == 0 and not r.codex_called and r.agy_calls == 1, (phase, r.rc, r.out)
        assert len(r.comments) == 1 and r.comments[0].startswith("<!-- fallback-review: gemini -->"), r.comments
        assert f"<!-- phase: {phase} -->" in r.comments[0] and "codex weekly usage >=97%" in r.comments[0]
        assert "REVIEW PROVIDER: gemini (fallback)" in r.out

    # 2. Missing codex binary triggers Backup 1 (Gemini) with NEED CHANGES -> exit 10
    r = run_case(phase="code", agy="change", codex_missing=True)
    assert r.rc == 10 and not r.codex_called and r.agy_calls == 1, (r.rc, r.out)
    assert len(r.comments) == 1 and r.comments[0].startswith("<!-- fallback-review: gemini -->")
    assert "pr.diff" in r.read("agy_prompt_1")

    # 3. Codex fails mid-run on plan round 1 -> parallel advisory Gemini suppressed (no duplicate), fallback Gemini posts once
    r = run_case(phase="plan", codex="fail", agy="accept")
    assert r.rc == 0 and r.codex_called and len(r.comments) == 1, (r.rc, r.out, r.comments)
    assert r.comments[0].startswith("<!-- fallback-review: gemini -->") and "<!-- gemini-review -->" not in r.comments[0]

    # 4. Codex fails AND Gemini exhausted (0% usage / useG1Credits true / crash) -> Backup 2 (Claude read-only)
    for label, kw in [
        ("zero_usage", dict(codex_week=98, agy="accept", claude="accept", env_extra={"STUB_AGY_USAGE": "zero"})),
        ("credits_true", dict(codex="fail", agy="accept", claude="change", settings='{"useG1Credits": true}')),
        ("agy_missing", dict(codex_missing=True, agy_mode="missing", claude="accept")),
    ]:
        r = run_case(phase="code", **kw)
        expect_rc = 10 if kw["claude"] == "change" else 0
        assert r.rc == expect_rc and r.claude_calls == 1 and len(r.comments) == 1, (label, r.rc, r.out)
        assert r.comments[0].startswith("<!-- fallback-review: claude -->"), r.comments[0]
        assert "High-risk tasks" in r.comments[0] and "REVIEW PROVIDER: claude (fallback)" in r.out
        assert "--permission-mode plan" in r.read("claude_args") and "--tools Read,Glob,Grep" in r.read("claude_args")

    # 5. Claude fallback modifying checkout is rejected -> exit 30
    r = run_case(phase="code", codex_missing=True, agy_mode="missing", claude="write")
    assert r.rc == 30 and r.comments == [], (r.rc, r.out)

    # 6. All three providers fail -> exit 30, zero comments
    r = run_case(phase="code", codex="fail", agy="quota", claude="fail")
    assert r.rc == 30 and r.comments == [] and "produced no verdict" in r.out, (r.rc, r.out)

    # 7. 12-round crescendo preserved (1-3 luna, 4-9 terra, 10-12 sol) and CAP=12 enforced
    for done, model in ((0, "gpt-6-luna"), (3, "gpt-6.1-terra"), (9, "gpt-6.2-sol")):
        r = run_case(phase="code", done=done, codex="accept")
        assert r.rc == 0 and r.read("codex_model") == model, (done, model, r.out)
    r = run_case(phase="code", done=12, codex_missing=True, agy="accept")
    assert r.rc == 20 and r.agy_calls == 0 and r.claude_calls == 0, (r.rc, r.out)


if __name__ == "__main__":
    test_review_fallbacks()
    print("review_fallback_test: all cases passed")
