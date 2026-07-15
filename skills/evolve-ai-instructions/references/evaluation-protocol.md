# Evaluation Protocol

## Scope

Use this protocol for any instruction that influences an AI agent's development behavior: skills,
rules, prompts, policies, agent context files, checklists, templates, or orchestration procedures.
Keep domain-specific commands and conventions outside the core protocol.

## Evidence Gate

A qualifying item has a stable `artifact_ref`, an `independence_key`, and an observable finding.
Raw sessions, task outputs, diffs, logs, tests, reviews, telemetry, incidents, and direct user feedback
qualify. Generated summaries are navigation aids and corroboration only.

Pass the gate with either:

1. at least two qualifying items with different `independence_key` values; or
2. one critical incident with a stable `reproducer_ref`.

Different summaries of the same session are one source. Repeated model agreement without an external
artifact is not independent evidence.

## Change Level

| Level | Use when | Compatibility |
|---|---|---|
| `patch` | Clarifying wording or fixing an ambiguity without changing required behavior | Backward compatible |
| `minor` | Adding a trigger, scenario, output, gate, or optional capability | Backward compatible extension |
| `major` | Removing behavior or changing a required workflow, input, output, or approval contract | Potentially incompatible |

Use semantic versions. The candidate version must increase and match the declared level.

## Evaluation Design

Define observable criteria before running the candidate. Include:

- evidence-derived baseline cases that reproduce the known problem;
- at least one held-out case not used to design the change;
- a normal case, an edge case, and a refusal/stop case when they apply;
- identical task inputs and relevant context for baseline and candidate;
- output artifacts, tool traces, or deterministic assertions rather than confidence statements.

Do not reveal expected answers to an evaluating agent unless the task itself normally includes them.
Use a fresh context where practical. A candidate passes only when every required case passes and no
protected baseline behavior regresses.

## Lifecycle

`draft` records a hypothesis and incomplete evidence. `candidate` has passed the evidence gate and has
a rollback reference plus a frozen evaluation design. `accepted` additionally has complete passing
results and independent approval. `rejected` remains evidence for future work. `rolled-back` records
an accepted version that was reverted after a real-world regression.

## Approval and Rollback

The proposer and approver must be different identities. An AI may propose; a human owner or an
independent reviewer approves. Before activation, record the immutable pre-change Git commit or tag.
Commit the proposal with the candidate so the decision can be audited. Roll back with version control,
then add a new corrective proposal; never create parallel files such as `skill-old.md`.

For a self-change to this protocol, use the last accepted protocol version as the evaluator and require
human approval. A candidate protocol cannot define its own passing criteria or approve itself.

## Project Adapters

An adapter may add repository paths, test commands, artifact formats, compliance requirements, or
approval roles. It must not weaken the evidence, holdout, independence, version, or rollback gates.
Test each adapter in its real environment before marking it accepted.
