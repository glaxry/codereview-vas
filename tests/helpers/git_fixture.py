"""Build a two-commit Git repository from a checked-in PR fixture."""

import shutil
import subprocess
from pathlib import Path


def create_pr_repository(tmp_path: Path, fixture_root: Path) -> tuple[Path, str, str]:
    repository = tmp_path / "repo"
    repository.mkdir(parents=True)
    _git(repository, "init", "--initial-branch=main")
    _git(repository, "config", "user.name", "Phase 1 Fixture")
    _git(repository, "config", "user.email", "fixture@example.invalid")
    _copy_tree(fixture_root / "base", repository)
    _git(repository, "add", "--all")
    _git(repository, "commit", "-m", "fixture base")
    base_sha = _git(repository, "rev-parse", "HEAD").strip()
    _replace_worktree(repository, fixture_root / "head")
    _git(repository, "add", "--all")
    _git(repository, "commit", "-m", "fixture head")
    head_sha = _git(repository, "rev-parse", "HEAD").strip()
    return repository, base_sha, head_sha


def _copy_tree(source: Path, destination: Path) -> None:
    for path in source.rglob("*"):
        relative = path.relative_to(source)
        target = destination / relative
        if path.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)


def _replace_worktree(repository: Path, source: Path) -> None:
    for path in repository.iterdir():
        if path.name == ".git":
            continue
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()
    _copy_tree(source, repository)


def _git(repository: Path, *arguments: str) -> str:
    result = subprocess.run(
        ["git", *arguments],
        cwd=repository,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout
