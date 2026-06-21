"""Deadline, cancellation, heartbeat lease, and late-result controls."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta


class ReviewCancelledError(RuntimeError):
    pass


class DeadlineExceededError(RuntimeError):
    pass


class LeaseExpiredError(RuntimeError):
    pass


class LateResultError(RuntimeError):
    pass


@dataclass
class ExecutionControl:
    deadline: datetime
    now: Callable[[], datetime]
    cancelled: bool = False

    def checkpoint(self) -> None:
        if self.cancelled:
            raise ReviewCancelledError("review was cancelled")
        if self.now() >= self.deadline:
            raise DeadlineExceededError("review deadline was exceeded")

    def cancel(self) -> None:
        self.cancelled = True


@dataclass
class WorkerLease:
    timeout_seconds: int
    now: Callable[[], datetime]
    last_heartbeat: datetime
    terminal: bool = False

    def heartbeat(self) -> None:
        if self.terminal:
            raise LateResultError("terminal Worker cannot heartbeat")
        self.last_heartbeat = self.now()

    def require_active(self) -> None:
        if self.terminal:
            raise LateResultError("Worker result arrived after a terminal result")
        if self.now() >= self.last_heartbeat + timedelta(seconds=self.timeout_seconds):
            self.terminal = True
            raise LeaseExpiredError("Worker heartbeat lease expired")

    def accept_result(self) -> None:
        self.require_active()
        self.terminal = True
