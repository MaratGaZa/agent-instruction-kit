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
│   └── project-adapter.example.md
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
  "version": "1.0.1",
  "protocol_schema_version": "1.0.0",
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

The proposal records the target, versions, hypothesis, evidence, baseline and holdout cases, results,
approval, and rollback reference.

## `assets/project-adapter.example.md`

This template isolates environment-specific behavior from the portable core. An adapter can add:

- repository paths;
- validation commands;
- approval roles;
- security and compliance requirements;
- stack or architecture constraints.

An adapter may strengthen the core protocol but cannot remove its evidence, holdout, approval,
versioning, or rollback gates.

## `scripts/validate_proposal.py`

The dependency-free Python validator checks deterministic invariants rather than subjective output
quality:

- semantic version compatibility;
- sufficient independent evidence;
- the critical-incident reproducer exception;
- baseline/holdout separation;
- complete evaluation results;
- self-approval prevention;
- a verified rollback reference.

The AI agent performs semantic analysis; the script enforces the parts that must remain mechanical and
repeatable.

## Language Layout

English is the canonical public documentation language. Maintained translations use
`docs/<language-code>/README.md`; the Russian version is in `docs/ru/README.md`. Both versions describe
the same package contract and must be updated together when that contract changes.
