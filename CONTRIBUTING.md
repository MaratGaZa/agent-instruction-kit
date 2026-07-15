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

The `main` branch is protected. While the repository has one maintainer, pull requests may merge
without an approving review. Required CI must still pass, conversations must be resolved, and direct
or force pushes remain prohibited. Use squash merge so `main` retains one auditable commit per pull
request.

This is a temporary solo-maintainer exception. When a second authorized account is available, restore
required code-owner approval plus one additional independent approval. Instruction proposals still
record an independent human promotion decision; the exception changes GitHub enforcement, not the
evidence and rollback protocol.

## Licensing

By submitting a contribution, you agree that it may be distributed under the repository's MIT
License and confirm that you have the right to provide it.
