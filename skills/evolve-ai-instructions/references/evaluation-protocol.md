# Evaluation Protocol

## Contents

1. Scope and evidence
2. Proposal artifacts
3. Evaluation design
4. Lifecycle
5. Validation levels
6. Approval and rollback
7. Project adapters

## Scope and Evidence

Apply this protocol to skills, rules, prompts, policies, agent context, checklists, templates, and
orchestration procedures that influence AI development behavior.

A qualifying evidence item has a stable id, qualifying kind, retained artifact with SHA-256,
independence key, and observable finding. Pass the evidence gate with two qualifying items having
different independence keys, or one critical incident with a retained reproducer. Summaries are
navigation aids only. Different keys are claims of independence, not proof; reviewers must reject
keys that refer to copied or causally dependent observations.

## Proposal Artifacts

Every mechanically verified file uses this object:

```json
{"ref": "relative/or/absolute/path", "sha256": "64-lowercase-hex-characters"}
```

Relative references resolve from the proposal directory. Core `verify` accepts local paths and
`file://` references. Remote or custom URI schemes require an adapter that materializes and
authenticates the artifact locally before core verification.

Candidate-or-later proposals retain:

- candidate diff;
- evidence and any critical reproducer;
- evaluator system, model, and configuration;
- separate baseline and held-out inputs;
- observable acceptance criteria;
- the full pre-change Git commit.

Accepted proposals additionally retain baseline and candidate output plus tool trace for every case,
criterion-level pass/fail and rationale, and an approval attestation.

## Evaluation Design

Define criteria and inputs before running the candidate. Include evidence-derived baseline cases and
at least one held-out case that did not motivate the change. Add normal, edge, and refusal/stop cases
when applicable. Run current and candidate instructions with the same task input and relevant
context. Record evaluator system, exact model identifier, and configuration artifact.

Each case links to the criteria it exercises. Each baseline and candidate run must cover those
criteria, retain output and tool trace, and explain each decision. Every candidate result must pass;
held-out behavior that passed under the baseline must remain passing.

## Change Level

| Level | Contract |
|---|---|
| `patch` | Clarification without a required behavioral change |
| `minor` | Backward-compatible trigger, scenario, output, gate, or optional capability |
| `major` | Incompatible required workflow, input, output, lifecycle, or approval change |

The semantic version must increase consistently with the selected level.

## Lifecycle

| Status | Required state |
|---|---|
| `draft` | Target, versions, hypothesis, and summary; evidence and evaluation may be incomplete |
| `candidate` | Evidence gate passed; diff, inputs, criteria, evaluator, and rollback commit frozen |
| `accepted` | Complete passing runs plus independent approval attestation |
| `rejected` | Decision timestamp and reason; candidate completeness is not required |
| `rolled-back` | Previously accepted record plus execution timestamp, regression, and post-check artifacts |

Never convert a failed candidate into a passing record by changing frozen criteria. Create a new
proposal or explicitly reject the candidate.

## Validation Levels

`lint` checks only deterministic proposal structure. `verify` adds artifact existence and digest
checks plus Git commit resolution. `gate` adds an approval policy and permits release only for an
accepted proposal. Success messages intentionally distinguish these guarantees.

The core validator cannot determine whether prose is true, prove causal independence, authenticate a
remote reviewer, or judge output quality. Human review and provider-specific adapters remain
mandatory where those guarantees matter.

## Approval and Rollback

An accepted proposal records a globally meaningful `principal_id`, provider, RFC 3339 decision time,
decision, and hashed attestation. The gate requires an external policy that lists trusted principals,
providers, roles, and required approval roles. Exact identifiers avoid heuristic identity
normalization. The accepted proposal records the policy digest, and `gate` rejects a different
supplied policy. The policy and attestation are auditable records; an adapter must obtain them from
the authoritative identity provider when identity authentication is required.

The rollback commit must be a full hash and resolve to a commit in the supplied repository. Revert
through version control; do not maintain copied legacy instruction bodies.

For a self-change, use the last accepted protocol and evaluator. The candidate cannot define its own
acceptance criteria or approve itself.

## Project Adapters

Adapters may define repository locations, artifact materialization, provider API checks, trusted
principals, test commands, privacy rules, or compliance requirements. Test an adapter in its real
environment. It may strengthen evidence, holdout, approval, version, and rollback gates but must not
weaken them.
