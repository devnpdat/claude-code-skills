# claude-code-skills

Reusable [Claude Code skills](https://docs.anthropic.com/en/docs/claude-code/skills) for working with coding agents. Each skill comes with **trigger evals** that check Claude actually picks it at the right time, and lint tests that run in CI.

| Skill | What it does |
|---|---|
| [`task-triage`](skills/task-triage/SKILL.md) | Sizes a task (small / medium / large / risky / investigation) and picks the smallest set of techniques that fits: spec-first, tests-first, parallel workers, independent review, evals, model routing. |
| [`agent-lead`](skills/agent-lead/SKILL.md) | Makes Claude a tech lead that delegates to cheaper worker agents through the [CC Desk](https://github.com/devnpdat/cc-desk) MCP server. It delegates by role with a `verify` command, reviews the diff 80/20, requests fixes and records lessons. |
| [`pre-review-gate`](skills/pre-review-gate/SKILL.md) | Before asking a human for review, loops self-review → fix → re-review (max 3 rounds) until there are zero blockers and every acceptance criterion has evidence. Ships with a [risk checklist](skills/pre-review-gate/references/risk-checklist.md). |

These skills are distilled from my daily workflow on a large .NET microservice codebase. Everything company-specific has been removed.

## Install

```bash
git clone https://github.com/devnpdat/claude-code-skills
cp -R claude-code-skills/skills/* ~/.claude/skills/        # all projects
# or: cp -R claude-code-skills/skills/<name> <repo>/.claude/skills/   # one project
```

## Evals

**Trigger evals** live in `evals/cases/*.json`. Each case is a prompt that should or shouldn't activate a skill. The runner copies only this repo's skills into a throwaway project, ignores your personal skills and MCP servers (`--setting-sources project --strict-mcp-config`), runs `claude -p` and checks which skill was invoked.

```bash
python3 evals/run_evals.py --model sonnet        # needs the claude CLI, logged in
python3 evals/run_evals.py --only agent-lead --runs 3
```

Latest run (Claude Sonnet, December 2026): **9/9 passed**. Each skill has 2 should-trigger cases and 1 should-not-trigger case.

**Lint tests** run offline in CI: frontmatter, name ↔ folder, description says *when* to use the skill, relative links resolve, and every skill has both positive and negative eval cases.

```bash
python3 -m unittest discover -s tests -v
```

## Writing a new skill

1. `skills/<kebab-name>/SKILL.md` with `name` and `description` frontmatter. The description must say **what** the skill does and **when** to use it, because that's all the model sees when deciding whether to load it.
2. Keep `SKILL.md` short. Move long material to `references/` and tell the model to read only the section it needs.
3. Add at least one should-trigger and one should-not-trigger case in `evals/cases/`, then run the evals.

## Contributing

Issues and pull requests are welcome, especially new eval cases that make a skill misfire.

## License

[MIT](LICENSE) © Nguyen Phu Dat
