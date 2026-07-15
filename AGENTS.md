# AGENTS.md — Agent Instruction Kit

This repository contains portable behavioral artifacts for software-development AI agents.

## Source Ownership

- Canonical skill bodies live in `skills/<name>/SKILL.md`.
- `.agents/skills/` contains relative discovery symlinks only; never duplicate a skill body.
- `~/AI-Skills` is a generated installation target, never a development repository.
- Rules belong in `rules/`, prompts in `prompts/`, and agent-specific adapters in `configurations/`.

## Skill Contract

Every skill must be a directory containing:

- `SKILL.md` with only `name` and `description` discovery frontmatter;
- `manifest.json` with semantic version and canonical entrypoint;
- focused scripts, references, assets, and UI metadata only when required.

Complex public skills should provide canonical English `README.md` and maintained translations under
`docs/<language-code>/README.md`.

## Instruction Evolution

Any skill, rule, prompt, policy, or agent-configuration change must use
`skills/evolve-ai-instructions/SKILL.md`. Require qualifying evidence, frozen baseline and held-out
cases, semantic versioning, independent approval, and an immutable rollback reference. A candidate
must not approve itself or change acceptance criteria after seeing failures.

## Contribution Rules

- Work on a branch and submit a pull request; never push directly to `main`.
- Solo-maintainer mode temporarily permits merge without an approving review. Changes must still use
  a pull request and pass required CI. Restore owner plus collaborator approval when a second
  authorized account is available.
- Keep English canonical documentation and maintained translations synchronized.
- Do not commit secrets, private chat transcripts, credentials, generated caches, or `.DS_Store`.
- Keep project/vendor-specific behavior in adapters; do not weaken portable core gates.
- Use MIT-compatible contributed content and confirm the contributor has the right to submit it.

## Validation

```bash
uv sync --all-groups
uv run pytest
uv run ruff check .
uv run python scripts/install_skills.py --target /tmp/agent-instruction-kit-skills
uv run python scripts/install_skills.py --target /tmp/agent-instruction-kit-skills --check
```

Run the proposal validator for every changed instruction proposal. Verify symlinks resolve and both
language links work before completing a change.

## Language

- Source code, identifiers, commits, and canonical public documentation: English.
- Translations: `docs/<language-code>/` with the same filename and reciprocal links.
- Preserve established technical terms when translation would reduce precision.
