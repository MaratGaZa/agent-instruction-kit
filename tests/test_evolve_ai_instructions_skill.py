from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "evolve-ai-instructions"


def load_validator() -> ModuleType:
    path = SKILL_DIR / "scripts" / "validate_proposal.py"
    spec = importlib.util.spec_from_file_location("validate_instruction_proposal", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def valid_proposal() -> dict[str, object]:
    return {
        "schema_version": "1.0.0",
        "proposal_id": "instruction-change-20260715-001",
        "status": "accepted",
        "proposed_by": "agent:author",
        "target": {
            "id": "portable-skill",
            "kind": "skill",
            "path": "skills/portable-skill/SKILL.md",
            "current_version": "1.2.3",
            "candidate_version": "1.3.0",
        },
        "change": {
            "level": "minor",
            "hypothesis": "An explicit approval gate prevents premature activation.",
            "summary": "Add an independent approval gate.",
        },
        "evidence": [
            {
                "id": "e1",
                "kind": "raw-session",
                "artifact_ref": "session://one",
                "independence_key": "session-one",
                "finding": "The instruction activated before approval.",
                "critical": False,
                "reproducer_ref": "",
            },
            {
                "id": "e2",
                "kind": "review",
                "artifact_ref": "review://two",
                "independence_key": "review-two",
                "finding": "No promotion boundary exists.",
                "critical": False,
                "reproducer_ref": "",
            },
        ],
        "evaluation": {
            "baseline_cases": ["known-failure"],
            "holdout_cases": ["unseen-normal", "unseen-stop"],
            "acceptance_criteria": ["Activation requires independent approval."],
            "results": [
                {"case_id": "known-failure", "baseline_pass": False, "candidate_pass": True},
                {"case_id": "unseen-normal", "baseline_pass": True, "candidate_pass": True},
                {"case_id": "unseen-stop", "baseline_pass": True, "candidate_pass": True},
            ],
        },
        "approval": {
            "approved_by": "human:owner",
            "approved_at": "2026-07-15T17:00:00Z",
        },
        "rollback": {"strategy": "git-revert", "ref": "abc123", "verified": True},
    }


def test_example_proposal_is_valid_json_and_contract() -> None:
    validator = load_validator()
    example = json.loads(
        (SKILL_DIR / "assets" / "change-proposal.example.json").read_text(encoding="utf-8")
    )

    assert validator.validate_proposal(example) == []


def test_bilingual_readmes_match_current_package_versions() -> None:
    manifest = json.loads((SKILL_DIR / "manifest.json").read_text(encoding="utf-8"))
    english = (SKILL_DIR / "README.md").read_text(encoding="utf-8")
    russian = (SKILL_DIR / "docs" / "ru" / "README.md").read_text(encoding="utf-8")

    assert "[Русская версия](docs/ru/README.md)" in english
    assert "[English version](../../README.md)" in russian
    for document in (english, russian):
        assert f'"version": "{manifest["version"]}"' in document
        assert (
            f'"protocol_schema_version": "{manifest["protocol_schema_version"]}"'
            in document
        )


def test_accepts_independently_approved_evaluated_change() -> None:
    validator = load_validator()

    assert validator.validate_proposal(valid_proposal()) == []


def test_rejects_summaries_as_only_evidence() -> None:
    validator = load_validator()
    proposal = valid_proposal()
    proposal["evidence"] = [
        {
            "id": "summary-1",
            "kind": "summary",
            "artifact_ref": "memory://summary-1",
            "independence_key": "summary-1",
            "finding": "The skill should change.",
        },
        {
            "id": "summary-2",
            "kind": "summary",
            "artifact_ref": "memory://summary-2",
            "independence_key": "summary-2",
            "finding": "The skill should change.",
        },
    ]

    errors = validator.validate_proposal(proposal)

    assert any("evidence gate" in error for error in errors)


def test_accepts_one_critical_incident_with_reproducer() -> None:
    validator = load_validator()
    proposal = valid_proposal()
    proposal["evidence"] = [
        {
            "id": "incident-1",
            "kind": "incident",
            "artifact_ref": "incident://redacted-1",
            "independence_key": "incident-1",
            "finding": "The instruction disclosed a secret.",
            "critical": True,
            "reproducer_ref": "test://secret-redaction",
        }
    ]

    assert validator.validate_proposal(proposal) == []


def test_rejects_holdout_contamination_and_self_approval() -> None:
    validator = load_validator()
    proposal = valid_proposal()
    proposal["evaluation"]["holdout_cases"] = ["known-failure"]
    proposal["approval"]["approved_by"] = "agent:author"

    errors = validator.validate_proposal(proposal)

    assert "baseline_cases and holdout_cases must be disjoint" in errors
    assert "proposal author cannot approve the same proposal" in errors


def test_rejects_incompatible_version_level_and_incomplete_results() -> None:
    validator = load_validator()
    proposal = valid_proposal()
    proposal["target"]["candidate_version"] = "2.0.0"
    proposal["evaluation"]["results"] = []

    errors = validator.validate_proposal(proposal)

    assert "a minor change must preserve major and increase minor" in errors
    assert "accepted proposal results must cover every baseline and holdout case" in errors
