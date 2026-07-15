from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType


ROOT = Path(__file__).resolve().parents[1]


def load_installer() -> ModuleType:
    path = ROOT / "scripts" / "install_skills.py"
    spec = importlib.util.spec_from_file_location("install_skills", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_deploy_and_check_round_trip(tmp_path: Path) -> None:
    installer = load_installer()
    target = tmp_path / "installed"
    selected = ["evolve-ai-instructions"]

    assert installer.deploy(ROOT, target, selected, check=False) == []
    assert installer.deploy(ROOT, target, selected, check=True) == []

    (target / selected[0] / "README.md").write_text("drift", encoding="utf-8")

    assert installer.deploy(ROOT, target, selected, check=True) == selected
    assert installer.deploy(ROOT, target, selected, check=False) == []
    assert installer.deploy(ROOT, target, selected, check=True) == []


def test_deployment_target_cannot_be_a_git_repository(tmp_path: Path) -> None:
    installer = load_installer()
    target = tmp_path / "installed"
    (target / ".git").mkdir(parents=True)

    try:
        installer.deploy(ROOT, target, ["evolve-ai-instructions"], check=False)
    except ValueError as exc:
        assert "must not contain Git metadata" in str(exc)
    else:
        raise AssertionError("Git deployment target must be rejected")
