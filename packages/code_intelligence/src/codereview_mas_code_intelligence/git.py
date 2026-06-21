"""Traversal-safe, read-only Git object access."""

import os
import re
import subprocess
from pathlib import Path, PurePosixPath

_SAFE_REF = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,254}$")
_FULL_SHA = re.compile(r"^[0-9a-f]{40}([0-9a-f]{24})?$")


class GitAccessError(ValueError):
    pass


def parse_commit_range(value: str) -> tuple[str, str]:
    if value.count("..") != 1 or "..." in value:
        raise GitAccessError("commit range must contain exactly one '..'")
    base_ref, head_ref = value.split("..", 1)
    _validate_ref(base_ref)
    _validate_ref(head_ref)
    return base_ref, head_ref


def _validate_ref(ref: str) -> None:
    if (
        not _SAFE_REF.fullmatch(ref)
        or ref.startswith("-")
        or ".." in ref
        or "@{" in ref
        or any(character in ref for character in "^~:\\")
    ):
        raise GitAccessError("Git reference contains forbidden syntax")


def _validate_path(path: str) -> str:
    if "\\" in path or ":" in path:
        raise GitAccessError("repository path contains forbidden characters")
    pure = PurePosixPath(path)
    if pure.is_absolute() or not pure.parts or ".." in pure.parts:
        raise GitAccessError("repository path must be relative and traversal-free")
    return pure.as_posix()


class SafeGitRepository:
    def __init__(self, path: Path, *, allowed_roots: tuple[Path, ...], timeout_seconds: int = 30):
        resolved = path.resolve(strict=True)
        roots = tuple(root.resolve(strict=True) for root in allowed_roots)
        if not roots or not any(
            resolved == root or resolved.is_relative_to(root) for root in roots
        ):
            raise GitAccessError("repository is outside configured roots")
        self.path = resolved
        self.timeout_seconds = timeout_seconds
        if self._run("rev-parse", "--is-inside-work-tree").strip() != "true":
            raise GitAccessError("path is not a Git work tree")

    def resolve_commit(self, ref: str) -> str:
        _validate_ref(ref)
        sha = self._run("rev-parse", "--verify", f"{ref}^{{commit}}").strip()
        if not _FULL_SHA.fullmatch(sha):
            raise GitAccessError("Git did not return a full commit object ID")
        return sha

    def changed_paths(
        self, base_sha: str, head_sha: str
    ) -> tuple[tuple[str, str | None, str], ...]:
        self._require_sha(base_sha)
        self._require_sha(head_sha)
        raw = self._run_bytes(
            "diff",
            "--no-ext-diff",
            "--find-renames",
            "--name-status",
            "-z",
            base_sha,
            head_sha,
            "--",
        )
        fields = raw.decode("utf-8", errors="strict").split("\0")
        if fields and fields[-1] == "":
            fields.pop()
        result: list[tuple[str, str | None, str]] = []
        index = 0
        while index < len(fields):
            code = fields[index]
            index += 1
            if code.startswith("R"):
                if index + 1 >= len(fields):
                    raise GitAccessError("invalid rename record from Git")
                previous = _validate_path(fields[index])
                path = _validate_path(fields[index + 1])
                index += 2
                result.append((path, previous, "renamed"))
            else:
                if index >= len(fields):
                    raise GitAccessError("invalid path record from Git")
                path = _validate_path(fields[index])
                index += 1
                status = {"A": "added", "M": "modified", "D": "deleted"}.get(code[:1])
                if status is None:
                    raise GitAccessError(f"unsupported Git path status: {code}")
                result.append((path, None, status))
        return tuple(result)

    def diff_for_path(self, base_sha: str, head_sha: str, path: str) -> str:
        self._require_sha(base_sha)
        self._require_sha(head_sha)
        safe_path = _validate_path(path)
        return self._run(
            "diff",
            "--no-ext-diff",
            "--unified=3",
            base_sha,
            head_sha,
            "--",
            safe_path,
        )

    def read_file(self, commit_sha: str, path: str, *, max_bytes: int) -> bytes:
        self._require_sha(commit_sha)
        safe_path = _validate_path(path)
        content = self._run_bytes("show", f"{commit_sha}:{safe_path}")
        if len(content) > max_bytes:
            raise GitAccessError("repository file exceeds configured byte budget")
        return content

    @staticmethod
    def _require_sha(sha: str) -> None:
        if not _FULL_SHA.fullmatch(sha):
            raise GitAccessError("operation requires a resolved full commit SHA")

    def _run(self, *arguments: str) -> str:
        return self._run_bytes(*arguments).decode("utf-8", errors="strict")

    def _run_bytes(self, *arguments: str) -> bytes:
        environment = {
            "PATH": os.environ.get("PATH", ""),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_OPTIONAL_LOCKS": "0",
            "LC_ALL": "C.UTF-8",
        }
        try:
            result = subprocess.run(
                ["git", "-c", "core.hooksPath=", *arguments],
                cwd=self.path,
                env=environment,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                check=False,
                timeout=self.timeout_seconds,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise GitAccessError("Git operation could not be completed") from error
        if result.returncode != 0:
            detail = result.stderr.decode("utf-8", errors="replace").strip()
            raise GitAccessError(f"Git rejected the read-only operation: {detail[:512]}")
        return result.stdout
