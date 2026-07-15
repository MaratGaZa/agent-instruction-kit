# Instruction Evolution Adapter: <Environment Name>

Adapter version: `0.1.0`  
Core protocol version: `1.0.0`  
Status: `draft`

## Scope

Describe the repository, product, organization, or regulated environment covered by this adapter.

## Canonical Locations

- Instructions: `<path or discovery rule>`
- Change proposals: `<path>`
- Evaluation artifacts: `<path>`
- Rules or policies: `<path>`

## Local Validation

List the exact commands or review procedures required by this environment. These checks extend the
core protocol; they do not replace its proposal validator or held-out behavioral evaluation.

```text
<validation command or manual check>
```

## Approval Roles

- Candidate author: `<role>`
- Independent approver: `<different role or human owner>`
- Emergency containment owner: `<role>`

## Additional Constraints

List stack, architecture, security, privacy, compliance, or release constraints that apply only here.

## Adapter Evaluation

- [ ] Tested in the real target environment.
- [ ] Includes at least one normal, edge, and stop/refusal scenario where applicable.
- [ ] Does not weaken evidence qualification or independence.
- [ ] Does not reuse evidence cases as held-out cases.
- [ ] Does not remove independent approval, semantic versioning, or rollback.
- [ ] Has its own version and rollback reference.
