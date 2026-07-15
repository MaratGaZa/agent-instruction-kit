---
name: evolve-ai-instructions
description: Improve AI skills, rules, prompts, agent instructions, and reusable development workflows from observed sessions, reviews, incidents, or evaluations. Use when repeated agent behavior suggests an instruction should be created or revised, when a proposed instruction change needs evidence and regression testing, or when an accepted change must be versioned, approved, promoted, or rolled back without binding the workflow to a project, stack, architecture, model, or agent vendor.
---

# Evolve AI Instructions

Create a reversible instruction change from evidence. Treat the instruction as a behavioral artifact:
compare the current and candidate versions, preserve held-out evaluation cases, and require an
independent promotion decision.

Protocol version: `1.0.0`.

## Workflow

1. Identify one target instruction and its current semantic version. Do not combine unrelated
   skills, rules, prompts, or policies in one proposal.
2. Collect raw evidence. A summary may locate a session, but it does not qualify without a stable
   reference to the underlying task, output, diff, log, review, incident, or test.
3. Read [the evaluation protocol](references/evaluation-protocol.md). Classify the proposed change
   as `patch`, `minor`, or `major` and state a falsifiable behavioral hypothesis.
4. Create a proposal from [the JSON template](assets/change-proposal.example.json). Keep evidence
   cases separate from at least one held-out case that did not motivate the change.
   If the environment needs local paths, commands, or approval roles, create a separate adapter from
   [the adapter template](assets/project-adapter.example.md).
5. Run the current and candidate instructions against the same evaluation inputs. Record observable
   outputs and pass/fail results; do not let the candidate author rewrite failed criteria afterward.
6. Validate the proposal:

   ```bash
   python .agents/skills/evolve-ai-instructions/scripts/validate_proposal.py <proposal.json>
   ```

7. Ask a human owner or an independent reviewer to accept or reject the candidate. The author must
   not approve the same proposal.
8. On acceptance, update the target's version and changelog, commit the exact candidate and proposal,
   and retain the pre-change Git reference as the rollback point. On regression, revert the accepted
   commit and mark the proposal `rolled-back`; do not maintain copied legacy bodies.

## Non-Negotiable Gates

- Do not edit or activate a target directly from chat memory or a generated summary.
- Require two independent qualifying evidence sources, or one critical incident plus a reproducer.
- Require baseline cases, held-out cases, explicit acceptance criteria, and candidate results.
- Do not use the same observation as both training evidence and held-out evaluation.
- Do not expose secrets, personal chat content, or sensitive logs in the proposal; store redacted
  references and minimum necessary excerpts.
- Do not let this skill approve a change to itself. Evaluate self-changes with a frozen prior version
  of the protocol and require human approval.
- Keep project, stack, framework, architecture, model, and vendor instructions in a separate adapter.
  The core protocol contains only evidence, evaluation, lifecycle, versioning, and rollback rules.

## Outputs

Produce:

- one machine-valid proposal;
- the candidate instruction diff;
- baseline and candidate evaluation records;
- an approval or rejection record;
- an immutable rollback reference for accepted changes.

Follow the target repository's canonical instruction-evolution rule when one exists. A local rule or
adapter may strengthen this protocol but must not weaken its gates.
