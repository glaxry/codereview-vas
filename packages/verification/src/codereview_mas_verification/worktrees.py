"""Scoped detached Git worktree allocation with mandatory cleanup."""

import re
import shutil
import subprocess
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from codereview_mas_contracts.base import GitSha
from pydantic import TypeAdapter


class WorktreeError(RuntimeError):
    pass


class WorktreeManager:
    def __init__(self, repository: Path, root: Path) -> None:
        self._repository = repository.resolve(strict=True)
        self._root = root.resolve()
        self._root.mkdir(parents=True, exist_ok=True)
        self._active: set[Path] = set()
        self._lock = threading.RLock()
        self._git("rev-parse", "--git-dir")

    @contextmanager
    def allocate(self, identity: str, base_sha: GitSha) -> Iterator[Path]:
        if re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", identity) is None:
            raise WorktreeError("invalid worktree identity")
        TypeAdapter(GitSha).validate_python(base_sha)
        self._git("cat-file", "-e", f"{base_sha}^{{commit}}")
        path = (self._root / identity).resolve()
        if not path.is_relative_to(self._root) or path.exists():
            raise WorktreeError("worktree path is unsafe or already exists")
        try:
            self._git("worktree", "add", "--detach", str(path), base_sha)
            with self._lock:
                self._active.add(path)
            yield path
        finally:
            with self._lock:
                registered = path in self._active
                self._active.discard(path)
            if registered:
                subprocess.run(
                    ["git", "worktree", "remove", "--force", str(path)],
                    cwd=self._repository,
                    check=False,
                    capture_output=True,
                    text=True,
                )
            if path.exists():
                shutil.rmtree(path)
            self._git("worktree", "prune")

    def active_worktrees(self) -> tuple[Path, ...]:
        with self._lock:
            return tuple(sorted(self._active))

    def _git(self, *arguments: str) -> str:
        result = subprocess.run(
            ["git", *arguments],
            cwd=self._repository,
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            raise WorktreeError(result.stderr.strip() or "git worktree operation failed")
        return result.stdout
