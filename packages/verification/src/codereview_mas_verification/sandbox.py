"""No-shell execution backends for trusted fixtures and rootless Docker."""

import os
import shutil
import stat
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol
from urllib.parse import urlsplit
from uuid import uuid4

from codereview_mas_contracts import TestCommand

OUTPUT_LIMIT = 64_000
DEFAULT_WORKSPACE_LIMIT_BYTES = 256 * 1024 * 1024


class DependencyPolicyDenied(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class DependencyPreparePolicy:
    allowlist_hosts: frozenset[str]

    def authorize(self, url: str) -> None:
        parsed = urlsplit(url)
        if (
            parsed.scheme != "https"
            or parsed.hostname not in self.allowlist_hosts
            or parsed.username is not None
            or parsed.password is not None
        ):
            raise DependencyPolicyDenied("dependency URL is outside the HTTPS allowlist")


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
    """D05 container invocation with an explicit deny-by-default execution boundary."""

    def __init__(
        self,
        *,
        image: str,
        workspace_limit_bytes: int = DEFAULT_WORKSPACE_LIMIT_BYTES,
    ) -> None:
        if workspace_limit_bytes < 1:
            raise ValueError("workspace limit must be positive")
        self._image = image
        self._workspace_limit_bytes = workspace_limit_bytes

    def execute(self, workspace: Path, command: TestCommand) -> CommandExecution:
        initial_size = _workspace_size(workspace)
        if initial_size > self._workspace_limit_bytes:
            return CommandExecution(
                argv=command.argv,
                exit_code=-1,
                duration_ms=0,
                stdout="",
                stderr="workspace disk budget exceeded before execution",
                timed_out=True,
            )
        container_name = f"codereview-sandbox-{uuid4().hex}"
        docker = (
            "docker",
            "run",
            "--rm",
            f"--name={container_name}",
            "--network=none",
            "--read-only",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--security-opt=seccomp=builtin",
            "--ipc=none",
            "--user=65532:65532",
            "--memory=512m",
            "--memory-swap=512m",
            "--cpus=1",
            "--pids-limit=128",
            "--ulimit=nofile=256:256",
            "--env=HOME=/home/sandbox",
            "--env=PYTHONDONTWRITEBYTECODE=1",
            "--env=PYTHONHASHSEED=0",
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
        stopped = threading.Event()
        disk_exceeded = threading.Event()

        def monitor_workspace() -> None:
            while not stopped.wait(0.05):
                if _workspace_size(workspace) <= self._workspace_limit_bytes:
                    continue
                disk_exceeded.set()
                subprocess.run(
                    ("docker", "kill", container_name),
                    check=False,
                    capture_output=True,
                    text=True,
                )
                return

        monitor = threading.Thread(target=monitor_workspace, daemon=True)
        monitor.start()
        try:
            completed = subprocess.run(
                docker,
                check=False,
                capture_output=True,
                text=True,
                timeout=command.timeout_seconds + 10,
            )
        except subprocess.TimeoutExpired as error:
            subprocess.run(
                ("docker", "rm", "--force", container_name),
                check=False,
                capture_output=True,
                text=True,
            )
            return CommandExecution(
                argv=command.argv,
                exit_code=-1,
                duration_ms=int((time.monotonic() - start) * 1000),
                stdout=_bounded(error.stdout or ""),
                stderr=_bounded(error.stderr or ""),
                timed_out=True,
            )
        finally:
            stopped.set()
            monitor.join(timeout=2)
        if disk_exceeded.is_set():
            return CommandExecution(
                argv=command.argv,
                exit_code=-1,
                duration_ms=int((time.monotonic() - start) * 1000),
                stdout=_bounded(completed.stdout),
                stderr="workspace disk budget exceeded",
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


def _workspace_size(workspace: Path) -> int:
    total = 0
    for path in workspace.rglob("*"):
        try:
            metadata = path.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISREG(metadata.st_mode):
            total += metadata.st_size
    return total
