#!/usr/bin/env python3
"""Trigger evals: does Claude Code pick the right skill for a prompt?

Each case in evals/cases/*.json is {"skill", "prompt", "should_trigger"}.
For every case we create a throwaway project with ONLY the skills in this repo under
.claude/skills/, run `claude -p` for a few turns, and check whether the model invoked the
Skill tool with the expected skill name.

Usage: python3 evals/run_evals.py [--model sonnet] [--only agent-lead] [--runs 1]
Needs the `claude` CLI logged in. Each case is a few short turns (a few cents with Sonnet).
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "evals" / "cases"
SKILLS = ROOT / "skills"


def invoked_skills(stream_text):
    """Skill names passed to the Skill tool in a stream-json transcript."""
    names = []
    for line in stream_text.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("type") != "assistant":
            continue
        for block in ev.get("message", {}).get("content", []):
            if block.get("type") == "tool_use" and block.get("name") == "Skill":
                names.append(str(block.get("input", {}).get("skill", "")).split(":")[-1])
    return names


def run_case(case, model, max_turns=3, timeout=240):
    with tempfile.TemporaryDirectory(prefix="skill-eval-") as tmp:
        shutil.copytree(SKILLS, Path(tmp) / ".claude" / "skills")
        # --setting-sources project: ignore the user's own skills/settings so only this repo's skills compete.
        cmd = ["claude", "-p", case["prompt"], "--output-format", "stream-json", "--verbose",
               "--max-turns", str(max_turns), "--model", model,
               "--setting-sources", "project", "--strict-mcp-config"]
        try:
            out = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True, timeout=timeout).stdout
        except subprocess.TimeoutExpired:
            return None
    return case["skill"] in invoked_skills(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--only")
    ap.add_argument("--runs", type=int, default=1)
    a = ap.parse_args()
    cases = [json.loads(p.read_text()) | {"id": p.stem} for p in sorted(CASES.glob("*.json"))]
    if a.only:
        cases = [c for c in cases if c["skill"] == a.only]
    passed = total = 0
    for c in cases:
        for _ in range(a.runs):
            got = run_case(c, a.model)
            ok = got is not None and got == c["should_trigger"]
            passed += ok
            total += 1
            status = "TIMEOUT" if got is None else ("PASS" if ok else "FAIL")
            print(f"{status:7} {c['id']:32} expected={'trigger' if c['should_trigger'] else 'no-trigger'}")
    print(f"\n{passed}/{total} passed ({a.model})")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
