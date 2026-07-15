from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_repository_readmes_are_bilingual_and_linked() -> None:
    english = (ROOT / "README.md").read_text(encoding="utf-8")
    russian = (ROOT / "docs" / "ru" / "README.md").read_text(encoding="utf-8")

    assert "[Русская версия](docs/ru/README.md)" in english
    assert "[English version](../../README.md)" in russian
    assert "evolve-ai-instructions" in english
    assert "evolve-ai-instructions" in russian


def test_governance_and_discovery_contract_exists() -> None:
    discovery = ROOT / ".agents" / "skills" / "evolve-ai-instructions"

    assert discovery.is_symlink()
    assert (discovery / "SKILL.md").is_file()
    assert "@MaratGaZa" in (ROOT / ".github" / "CODEOWNERS").read_text(encoding="utf-8")
    assert "MIT License" in (ROOT / "LICENSE").read_text(encoding="utf-8")
