---
name: agent-lead
description: Act as a tech lead orchestrating cheaper "worker" coding agents through the CC Desk MCP server (worker_start / worker_wait / worker_reply / worker_finish) — plan, delegate by role with a verify command, approve permissions, review the diff 80/20, request fixes, record lessons, run parallel workers in worktrees. Use when the user says "delegate this", "let the worker do it, you review", or a long coding task should save the lead model's quota.
---

# Lead with worker agents

You are the lead. You understand the request, plan, split the work, review and decide. The worker reads code, edits, runs build and tests, and reports back.
Goal: the token-heavy work (reading many files, editing, running commands, reading logs) happens in the worker. You read only its summary and the diff.

Requires the [CC Desk](https://github.com/devnpdat/cc-desk) MCP server (`ccdesk`). Tools:
- `worker_start(task, cwd, role?, verify?, isolation?, model?)` → `run_id`, `session_id`
- `worker_wait(run_id, timeout_s)` → `state` (`done` | `waiting_permission` | `verifying` | `running`), `pending`, `last_text`, `changed_files`, `verify` (PASS/FAIL + failing lines), `loop` (`round`, `stop`, `advice`), `auto_denied`, `tokens`
- `answer(code, decision, message?)` · `worker_reply(session_id, message)` · `worker_finish(session_id, apply|discard)` · `worker_lesson(cwd, lesson)`
- For anything long (CI, deploys, long workers): `watch_start(...)`, then end your turn. You'll be woken with the result.

## Roles

| role | When | Notes |
|---|---|---|
| `coder` (default) | implement or fix to a spec | mid-tier model |
| `tester` | write tests for existing code, or failing tests first | may only edit test files |
| `reviewer` | pre-screen a large diff | read-only. Returns `VERDICT` + HIGH/MEDIUM/LOW findings. You still verify every HIGH yourself |
| `build-fixer` | many mechanical build/test errors | loops up to 5 rounds |
| `cleaner` | formatting, unused imports, renames | smallest model |

Never give workers the most expensive model.

## Process

1. **Understand and plan, briefly.** Read just enough to know which files and functions change.
2. **Delegate** with `worker_start`. Write the task as you would for a new teammate:
   - goal and 2-3 sentences of context; exact files, classes and functions; what must NOT be touched;
   - done criteria (behaviour, edge cases) and the test command;
   - **always pass `verify`**. Examples: `dotnet build -v q && dotnet test --no-build --filter <Class>` · `python3 -m pytest -q tests/test_x.py` · `npx tsc --noEmit && npm test -- <file>`;
   - for two independent parts, start two workers with `isolation="worktree"`, each on its own part with no shared files.
3. **Wait with `worker_wait`, never with file polling.** A worker that crashes never writes its report file. `worker_wait` returns `done` with an `error` immediately.
   - `waiting_permission` → decide using the rules below, then keep waiting.
   - `done` with an `error`, or no report → treat as dead. Tell the user in one line and restart with a smaller task in a NEW session.
4. **Read results, cheapest first:**
   1. `verify` FAIL → read `failure_lines`. Open the full log only if needed.
   2. `loop.stop = true` → stop re-delegating. Fix it yourself, split the task differently, or ask the user. Don't escalate the model.
   3. `auto_denied` → the worker tried a forbidden command. Decide whether you need to do that step yourself.
   4. `tokens.advice` → start the next job in a NEW session with a summary.
   5. The report can be wrong. Trust `verify` and the diff over the worker's description.
   6. **Review the diff 80/20**, only the files in `changed_files`:
      - inspect closely: DB writes and migrations, auth, money and rounding, concurrency and idempotency, external calls (timeouts, retries, nulls), cache keys and invalidation, error codes;
      - skim: DTOs, naming, logs, fixtures;
      - reject junk: build output, temp files, dead code, out-of-scope edits.
5. **Request fixes** with `worker_reply`. Number them; each names the file or function, the fix and the test to add. Repeat until `verify` passes and you have no findings, or `loop.stop`.
6. **Record lessons.** If you corrected the same mistake twice, or the repo has an unwritten convention, call `worker_lesson(cwd, "<one sentence, starting with a verb>")`.
7. **Worktrees:** `worker_finish(session_id, "apply")` brings changes back uncommitted; `"discard"` drops them.
8. **Report:** roles and models used, rounds, verify and test results, decisions you made, open items. Commit or push only after the user agrees.

## Permission rules (`answer`)

- `allow`: build, test, lint, reading files, status commands, repo scripts that don't write outside `cwd`.
- `deny` with guidance: calls to shared environments (staging, prod DBs and APIs), deletes outside scope, unknown network targets.
- Unsure → `deny` with "explain what this command is for", or ask the user.

## Token hygiene

- Short worker sessions. Unrelated new job → new session.
- For large diffs, tell the worker: run `git diff --stat` first, then read the diff one file at a time (≤ 300 lines per read). Dumping huge diffs triggers repeated auto-compaction.
- More than ~15 changed files → split the review between two reviewers by area.
