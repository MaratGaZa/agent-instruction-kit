# Contributing

Thank you for contributing portable AI-agent instructions for software development.

## Before Opening a Pull Request

1. Open or reference an issue describing the behavioral problem or missing reusable workflow.
2. Keep one canonical artifact per behavior. Do not submit tool-specific copied bodies.
3. For instruction changes, create a proposal under `governance/proposals/` using
   `evolve-ai-instructions` and record evidence, baseline, held-out cases, results, version, and
   rollback.
4. Add or update deterministic tests where the contract can be checked mechanically.
5. Update canonical English documentation and every maintained translation affected by the change.

## Adding a Skill

Create `skills/<name>/SKILL.md` and `manifest.json`. Use lower-case hyphenated names. Add only the
resources required by the workflow. Create a relative symlink at `.agents/skills/<name>` so compatible
agents can discover the canonical package without duplication.

## Validation

```bash
uv sync --all-groups
uv run pytest
uv run ruff check .
uv run python scripts/install_skills.py --target /tmp/agent-instruction-kit-skills
uv run python scripts/install_skills.py --target /tmp/agent-instruction-kit-skills --check
```

## Review and Merge Policy

The `main` branch is protected. Every merge requires two approvals:

- one approval from code owner and repository owner `@MaratGaZa`;
- one approval from another authorized collaborator.

Required CI must pass, conversations must be resolved, and stale approvals are dismissed after new
changes. Contributors cannot approve their own promotion. Use squash merge so `main` retains one
reviewed commit per pull request.

## Licensing

By submitting a contribution, you agree that it may be distributed under the repository's MIT
License and confirm that you have the right to provide it.
