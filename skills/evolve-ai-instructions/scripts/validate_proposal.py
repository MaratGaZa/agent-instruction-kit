#!/usr/bin/env python3
"""Lint, verify, or gate an evidence-driven instruction change proposal."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "2.0.0"
POLICY_SCHEMA_VERSION = "1.0.0"
SEMVER_RE = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
COMMIT_RE = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
STATUSES = {"draft", "candidate", "accepted", "rejected", "rolled-back"}
LEVELS = {"patch", "minor", "major"}
CASE_KINDS = {"baseline", "holdout"}
VARIANTS = {"baseline", "candidate"}
QUALIFYING_EVIDENCE = {
    "raw-session",
    "task-output",
    "diff",
    "log",
    "test",
    "review",
    "telemetry",
    "incident",
    "user-feedback",
}
PLACEHOLDER_MARKERS = ("<", "TODO", "YYYYMMDD", "YYYY-MM-DD", "placeholder")


def _mapping(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _required_text(container: dict[str, Any], field: str, path: str, errors: list[str]) -> str:
    value = _text(container.get(field))
    if not value:
        errors.append(f"{path}.{field} is required")
    return value


def _timestamp(value: Any, field: str, errors: list[str]) -> None:
    text = _text(value)
    if not text:
        errors.append(f"{field} is required")
        return
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        errors.append(f"{field} must be an RFC 3339 timestamp")
        return
    if parsed.tzinfo is None:
        errors.append(f"{field} must include a UTC offset")


def _semver(value: Any, field: str, errors: list[str]) -> tuple[int, int, int] | None:
    match = SEMVER_RE.fullmatch(_text(value))
    if not match:
        errors.append(f"{field} must be a semantic version such as 1.2.3")
        return None
    return tuple(int(part) for part in match.groups())


def _validate_version_bump(
    current: tuple[int, int, int] | None,
    candidate: tuple[int, int, int] | None,
    level: str,
    errors: list[str],
) -> None:
    if current is None or candidate is None or level not in LEVELS:
        return
    if candidate <= current:
        errors.append("target.candidate_version must be greater than target.current_version")
    elif level == "patch" and candidate[:2] != current[:2]:
        errors.append("a patch change must preserve the current major and minor versions")
    elif level == "minor" and not (
        candidate[0] == current[0] and candidate[1] > current[1]
    ):
        errors.append("a minor change must preserve major and increase minor")
    elif level == "major" and candidate[0] <= current[0]:
        errors.append("a major change must increase major")


def _artifact(
    value: Any,
    field: str,
    errors: list[str],
    *,
    required: bool = True,
) -> dict[str, Any]:
    artifact = _mapping(value)
    if not artifact and not required:
        return {}
    ref = _required_text(artifact, "ref", field, errors)
    digest = _required_text(artifact, "sha256", field, errors)
    if digest and not SHA256_RE.fullmatch(digest):
        errors.append(f"{field}.sha256 must contain 64 lowercase hexadecimal characters")
    if ref and any(marker.lower() in ref.lower() for marker in PLACEHOLDER_MARKERS):
        errors.append(f"{field}.ref contains a placeholder")
    return artifact


def _lint_evidence(root: dict[str, Any], status: str, errors: list[str]) -> None:
    if status in {"draft", "rejected"}:
        return
    evidence = _list(root.get("evidence"))
    qualifying: list[dict[str, Any]] = []
    for index, raw_item in enumerate(evidence):
        item = _mapping(raw_item)
        path = f"evidence[{index}]"
        kind = _required_text(item, "kind", path, errors)
        _required_text(item, "id", path, errors)
        _required_text(item, "independence_key", path, errors)
        _required_text(item, "finding", path, errors)
        _artifact(item.get("artifact"), f"{path}.artifact", errors)
        if item.get("critical") is True:
            _artifact(item.get("reproducer"), f"{path}.reproducer", errors)
        if kind in QUALIFYING_EVIDENCE:
            qualifying.append(item)

    keys = {_text(item.get("independence_key")) for item in qualifying}
    critical = any(item.get("critical") is True and _mapping(item.get("reproducer")) for item in qualifying)
    if len(keys - {""}) < 2 and not critical:
        errors.append(
            "evidence gate requires two independent qualifying sources or one critical source "
            "with a reproducer"
        )


def _lint_evaluation(root: dict[str, Any], status: str, errors: list[str]) -> None:
    if status not in {"candidate", "accepted", "rolled-back"}:
        return
    evaluation = _mapping(root.get("evaluation"))
    evaluator = _mapping(evaluation.get("evaluator"))
    _required_text(evaluator, "system", "evaluation.evaluator", errors)
    _required_text(evaluator, "model", "evaluation.evaluator", errors)
    _artifact(evaluator.get("configuration"), "evaluation.evaluator.configuration", errors)

    criteria = [_mapping(item) for item in _list(evaluation.get("criteria"))]
    criterion_ids: set[str] = set()
    if not criteria:
        errors.append("evaluation.criteria must contain at least one criterion")
    for index, criterion in enumerate(criteria):
        path = f"evaluation.criteria[{index}]"
        criterion_id = _required_text(criterion, "id", path, errors)
        _required_text(criterion, "statement", path, errors)
        if criterion_id in criterion_ids:
            errors.append(f"{path}.id must be unique")
        criterion_ids.add(criterion_id)

    cases = [_mapping(item) for item in _list(evaluation.get("cases"))]
    case_ids: set[str] = set()
    kinds: set[str] = set()
    if not cases:
        errors.append("evaluation.cases must contain baseline and holdout cases")
    for index, case in enumerate(cases):
        path = f"evaluation.cases[{index}]"
        case_id = _required_text(case, "id", path, errors)
        kind = _required_text(case, "kind", path, errors)
        if kind not in CASE_KINDS:
            errors.append(f"{path}.kind must be baseline or holdout")
        kinds.add(kind)
        if case_id in case_ids:
            errors.append(f"{path}.id must be unique")
        case_ids.add(case_id)
        _artifact(case.get("input"), f"{path}.input", errors)
        linked = [_text(value) for value in _list(case.get("criteria"))]
        if not linked or any(not value for value in linked):
            errors.append(f"{path}.criteria must contain criterion ids")
        unknown = set(linked) - criterion_ids
        if unknown:
            errors.append(f"{path}.criteria contains unknown ids: {', '.join(sorted(unknown))}")
    if kinds != CASE_KINDS:
        errors.append("evaluation.cases must include both baseline and holdout kinds")

    if status in {"accepted", "rolled-back"}:
        _lint_runs(evaluation, cases, criterion_ids, errors)


def _lint_runs(
    evaluation: dict[str, Any],
    cases: list[dict[str, Any]],
    criterion_ids: set[str],
    errors: list[str],
) -> None:
    case_criteria = {
        _text(case.get("id")): {_text(value) for value in _list(case.get("criteria"))}
        for case in cases
    }
    expected = {
        (case_id, variant) for case_id in case_criteria for variant in VARIANTS
    }
    observed: set[tuple[str, str]] = set()
    for index, raw_run in enumerate(_list(evaluation.get("runs"))):
        run = _mapping(raw_run)
        path = f"evaluation.runs[{index}]"
        case_id = _required_text(run, "case_id", path, errors)
        variant = _required_text(run, "variant", path, errors)
        if variant not in VARIANTS:
            errors.append(f"{path}.variant must be baseline or candidate")
        key = (case_id, variant)
        if key in observed:
            errors.append(f"{path} duplicates run {case_id}/{variant}")
        observed.add(key)
        if key not in expected:
            errors.append(f"{path} references an unknown case or variant")
        _artifact(run.get("output"), f"{path}.output", errors)
        _artifact(run.get("tool_trace"), f"{path}.tool_trace", errors)
        results = [_mapping(item) for item in _list(run.get("criterion_results"))]
        result_ids: set[str] = set()
        for result_index, result in enumerate(results):
            result_path = f"{path}.criterion_results[{result_index}]"
            result_id = _required_text(result, "criterion_id", result_path, errors)
            if result.get("passed") not in {True, False}:
                errors.append(f"{result_path}.passed must be a boolean")
            _required_text(result, "rationale", result_path, errors)
            if result_id in result_ids:
                errors.append(f"{result_path}.criterion_id must be unique within the run")
            result_ids.add(result_id)
        required_results = case_criteria.get(case_id, criterion_ids)
        if result_ids != required_results:
            errors.append(f"{path}.criterion_results must cover every criterion linked to the case")
        if variant == "candidate" and any(result.get("passed") is not True for result in results):
            errors.append(f"{path} candidate must pass every evaluation criterion")
    missing = expected - observed
    if missing:
        formatted = ", ".join(f"{case}/{variant}" for case, variant in sorted(missing))
        errors.append(f"evaluation.runs is missing: {formatted}")


def _lint_approval(root: dict[str, Any], status: str, errors: list[str]) -> None:
    if status not in {"accepted", "rolled-back"}:
        return
    approval = _mapping(root.get("approval"))
    _required_text(approval, "principal_id", "approval", errors)
    _required_text(approval, "provider", "approval", errors)
    if approval.get("decision") != "accepted":
        errors.append("approval.decision must be accepted")
    _timestamp(approval.get("decided_at"), "approval.decided_at", errors)
    _artifact(approval.get("attestation"), "approval.attestation", errors)
    _artifact(approval.get("policy"), "approval.policy", errors)


def _lint_rollback(root: dict[str, Any], status: str, errors: list[str]) -> None:
    if status not in {"candidate", "accepted", "rolled-back"}:
        return
    rollback = _mapping(root.get("rollback"))
    _required_text(rollback, "strategy", "rollback", errors)
    commit = _required_text(rollback, "commit", "rollback", errors)
    if commit and not COMMIT_RE.fullmatch(commit):
        errors.append("rollback.commit must be a full 40- or 64-character commit hash")
    if status == "rolled-back":
        _timestamp(rollback.get("executed_at"), "rollback.executed_at", errors)
        _artifact(rollback.get("regression"), "rollback.regression", errors)
        _artifact(rollback.get("postcheck"), "rollback.postcheck", errors)


def lint_proposal(data: Any) -> list[str]:
    """Return deterministic schema and lifecycle errors without reading external state."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["proposal root must be a JSON object"]
    root = data
    if root.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}")
    _required_text(root, "proposal_id", "proposal", errors)
    status = _required_text(root, "status", "proposal", errors)
    if status and status not in STATUSES:
        errors.append(f"status must be one of: {', '.join(sorted(STATUSES))}")
    _required_text(root, "proposed_by", "proposal", errors)

    target = _mapping(root.get("target"))
    for field in ("id", "kind", "path"):
        _required_text(target, field, "target", errors)
    current = _semver(target.get("current_version"), "target.current_version", errors)
    candidate = _semver(target.get("candidate_version"), "target.candidate_version", errors)

    change = _mapping(root.get("change"))
    level = _required_text(change, "level", "change", errors)
    if level and level not in LEVELS:
        errors.append(f"change.level must be one of: {', '.join(sorted(LEVELS))}")
    _required_text(change, "hypothesis", "change", errors)
    _required_text(change, "summary", "change", errors)
    _validate_version_bump(current, candidate, level, errors)

    if status in {"candidate", "accepted", "rolled-back"}:
        _artifact(change.get("diff"), "change.diff", errors)
    _lint_evidence(root, status, errors)
    _lint_evaluation(root, status, errors)
    _lint_approval(root, status, errors)
    _lint_rollback(root, status, errors)

    if status == "rejected":
        decision = _mapping(root.get("decision"))
        _required_text(decision, "reason", "decision", errors)
        _timestamp(decision.get("decided_at"), "decision.decided_at", errors)
    return errors


def _artifact_path(ref: str, proposal_path: Path) -> Path | None:
    if ref.startswith("file://"):
        value = ref[7:]
        if value.startswith("localhost/"):
            value = value[9:]
        return Path(value)
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", ref):
        return None
    path = Path(ref)
    return path if path.is_absolute() else proposal_path.parent / path


def _verify_artifact(
    artifact: dict[str, Any], field: str, proposal_path: Path, errors: list[str]
) -> None:
    ref = _text(artifact.get("ref"))
    expected = _text(artifact.get("sha256"))
    path = _artifact_path(ref, proposal_path)
    if path is None:
        errors.append(f"{field}.ref uses an unverifiable URI scheme: {ref}")
        return
    if not path.is_file():
        errors.append(f"{field}.ref does not resolve to a file: {ref}")
        return
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        errors.append(f"{field}.sha256 does not match {ref}")


def _iter_artifacts(root: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    artifacts: list[tuple[str, dict[str, Any]]] = []
    status = _text(root.get("status"))
    if status in {"candidate", "accepted", "rolled-back"}:
        artifacts.append(("change.diff", _mapping(_mapping(root.get("change")).get("diff"))))
    for index, evidence in enumerate(_list(root.get("evidence"))):
        item = _mapping(evidence)
        artifacts.append((f"evidence[{index}].artifact", _mapping(item.get("artifact"))))
        if item.get("critical") is True:
            artifacts.append((f"evidence[{index}].reproducer", _mapping(item.get("reproducer"))))
    if status in {"candidate", "accepted", "rolled-back"}:
        evaluation = _mapping(root.get("evaluation"))
        evaluator = _mapping(evaluation.get("evaluator"))
        artifacts.append(
            ("evaluation.evaluator.configuration", _mapping(evaluator.get("configuration")))
        )
        for index, case in enumerate(_list(evaluation.get("cases"))):
            artifacts.append((f"evaluation.cases[{index}].input", _mapping(_mapping(case).get("input"))))
        if status in {"accepted", "rolled-back"}:
            for index, run in enumerate(_list(evaluation.get("runs"))):
                item = _mapping(run)
                artifacts.extend(
                    [
                        (f"evaluation.runs[{index}].output", _mapping(item.get("output"))),
                        (f"evaluation.runs[{index}].tool_trace", _mapping(item.get("tool_trace"))),
                    ]
                )
            approval = _mapping(root.get("approval"))
            artifacts.append(("approval.attestation", _mapping(approval.get("attestation"))))
            artifacts.append(("approval.policy", _mapping(approval.get("policy"))))
    if status == "rolled-back":
        rollback = _mapping(root.get("rollback"))
        artifacts.extend(
            [
                ("rollback.regression", _mapping(rollback.get("regression"))),
                ("rollback.postcheck", _mapping(rollback.get("postcheck"))),
            ]
        )
    return artifacts


def _verify_commit(commit: str, repo_root: Path | None, errors: list[str]) -> None:
    if repo_root is None:
        errors.append("--repo-root is required to verify rollback.commit")
        return
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--verify", f"{commit}^{{commit}}"],
            cwd=repo_root,
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        errors.append("rollback.commit does not resolve to a commit in --repo-root")
        return
    if result.stdout.strip() != commit:
        errors.append("rollback.commit must be the full immutable commit hash resolved by Git")


def verify_proposal(
    data: Any, proposal_path: Path, repo_root: Path | None = None
) -> list[str]:
    """Lint and verify referenced files, digests, and the immutable rollback commit."""
    errors = lint_proposal(data)
    if errors or not isinstance(data, dict):
        return errors
    for field, artifact in _iter_artifacts(data):
        _verify_artifact(artifact, field, proposal_path, errors)
    status = _text(data.get("status"))
    if status in {"candidate", "accepted", "rolled-back"}:
        _verify_commit(_text(_mapping(data.get("rollback")).get("commit")), repo_root, errors)
    target_path = _artifact_path(_text(_mapping(data.get("target")).get("path")), proposal_path)
    if target_path is None or not target_path.is_file():
        errors.append("target.path must resolve to an existing local file")
    return errors


def _load_policy(policy_path: Path, errors: list[str]) -> dict[str, Any]:
    try:
        policy = json.loads(policy_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"cannot read approval policy: {exc}")
        return {}
    if not isinstance(policy, dict) or policy.get("schema_version") != POLICY_SCHEMA_VERSION:
        errors.append(f"approval policy schema_version must be {POLICY_SCHEMA_VERSION}")
        return {}
    _required_text(policy, "policy_id", "approval policy", errors)
    required_roles = {_text(role) for role in _list(policy.get("required_approval_roles"))}
    if not required_roles or "" in required_roles:
        errors.append("approval policy required_approval_roles must not be empty")
    principals = [_mapping(item) for item in _list(policy.get("trusted_principals"))]
    if not principals:
        errors.append("approval policy trusted_principals must not be empty")
    identities: set[tuple[str, str]] = set()
    for index, principal in enumerate(principals):
        path = f"approval policy trusted_principals[{index}]"
        principal_id = _required_text(principal, "principal_id", path, errors)
        provider = _required_text(principal, "provider", path, errors)
        roles = {_text(role) for role in _list(principal.get("roles"))}
        if not roles or "" in roles:
            errors.append(f"{path}.roles must not be empty")
        identity = (principal_id, provider)
        if identity in identities:
            errors.append(f"{path} duplicates a principal/provider pair")
        identities.add(identity)
    return policy


def gate_proposal(
    data: Any,
    proposal_path: Path,
    repo_root: Path | None,
    policy_path: Path | None,
) -> list[str]:
    """Verify an accepted proposal and apply a project approval-policy adapter."""
    errors = verify_proposal(data, proposal_path, repo_root)
    if errors or not isinstance(data, dict):
        return errors
    if data.get("status") != "accepted":
        errors.append("release gate requires status=accepted")
        return errors
    if policy_path is None:
        errors.append("--policy is required for the release gate")
        return errors
    policy = _load_policy(policy_path, errors)
    if not policy:
        return errors

    recorded_policy = _mapping(_mapping(data.get("approval")).get("policy"))
    supplied_digest = hashlib.sha256(policy_path.read_bytes()).hexdigest()
    if supplied_digest != _text(recorded_policy.get("sha256")):
        errors.append("supplied approval policy does not match approval.policy.sha256")
        return errors

    approval = _mapping(data.get("approval"))
    approver = _text(approval.get("principal_id"))
    proposer = _text(data.get("proposed_by"))
    if approver == proposer:
        errors.append("proposal author cannot approve the same proposal")
    provider = _text(approval.get("provider"))
    principals = [_mapping(item) for item in _list(policy.get("trusted_principals"))]
    match = next(
        (
            item
            for item in principals
            if _text(item.get("principal_id")) == approver
            and _text(item.get("provider")) == provider
        ),
        None,
    )
    if match is None:
        errors.append("approval principal/provider is not trusted by the supplied policy")
        return errors
    required_roles = {_text(role) for role in _list(policy.get("required_approval_roles"))}
    actual_roles = {_text(role) for role in _list(match.get("roles"))}
    if not required_roles.issubset(actual_roles):
        errors.append("approval principal does not satisfy required_approval_roles")
    return errors


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("lint", "verify", "gate"))
    parser.add_argument("proposal", type=Path)
    parser.add_argument("--repo-root", type=Path)
    parser.add_argument("--policy", type=Path)
    args = parser.parse_args()
    try:
        data = _read_json(args.proposal)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"cannot read proposal: {exc}", file=sys.stderr)
        return 1

    if args.mode == "lint":
        errors = lint_proposal(data)
        success = "proposal structure is valid"
    elif args.mode == "verify":
        errors = verify_proposal(data, args.proposal, args.repo_root)
        success = "proposal artifacts are verified"
    else:
        errors = gate_proposal(data, args.proposal, args.repo_root, args.policy)
        success = "release gate passed under the supplied approval policy"
    if errors:
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print(success)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
