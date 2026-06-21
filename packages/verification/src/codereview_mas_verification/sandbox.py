"""No-shell execution backends for trusted fixtures and rootless Docker."""

import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from codereview_mas_contracts import TestCommand

OUTPUT_LIMIT = 64_000


@dataclass(frozen=True, slots=True)
class CommandExecution:
    argv: tuple[str, ...]
    exit_code: int
    duration_ms: int
    stdout: str
    stderr: str
    timed_out: bool = False


class Sandbox(Protocol):
    def execute(self, workspace: Path, command: TestCommand) -> CommandExecution: ...


class LocalSandbox:
    """Process isolation for repository-owned, trusted test fixtures only."""

    def __init__(self, *, trusted_fixture_only: bool) -> None:
        if not trusted_fixture_only:
            raise ValueError("LocalSandbox is restricted to trusted fixtures")

    @classmethod
    def for_trusted_fixtures(cls) -> LocalSandbox:
        return cls(trusted_fixture_only=True)

    def execute(self, workspace: Path, command: TestCommand) -> CommandExecution:
        cwd = (workspace / command.working_directory).resolve()
        if not cwd.is_relative_to(workspace.resolve()):
            raise ValueError("command working directory escaped workspace")
        argv = list(command.argv)
        if argv[0] == "python":
            argv[0] = sys.executable
        elif argv[0] == "ruff":
            executable = shutil.which("ruff")
            if executable is None:
                raise RuntimeError("ruff is not installed")
            argv[0] = executable
        allowed_environment = {
            key: value
            for key, value in os.environ.items()
            if key.upper() in {"PATH", "SYSTEMROOT", "TEMP", "TMP", "PATHEXT", "PYTHONUTF8"}
        }
        start = time.monotonic()
        try:
            completed = subprocess.run(
                argv,
                cwd=cwd,
                check=False,
                capture_output=True,
                text=True,
                timeout=command.timeout_seconds,
                env=allowed_environment,
            )
        except subprocess.TimeoutExpired as error:
            return CommandExecution(
                argv=tuple(command.argv),
                exit_code=-1,
                duration_ms=int((time.monotonic() - start) * 1000),
                stdout=_bounded(error.stdout or ""),
                stderr=_bounded(error.stderr or ""),
                timed_out=True,
            )
        return CommandExecution(
            argv=tuple(command.argv),
            exit_code=completed.returncode,
            duration_ms=int((time.monotonic() - start) * 1000),
            stdout=_bounded(completed.stdout),
            stderr=_bounded(completed.stderr),
        )


class DockerSandbox:
    """D05 container invocation; the daemon is expected to be rootless in the strict Gate."""

    def __init__(self, *, image: str) -> None:
        self._image = image

    def execute(self, workspace: Path, command: TestCommand) -> CommandExecution:
        docker = (
            "docker",
            "run",
            "--rm",
            "--network=none",
            "--read-only",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--user=65532:65532",
            "--memory=512m",
            "--cpus=1",
            "--pids-limit=128",
            "--tmpfs=/tmp:rw,noexec,nosuid,size=32m",
            "--tmpfs=/home/sandbox:rw,noexec,nosuid,size=16m",
            "--mount",
            f"type=bind,source={workspace.resolve()},target=/workspace",
            "--workdir",
            f"/workspace/{command.working_directory.removeprefix('./')}",
            self._image,
            *command.argv,
        )
        start = time.monotonic()
        try:
            completed = subprocess.run(
                docker,
                check=False,
                capture_output=True,
                text=True,
                timeout=command.timeout_seconds + 10,
            )
        except subprocess.TimeoutExpired as error:
            return CommandExecution(
                argv=command.argv,
                exit_code=-1,
                duration_ms=int((time.monotonic() - start) * 1000),
                stdout=_bounded(error.stdout or ""),
                stderr=_bounded(error.stderr or ""),
                timed_out=True,
            )
        return CommandExecution(
            argv=command.argv,
            exit_code=completed.returncode,
            duration_ms=int((time.monotonic() - start) * 1000),
            stdout=_bounded(completed.stdout),
            stderr=_bounded(completed.stderr),
        )


def _bounded(value: str | bytes) -> str:
    text = value.decode(errors="replace") if isinstance(value, bytes) else value
    return text[-OUTPUT_LIMIT:]
