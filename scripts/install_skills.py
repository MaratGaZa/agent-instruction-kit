#!/usr/bin/env python3
"""Install canonical skill packages into a local non-Git deployment directory."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

IGNORED_NAMES = {".DS_Store", "__pycache__"}


def skill_names(repository: Path) -> list[str]:
    """Return canonical skill package names available in the repository."""
    skills = repository / "skills"
    return sorted(path.name for path in skills.iterdir() if (path / "SKILL.md").is_file())


def validate_source(source: Path, expected_name: str) -> None:
    """Validate the minimum portable package contract before deployment."""
    manifest_path = source / "manifest.json"
    if not (source / "SKILL.md").is_file() or not manifest_path.is_file():
        raise ValueError(f"{expected_name}: SKILL.md and manifest.json are required")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("name") != expected_name:
        raise ValueError(f"{expected_name}: manifest name does not match the directory")
    if manifest.get("canonical_entrypoint") != "SKILL.md":
        raise ValueError(f"{expected_name}: canonical_entrypoint must be SKILL.md")


def _files(root: Path) -> list[Path]:
    return sorted(
        path
        for path in root.rglob("*")
        if path.is_file() and not any(part in IGNORED_NAMES for part in path.relative_to(root).parts)
    )


def tree_digest(root: Path) -> str:
    """Return a stable digest of relative paths and file contents."""
    digest = hashlib.sha256()
    for path in _files(root):
        relative = path.relative_to(root).as_posix().encode()
        digest.update(len(relative).to_bytes(4, "big"))
        digest.update(relative)
        digest.update(path.read_bytes())
    return digest.hexdigest()


def install_skill(source: Path, destination: Path) -> None:
    """Atomically replace one deployed skill while preserving the old copy on failure."""
    temporary = destination.with_name(f".{destination.name}.installing")
    previous = destination.with_name(f".{destination.name}.previous")
    for path in (temporary, previous):
        if path.exists():
            shutil.rmtree(path)
    shutil.copytree(
        source,
        temporary,
        ignore=shutil.ignore_patterns(".DS_Store", "__pycache__", "*.pyc"),
    )
    if destination.exists():
        destination.rename(previous)
    try:
        temporary.rename(destination)
    except Exception:
        if previous.exists() and not destination.exists():
            previous.rename(destination)
        raise
    if previous.exists():
        shutil.rmtree(previous)


def deploy(repository: Path, target: Path, selected: list[str], check: bool) -> list[str]:
    """Install or compare selected skills and return drifted names in check mode."""
    if (target / ".git").exists():
        raise ValueError(f"deployment target must not contain Git metadata: {target}")
    target.mkdir(parents=True, exist_ok=True)
    drifted: list[str] = []
    for name in selected:
        source = repository / "skills" / name
        validate_source(source, name)
        destination = target / name
        if check:
            if not destination.is_dir() or tree_digest(source) != tree_digest(destination):
                drifted.append(name)
        else:
            install_skill(source, destination)
    return drifted


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, default=Path.home() / "AI-Skills")
    parser.add_argument("--skill", action="append", dest="skills", default=[])
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    repository = Path(__file__).resolve().parents[1]
    selected = args.skills or skill_names(repository)
    try:
        drifted = deploy(repository, args.target.expanduser(), selected, args.check)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if drifted:
        print(f"out of date: {', '.join(drifted)}", file=sys.stderr)
        return 1
    action = "verified" if args.check else "installed"
    print(f"{action}: {', '.join(selected)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
