# Instruction Evolution Adapter: <Environment Name>

Adapter version: `0.1.0`
Core protocol version: `2.0.0`
Status: `draft`

## Scope

Describe the repository, organization, or regulated environment covered by this adapter.

## Canonical Locations

- Instructions: `<path or discovery rule>`
- Proposals: `<path>`
- Evaluation artifacts: `<path>`
- Release policy: `<path to JSON derived from release-policy.example.json>`

## Artifact Materialization

Describe how remote sessions, pull requests, logs, and approval attestations are exported, redacted,
authenticated where required, and stored as local immutable files before `verify` or `gate`.

## Validation

List exact environment checks. Resolve the active skill directory instead of assuming an agent
vendor's discovery path.

```text
python <resolved-skill-directory>/scripts/validate_proposal.py lint <proposal.json>
python <resolved-skill-directory>/scripts/validate_proposal.py verify <proposal.json> --repo-root <repository>
python <resolved-skill-directory>/scripts/validate_proposal.py gate <proposal.json> --repo-root <repository> --policy <release-policy.json>
```

## Approval Provider

- Authoritative provider: `<GitHub, GitLab, local signature system, or other>`
- Principal identifier format: `<provider:stable-id>`
- Attestation export and authentication procedure: `<procedure or tool>`
- Required approval roles: `<roles represented in release-policy.json>`

## Additional Constraints

List project, stack, architecture, security, privacy, compliance, or release constraints that apply
only here.

## Adapter Evaluation

- [ ] Tested in the real target environment.
- [ ] Remote artifacts are authenticated before local materialization when required.
- [ ] Release policy is owner-controlled and versioned.
- [ ] Includes normal, edge, and stop/refusal scenarios where applicable.
- [ ] Does not weaken evidence qualification, holdout separation, approval, versioning, or rollback.
- [ ] Has its own semantic version and rollback reference.
