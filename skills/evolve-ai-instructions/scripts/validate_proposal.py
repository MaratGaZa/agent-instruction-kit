#!/usr/bin/env python3
"""Validate an evidence-driven AI instruction change proposal."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SEMVER_RE = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
STATUSES = {"draft", "candidate", "accepted", "rejected", "rolled-back"}
LEVELS = {"patch", "minor", "major"}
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


def _mapping(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _semver(value: Any, field: str, errors: list[str]) -> tuple[int, int, int] | None:
    text = _text(value)
    match = SEMVER_RE.fullmatch(text)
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
        return
    if level == "patch" and candidate[:2] != current[:2]:
        errors.append("a patch change must preserve the current major and minor versions")
    elif level == "minor" and not (
        candidate[0] == current[0] and candidate[1] > current[1]
    ):
        errors.append("a minor change must preserve major and increase minor")
    elif level == "major" and candidate[0] <= current[0]:
        errors.append("a major change must increase major")


def validate_proposal(data: Any) -> list[str]:
    """Return validation errors for a parsed proposal."""
    errors: list[str] = []
    root = _mapping(data)
    if root is not data:
        return ["proposal root must be a JSON object"]

    if root.get("schema_version") != "1.0.0":
        errors.append("schema_version must be 1.0.0")
    if not _text(root.get("proposal_id")):
        errors.append("proposal_id is required")
    status = _text(root.get("status"))
    if status not in STATUSES:
        errors.append(f"status must be one of: {', '.join(sorted(STATUSES))}")
    proposed_by = _text(root.get("proposed_by"))
    if not proposed_by:
        errors.append("proposed_by is required")

    target = _mapping(root.get("target"))
    for field in ("id", "kind", "path"):
        if not _text(target.get(field)):
            errors.append(f"target.{field} is required")
    current = _semver(target.get("current_version"), "target.current_version", errors)
    candidate = _semver(target.get("candidate_version"), "target.candidate_version", errors)

    change = _mapping(root.get("change"))
    level = _text(change.get("level"))
    if level not in LEVELS:
        errors.append(f"change.level must be one of: {', '.join(sorted(LEVELS))}")
    for field in ("hypothesis", "summary"):
        if not _text(change.get(field)):
            errors.append(f"change.{field} is required")
    _validate_version_bump(current, candidate, level, errors)

    evidence = _list(root.get("evidence"))
    qualifying: list[dict[str, Any]] = []
    for index, item in enumerate(evidence):
        entry = _mapping(item)
        if entry.get("kind") in QUALIFYING_EVIDENCE:
            qualifying.append(entry)
        for field in ("id", "kind", "artifact_ref", "independence_key", "finding"):
            if not _text(entry.get(field)):
                errors.append(f"evidence[{index}].{field} is required")
    independent_keys = {
        _text(item.get("independence_key"))
        for item in qualifying
        if _text(item.get("artifact_ref")) and _text(item.get("independence_key"))
    }
    critical_reproducer = any(
        item.get("critical") is True and _text(item.get("reproducer_ref"))
        for item in qualifying
    )
    if len(independent_keys) < 2 and not critical_reproducer:
        errors.append(
            "evidence gate requires two independent qualifying sources or one critical source "
            "with a reproducer_ref"
        )

    evaluation = _mapping(root.get("evaluation"))
    baseline_cases = [_text(item) for item in _list(evaluation.get("baseline_cases"))]
    holdout_cases = [_text(item) for item in _list(evaluation.get("holdout_cases"))]
    criteria = [_text(item) for item in _list(evaluation.get("acceptance_criteria"))]
    if not baseline_cases or any(not item for item in baseline_cases):
        errors.append("evaluation.baseline_cases must contain at least one non-empty case id")
    if not holdout_cases or any(not item for item in holdout_cases):
        errors.append("evaluation.holdout_cases must contain at least one non-empty case id")
    if set(baseline_cases) & set(holdout_cases):
        errors.append("baseline_cases and holdout_cases must be disjoint")
    if not criteria or any(not item for item in criteria):
        errors.append("evaluation.acceptance_criteria must not be empty")

    rollback = _mapping(root.get("rollback"))
    if status in {"candidate", "accepted", "rolled-back"}:
        if not _text(rollback.get("strategy")) or not _text(rollback.get("ref")):
            errors.append("candidate or later status requires rollback.strategy and rollback.ref")

    if status == "accepted":
        results = [_mapping(item) for item in _list(evaluation.get("results"))]
        result_by_case = {_text(item.get("case_id")): item for item in results}
        required_cases = set(baseline_cases + holdout_cases)
        if not required_cases.issubset(result_by_case):
            errors.append("accepted proposal results must cover every baseline and holdout case")
        elif any(result_by_case[case].get("candidate_pass") is not True for case in required_cases):
            errors.append("accepted proposal requires candidate_pass=true for every case")
        approval = _mapping(root.get("approval"))
        approved_by = _text(approval.get("approved_by"))
        if not approved_by or not _text(approval.get("approved_at")):
            errors.append(
                "accepted proposal requires approval.approved_by and approval.approved_at"
            )
        if proposed_by and approved_by == proposed_by:
            errors.append("proposal author cannot approve the same proposal")
        if rollback.get("verified") is not True:
            errors.append("accepted proposal requires rollback.verified=true")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proposal", type=Path, help="Path to a proposal JSON file")
    args = parser.parse_args()
    try:
        data = json.loads(args.proposal.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"invalid proposal: {exc}", file=sys.stderr)
        return 1

    errors = validate_proposal(data)
    if errors:
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print("proposal is valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
