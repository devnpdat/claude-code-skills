---
name: pre-review-gate
description: Self-review a branch the way a strict reviewer would, and loop review → fix → re-review (max 3 rounds) until there are zero blocking findings and every acceptance criterion has evidence, BEFORE asking a human for review or opening the PR/MR. Use when the user says "ready for review?", "self-review", "check my PR/MR", "prepare the review request", or a reviewer's previous round failed.
---

# Pre-review gate

A review fails if any **blocker** or **major** finding *introduced by this change* remains. Pre-existing tech debt doesn't count.
Unmet acceptance criteria count as major. Goal before asking a human: **0 blockers, 0 majors, every AC backed by evidence.**

Typical misses, roughly in order of frequency:
- an acceptance criterion only half implemented;
- race conditions or duplicate processing;
- missing null or validation checks;
- message-queue handling;
- contract or mapping drift;
- swallowed errors.

About one finding in five is a **partial fix**: one path got fixed, its sibling paths didn't, or the fix itself fails open.

## The loop (mandatory, max 3 rounds)

1. Get exactly the diff the reviewer will see: `git fetch -q && git diff origin/<target>...HEAD`. Note any uncommitted changes separately.
2. Review it with steps 1-3 below.
   In round 1, also get one independent pass. Start a fresh session or a read-only worker with only the AC and the diff, and **none** of your conclusions. Re-check each of its findings in the code before counting it.
3. Zero blockers, zero majors and every AC ✅ → exit and write the report.
4. Otherwise fix the issues, run the sibling-path sweep on the fix, and make build and tests pass. Then do another round on the changed parts, with the full AC table again.

**Stop early and ask the user** when:
- the same finding survives 2 rounds;
- a finding needs a business decision or is out of scope. Never skip one silently;
- 3 rounds are used up.

## 1. Acceptance criteria ↔ diff

Build a table with one row per AC, marked ✅ / ⚠️ / ❌, with `file:line` as evidence.
- An AC with no code in the diff: implement it, or state in the description where it lives (another PR, another repo).
- Business guards belong in the command that writes, not only in a read or precheck endpoint, because a direct API call bypasses those.
- Every path of the same business flow gets the same rule: single and batch, v1 and v2, queue and REST, preview and commit, cache and DB fallback.
- Persisted fields exist everywhere they need to: entity, DTO, mapping, cache and migration (with rollback).
- Constants sent to external systems match the spec character for character.
- Read the AC word by word: count the unit the AC actually names, and handle edge cases such as empty input or a missing extension.
- Unrelated changes (scope creep) → split them out, or justify them in the description.

## 2. Risk areas (read only the sections the diff touches)

See [`references/risk-checklist.md`](references/risk-checklist.md): transactions and concurrency · messaging · error handling and fail-open · null and validation · contracts · security and PII · database and search · cache · money · time, config and logging.

## 3. Sibling-path sweep

For every change, `grep` the function, DTO, rule and constant names. Fix all the places that share the behaviour, or write down why a place doesn't need it.

## 4. When fixing a reviewer's findings

- Fix at the data source, not only at the caller. Re-read the AC the finding cites.
- Re-read your fix as the reviewer would. Did it create a new fail-open, such as silent filtering, an empty list read as "none", or a broad catch?
- If you disagree, reply in the thread with evidence (logs, tests, docs). Silence reads as "still broken".
- In the description, list each earlier finding and how it was handled.

## Report (local, don't commit)

`docs/<ticket>-precheck.md`:
- HEAD sha, branch, target, rounds;
- the AC table;
- findings fixed in each round;
- remaining findings with reasons;
- notes for the PR description (feature flags, manual DDL, deploy order);
- verdict.

```
## ✅/❌ Self-review — PASS/FAIL
### Scope (AC ↔ diff)  — per AC: ✅/⚠️/❌ file:line ; ➕ out of scope
### 🔴 Blocker   — file:line — problem — impact — suggested fix
### 🟡 Major
### 🟢 Minor / tech debt (not counted)
```

Only announce "ready for review" when the report says PASS **and** `report sha == git rev-parse HEAD == git rev-parse origin/<branch>`, meaning what you reviewed is exactly what was pushed. A new commit means the gate runs again on the new diff.
Never commit, push or send the review request without the user's go-ahead.
