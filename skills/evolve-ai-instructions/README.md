# `evolve-ai-instructions` Structure

[Русская версия](docs/ru/README.md)

`evolve-ai-instructions` is more than a plain runbook. It is a portable instruction-evolution kit
that combines an agent workflow, an evaluation protocol, reusable output templates, and deterministic
validation.

```text
evolve-ai-instructions/
├── SKILL.md
├── README.md
├── manifest.json
├── agents/
│   └── openai.yaml
├── references/
│   └── evaluation-protocol.md
├── assets/
│   ├── change-proposal.example.json
│   ├── project-adapter.example.md
│   └── release-policy.example.json
├── docs/
│   └── ru/
│       └── README.md
└── scripts/
    └── validate_proposal.py
```

## `SKILL.md`

This is the canonical agent entrypoint. Codex and compatible agents initially inspect only its
discovery metadata:

```yaml
name: evolve-ai-instructions
description: ...
```

The agent uses `description` to decide whether the skill applies. The full body is loaded only after
selection and contains the required workflow, resource links, outputs, and non-negotiable gates.

## `manifest.json`

The manifest stores package-level identity and versioning:

```json
{
  "name": "evolve-ai-instructions",
  "version": "2.0.0",
  "protocol_schema_version": "2.0.0",
  "canonical_entrypoint": "SKILL.md"
}
```

`version` tracks changes to the complete skill package. `protocol_schema_version` changes only when
the proposal contract changes incompatibly. They intentionally evolve independently. Version data is
kept outside `SKILL.md` so discovery frontmatter remains limited to `name` and `description`.

## `agents/openai.yaml`

This optional file provides Codex and ChatGPT UI metadata:

- display name;
- short description;
- default invocation prompt;
- optional implicit-invocation policy;
- optional tool dependencies.

It does not duplicate the skill workflow.

## `references/evaluation-protocol.md`

This reference defines the detailed evaluation model:

- qualifying and independent evidence;
- baseline and candidate behavior;
- holdout construction;
- patch, minor, and major change levels;
- approval and rollback;
- safe evolution of the protocol itself.

Keeping these details outside `SKILL.md` implements **progressive disclosure**: an agent loads the
larger reference only when it performs an instruction-evolution task.

## `assets/change-proposal.example.json`

This is a machine-readable template for an instruction-change proposal. JSON is used because it is
unambiguous, model-independent, suitable for CI, and deterministic to validate.

The v2 proposal records hashed candidate, evidence, evaluator, input, output, tool-trace, approval,
and rollback data. Cases link to frozen criteria, and every accepted baseline/candidate run records a
criterion-level result and rationale.

## `assets/release-policy.example.json`

The release-policy template is the portable boundary between core validation and local identity
governance. It lists trusted principal/provider pairs, their roles, and roles required for promotion.
Projects own and version the concrete policy; the core skill contains no project identities.

## `assets/project-adapter.example.md`

This template isolates environment-specific behavior from the portable core. An adapter can add:

- repository paths;
- validation commands;
- approval roles;
- authenticated export of provider attestations and remote artifacts;
- security and compliance requirements;
- stack or architecture constraints.

An adapter may strengthen the core protocol but cannot remove its evidence, holdout, approval,
versioning, or rollback gates.

## `scripts/validate_proposal.py`

The dependency-free Python validator exposes cumulative validation levels:

- `lint` checks schema, lifecycle, semantic versions, evidence gates, cases, runs, criterion results,
  timestamps, and artifact metadata without reading referenced state;
- `verify` also resolves local artifacts, validates SHA-256, confirms the target file, and resolves
  the full rollback commit in a supplied Git repository;
- `gate` also requires an accepted proposal and applies a supplied approval policy.

Example portable invocation:

```bash
python <resolved-skill-directory>/scripts/validate_proposal.py lint <proposal.json>
python <resolved-skill-directory>/scripts/validate_proposal.py verify <proposal.json> \
  --repo-root <repository>
python <resolved-skill-directory>/scripts/validate_proposal.py gate <proposal.json> \
  --repo-root <repository> --policy <release-policy.json>
```

The validator does not judge prose, prove causal independence, or authenticate a remote account. A
human reviews semantic quality, and a provider-specific adapter obtains authoritative attestations
when required. Consequently, its messages distinguish valid structure, verified artifacts, and a
policy-backed release gate.

## Language Layout

English is the canonical public documentation language. Maintained translations use
`docs/<language-code>/README.md`; the Russian version is in `docs/ru/README.md`. Both versions describe
the same package contract and must be updated together when that contract changes.
