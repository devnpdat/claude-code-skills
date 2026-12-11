---
name: task-triage
description: Size a coding or investigation task in one minute and pick the smallest set of agent techniques that fits (spec-driven, test-first, parallel workers, independent review, evals, background watch, model routing). Use at the start of any non-trivial coding or debugging task, or when the user asks "how should we approach this", "which technique", "is spec-driven worth it here".
---

# Task triage

Goal: don't apply every technique to every task. Classify the task, pick a just-enough toolkit, and tell the user in one line what you picked and why.

## Step 1: classify (take the largest size that matches)

| Size | Signals |
|---|---|
| S, small | 1 file, < 30 min, typo / config / bug with a known cause |
| M, medium | 2-5 files, one module, half a day, existing tests |
| L, large | several modules or repos, ≥ 1 day, has a written spec, touches DB / API / money |
| R, risky | auth, money, migrations, shared data, deletes, concurrency. Add this on top of S/M/L |
| X, investigation | cause unknown (prod bug, "why does it return X") |

## Step 2: toolkit by size

| Technique | S | M | L | R | X |
|---|---|---|---|---|---|
| Do it yourself, no delegation | ✅ | | | | |
| Delegate to a worker agent with a `verify` command (see `agent-lead`) | | ✅ | ✅ | | |
| Spec first: `requirements.md` → `design.md` → `tasks.md`, human approves before code | | | ✅ | ✅ | |
| Tests first from acceptance criteria (tester writes failing tests, coder makes them pass) | | ✅ | ✅ | ✅ | |
| Parallel workers in separate git worktrees | | | ✅ when parts don't share files | | |
| Independent review (fresh session that only sees the spec and the diff) | | | ✅ | ✅ | |
| Pre-review gate before asking a human (see `pre-review-gate`) | | ✅ | ✅ | ✅ | |
| Browser check of the UI after the change | | UI | UI | | |
| Run long builds in the background and get woken up, don't poll | | long CI | ✅ | | |
| Investigate first: hypotheses + evidence (`file:line`, log lines) before any fix | | | | | ✅ |
| Ask the user before acting | | | to approve the spec | ✅ always | before touching shared environments |

## Step 3: route models

- Formatting, renames, cleanup → the smallest, cheapest model.
- Routine code, tests and reviews → a mid-tier model.
- The strongest model only for understanding the request, writing the spec or plan, making decisions, and reviewing the risky parts.
- Agents without prompt caching resend the whole history every turn. Keep their sessions short, one job each, and name the files to read.

## Step 4: context

- Before delegating, read the domain notes, decision log and repo lessons that apply.
- Give a worker only the spec section and files it needs, never the whole document.
- If you've had to correct the same mistake twice, record it as a lesson for that repo.

## Step 5: measure

- When you change a shared prompt, a model or a big skill, run the eval suite before and after and compare pass rate and tokens.
  With no eval suite, say "not measured". Never claim "better" without data.
- At the end, report rounds, verify results and tokens.

## Reporting (one line, at the start)

`Technique: <size> → <toolkit>. Why: <short>.` Example: `Technique: L+R → spec, tests first, independent review, pre-review gate. Why: touches refunds and a migration.`

If the user says "quick" or "skip the spec", drop the spec and the reviewer. Still keep `verify` and the ask-first rules.
