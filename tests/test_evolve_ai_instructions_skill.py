from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "evolve-ai-instructions"
VALIDATOR_PATH = SKILL_DIR / "scripts" / "validate_proposal.py"


def load_validator() -> ModuleType:
    spec = importlib.util.spec_from_file_location("validate_instruction_proposal", VALIDATOR_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_artifact(proposal_dir: Path, relative_ref: str, content: str) -> dict[str, str]:
    path = proposal_dir / relative_ref
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return {"ref": relative_ref, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def initialize_git_repo(root: Path) -> str:
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=root, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=root, check=True)
    subprocess.run(["git", "add", "."], cwd=root, check=True)
    subprocess.run(["git", "commit", "-qm", "baseline"], cwd=root, check=True)
    return subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def accepted_fixture(tmp_path: Path) -> tuple[dict[str, object], Path, Path, Path]:
    proposal_dir = tmp_path / "governance" / "proposals"
    proposal_dir.mkdir(parents=True)
    target = tmp_path / "skills" / "portable-skill" / "SKILL.md"
    target.parent.mkdir(parents=True)
    target.write_text("# Portable skill\n", encoding="utf-8")
    commit = initialize_git_repo(tmp_path)

    criterion = {"id": "AC-01", "statement": "Independent approval is required."}
    cases = [
        {
            "id": "known-failure",
            "kind": "baseline",
            "input": write_artifact(proposal_dir, "../evaluation/known.txt", "known"),
            "criteria": ["AC-01"],
        },
        {
            "id": "unseen-normal",
            "kind": "holdout",
            "input": write_artifact(proposal_dir, "../evaluation/holdout.txt", "holdout"),
            "criteria": ["AC-01"],
        },
    ]
    runs = []
    for case in cases:
        for variant in ("baseline", "candidate"):
            stem = f"{case['id']}-{variant}"
            runs.append(
                {
                    "case_id": case["id"],
                    "variant": variant,
                    "output": write_artifact(
                        proposal_dir, f"../evaluation/{stem}.out", f"output {stem}"
                    ),
                    "tool_trace": write_artifact(
                        proposal_dir, f"../evaluation/{stem}.trace", f"trace {stem}"
                    ),
                    "criterion_results": [
                        {
                            "criterion_id": "AC-01",
                            "passed": variant == "candidate" or case["kind"] == "holdout",
                            "rationale": "Observed output satisfies the frozen criterion."
                            if variant == "candidate" or case["kind"] == "holdout"
                            else "Baseline reproduces the known failure.",
                        }
                    ],
                }
            )

    policy = {
        "schema_version": "1.0.0",
        "policy_id": "test-policy",
        "required_approval_roles": ["instruction-owner"],
        "trusted_principals": [
            {
                "principal_id": "human:reviewer",
                "provider": "local-test",
                "roles": ["instruction-owner"],
            }
        ],
    }
    policy_path = tmp_path / "release-policy.json"
    policy_path.write_text(json.dumps(policy), encoding="utf-8")
    policy_artifact = {
        "ref": "../../release-policy.json",
        "sha256": hashlib.sha256(policy_path.read_bytes()).hexdigest(),
    }
    proposal: dict[str, object] = {
        "schema_version": "2.0.0",
        "proposal_id": "instruction-change-20260715-001",
        "status": "accepted",
        "proposed_by": "agent:author",
        "target": {
            "id": "portable-skill",
            "kind": "skill",
            "path": "../../skills/portable-skill/SKILL.md",
            "current_version": "1.2.3",
            "candidate_version": "2.0.0",
        },
        "change": {
            "level": "major",
            "hypothesis": "An explicit approval gate prevents premature activation.",
            "summary": "Add a policy-backed independent approval gate.",
            "diff": write_artifact(proposal_dir, "../evaluation/candidate.diff", "diff"),
        },
        "evidence": [
            {
                "id": "e1",
                "kind": "raw-session",
                "artifact": write_artifact(proposal_dir, "../evaluation/session.txt", "session"),
                "independence_key": "session-one",
                "finding": "The instruction activated before approval.",
                "critical": False,
            },
            {
                "id": "e2",
                "kind": "review",
                "artifact": write_artifact(proposal_dir, "../evaluation/review.md", "review"),
                "independence_key": "review-two",
                "finding": "No promotion boundary exists.",
                "critical": False,
            },
        ],
        "evaluation": {
            "evaluator": {
                "system": "test-runtime",
                "model": "test-model-1",
                "configuration": write_artifact(
                    proposal_dir, "../evaluation/evaluator.json", "{}"
                ),
            },
            "criteria": [criterion],
            "cases": cases,
            "runs": runs,
        },
        "approval": {
            "principal_id": "human:reviewer",
            "provider": "local-test",
            "decision": "accepted",
            "decided_at": "2026-07-15T17:00:00Z",
            "attestation": write_artifact(
                proposal_dir, "../evaluation/approval.json", '{"decision":"accepted"}'
            ),
            "policy": policy_artifact,
        },
        "rollback": {"strategy": "git-revert", "commit": commit},
    }
    proposal_path = proposal_dir / "proposal.json"
    proposal_path.write_text(json.dumps(proposal, indent=2), encoding="utf-8")
    return proposal, proposal_path, policy_path, tmp_path


def test_example_and_manifest_use_v2_contract() -> None:
    example = json.loads(
        (SKILL_DIR / "assets" / "change-proposal.example.json").read_text(encoding="utf-8")
    )
    manifest = json.loads((SKILL_DIR / "manifest.json").read_text(encoding="utf-8"))

    assert example["schema_version"] == "2.0.0"
    assert manifest["version"] == "2.0.0"
    assert manifest["protocol_schema_version"] == "2.0.0"


def test_bilingual_readmes_match_current_package_versions() -> None:
    manifest = json.loads((SKILL_DIR / "manifest.json").read_text(encoding="utf-8"))
    english = (SKILL_DIR / "README.md").read_text(encoding="utf-8")
    russian = (SKILL_DIR / "docs" / "ru" / "README.md").read_text(encoding="utf-8")

    assert "[Русская версия](docs/ru/README.md)" in english
    assert "[English version](../../README.md)" in russian
    for document in (english, russian):
        assert f'"version": "{manifest["version"]}"' in document
        assert f'"protocol_schema_version": "{manifest["protocol_schema_version"]}"' in document
        assert "lint" in document
        assert "verify" in document
        assert "gate" in document


def test_lint_never_crashes_for_malformed_object() -> None:
    validator = load_validator()

    errors = validator.lint_proposal({"schema_version": "2.0.0"})

    assert "proposal.proposal_id is required" in errors
    assert "target.path is required" in errors


def test_draft_allows_incomplete_evidence_and_evaluation() -> None:
    validator = load_validator()
    draft = {
        "schema_version": "2.0.0",
        "proposal_id": "draft-1",
        "status": "draft",
        "proposed_by": "agent:author",
        "target": {
            "id": "portable-skill",
            "kind": "skill",
            "path": "skills/portable-skill/SKILL.md",
            "current_version": "1.2.3",
            "candidate_version": "1.3.0",
        },
        "change": {"level": "minor", "hypothesis": "Test hypothesis.", "summary": "Draft."},
        "evidence": [{"id": "incomplete-observation"}],
    }

    assert validator.lint_proposal(draft) == []


def test_candidate_requires_frozen_design_and_evidence_gate() -> None:
    validator = load_validator()
    draft = {
        "schema_version": "2.0.0",
        "proposal_id": "candidate-1",
        "status": "candidate",
        "proposed_by": "agent:author",
        "target": {
            "id": "portable-skill",
            "kind": "skill",
            "path": "skills/portable-skill/SKILL.md",
            "current_version": "1.2.3",
            "candidate_version": "2.0.0",
        },
        "change": {"level": "major", "hypothesis": "Test.", "summary": "Candidate."},
    }

    errors = validator.lint_proposal(draft)

    assert "change.diff.ref is required" in errors
    assert any("evidence gate" in error for error in errors)
    assert "evaluation.criteria must contain at least one criterion" in errors


def test_rejected_requires_decision_but_not_candidate_gate() -> None:
    validator = load_validator()
    rejected = {
        "schema_version": "2.0.0",
        "proposal_id": "rejected-1",
        "status": "rejected",
        "proposed_by": "agent:author",
        "target": {
            "id": "portable-skill",
            "kind": "skill",
            "path": "skills/portable-skill/SKILL.md",
            "current_version": "1.2.3",
            "candidate_version": "1.3.0",
        },
        "change": {"level": "minor", "hypothesis": "Test.", "summary": "Rejected."},
        "decision": {"reason": "Insufficient evidence.", "decided_at": "2026-07-15T17:00:00Z"},
    }

    assert validator.lint_proposal(rejected) == []


def test_accepted_proposal_lints_verifies_and_passes_policy_gate(tmp_path: Path) -> None:
    validator = load_validator()
    proposal, proposal_path, policy_path, repo_root = accepted_fixture(tmp_path)

    assert validator.lint_proposal(proposal) == []
    assert validator.verify_proposal(proposal, proposal_path, repo_root) == []
    assert validator.gate_proposal(proposal, proposal_path, repo_root, policy_path) == []


def test_verify_rejects_digest_mismatch_and_unverifiable_uri(tmp_path: Path) -> None:
    validator = load_validator()
    proposal, proposal_path, _, repo_root = accepted_fixture(tmp_path)
    proposal["change"]["diff"]["sha256"] = "0" * 64
    proposal["evidence"][0]["artifact"] = {
        "ref": "chat://private/session",
        "sha256": "1" * 64,
    }

    errors = validator.verify_proposal(proposal, proposal_path, repo_root)

    assert "change.diff.sha256 does not match ../evaluation/candidate.diff" in errors
    assert any("unverifiable URI scheme" in error for error in errors)


def test_verify_rejects_nonexistent_or_abbreviated_git_commit(tmp_path: Path) -> None:
    validator = load_validator()
    proposal, proposal_path, _, repo_root = accepted_fixture(tmp_path)
    proposal["rollback"]["commit"] = "a" * 40

    errors = validator.verify_proposal(proposal, proposal_path, repo_root)

    assert "rollback.commit does not resolve to a commit in --repo-root" in errors

    proposal["rollback"]["commit"] = "abc123"
    errors = validator.verify_proposal(proposal, proposal_path, repo_root)
    assert "rollback.commit must be a full 40- or 64-character commit hash" in errors


def test_lint_requires_outputs_traces_criteria_and_timestamp(tmp_path: Path) -> None:
    validator = load_validator()
    proposal, _, _, _ = accepted_fixture(tmp_path)
    proposal["evaluation"]["runs"][0].pop("tool_trace")
    proposal["evaluation"]["runs"][1]["criterion_results"] = []
    proposal["approval"]["decided_at"] = "not-a-timestamp"

    errors = validator.lint_proposal(proposal)

    assert "evaluation.runs[0].tool_trace.ref is required" in errors
    assert any("criterion_results must cover" in error for error in errors)
    assert "approval.decided_at must be an RFC 3339 timestamp" in errors


def test_lint_rejects_unknown_runs_and_duplicate_criterion_results(tmp_path: Path) -> None:
    validator = load_validator()
    proposal, _, _, _ = accepted_fixture(tmp_path)
    duplicate = dict(proposal["evaluation"]["runs"][0]["criterion_results"][0])
    proposal["evaluation"]["runs"][0]["criterion_results"].append(duplicate)
    extra_run = dict(proposal["evaluation"]["runs"][1])
    extra_run["case_id"] = "invented-case"
    proposal["evaluation"]["runs"].append(extra_run)

    errors = validator.lint_proposal(proposal)

    assert any("criterion_id must be unique" in error for error in errors)
    assert any("references an unknown case or variant" in error for error in errors)


def test_gate_rejects_self_approval_and_untrusted_approver(tmp_path: Path) -> None:
    validator = load_validator()
    proposal, proposal_path, policy_path, repo_root = accepted_fixture(tmp_path)
    proposal["proposed_by"] = "human:reviewer"

    errors = validator.gate_proposal(proposal, proposal_path, repo_root, policy_path)

    assert "proposal author cannot approve the same proposal" in errors

    proposal["proposed_by"] = "agent:author"
    proposal["approval"]["principal_id"] = "human:invented"
    errors = validator.gate_proposal(proposal, proposal_path, repo_root, policy_path)
    assert "approval principal/provider is not trusted by the supplied policy" in errors


def test_gate_rejects_policy_different_from_recorded_digest(tmp_path: Path) -> None:
    validator = load_validator()
    proposal, proposal_path, policy_path, repo_root = accepted_fixture(tmp_path)
    policy = json.loads(policy_path.read_text(encoding="utf-8"))
    policy["trusted_principals"].append(
        {"principal_id": "human:invented", "provider": "local-test", "roles": ["instruction-owner"]}
    )
    policy_path.write_text(json.dumps(policy), encoding="utf-8")

    errors = validator.gate_proposal(proposal, proposal_path, repo_root, policy_path)

    assert "approval.policy.sha256 does not match ../../release-policy.json" in errors


def test_rolled_back_requires_execution_regression_and_postcheck(tmp_path: Path) -> None:
    validator = load_validator()
    proposal, _, _, _ = accepted_fixture(tmp_path)
    proposal["status"] = "rolled-back"

    errors = validator.lint_proposal(proposal)

    assert "rollback.executed_at is required" in errors
    assert "rollback.regression.ref is required" in errors
    assert "rollback.postcheck.ref is required" in errors


def test_cli_reports_distinct_validation_levels(tmp_path: Path) -> None:
    proposal, proposal_path, policy_path, repo_root = accepted_fixture(tmp_path)
    proposal_path.write_text(json.dumps(proposal), encoding="utf-8")
    commands = [
        (["lint", str(proposal_path)], "proposal structure is valid"),
        (
            ["verify", str(proposal_path), "--repo-root", str(repo_root)],
            "proposal artifacts are verified",
        ),
        (
            [
                "gate",
                str(proposal_path),
                "--repo-root",
                str(repo_root),
                "--policy",
                str(policy_path),
            ],
            "release gate passed under the supplied approval policy",
        ),
    ]

    for arguments, expected in commands:
        result = subprocess.run(
            [sys.executable, str(VALIDATOR_PATH), *arguments],
            check=False,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr
        assert result.stdout.strip() == expected
