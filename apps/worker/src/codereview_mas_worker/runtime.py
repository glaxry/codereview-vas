"""Lifecycle wrapper; handlers remain separately deployable and least-privileged."""

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from threading import RLock
from uuid import UUID

from codereview_mas_artifacts import (
    ArtifactIntegrityError,
    ArtifactNotFoundError,
    LocalArtifactStore,
)
from codereview_mas_contracts.common import ArtifactRef, ErrorDetail, ProducerMetadata, RetryAdvice
from codereview_mas_contracts.enums import CommandType, WorkerErrorCode, WorkerKind, WorkerOutcome
from codereview_mas_contracts.ids import EventId, WorkerRunId
from codereview_mas_contracts.worker_messages import (
    Phase1WorkerCommand,
    WorkerCancelledData,
    WorkerCancelledEvent,
    WorkerCompletedData,
    WorkerCompletedEvent,
    WorkerFailedData,
    WorkerFailedEvent,
    WorkerStartedData,
    WorkerStartedEvent,
)
from codereview_mas_observability import RetentionReason, SpanName, Telemetry


class PolicyDeniedError(RuntimeError):
    pass


class HeartbeatExpiredError(TimeoutError):
    pass


class RetryableWorkerError(RuntimeError):
    """Transient tool/infrastructure failure that may be retried."""


class EventPublishError(RuntimeError):
    """Terminal event publication failed after outputs were committed."""


class WorkerExecutionInProgressError(RuntimeError):
    """An equal idempotency claim is already executing."""


@dataclass(frozen=True)
class WorkerExecutionResult:
    started: WorkerStartedEvent
    terminal: WorkerCompletedEvent | WorkerFailedEvent | WorkerCancelledEvent


@dataclass
class _Ledger:
    results: dict[str, WorkerExecutionResult] = field(default_factory=dict)
    pending_results: dict[str, WorkerExecutionResult] = field(default_factory=dict)
    command_fingerprints: dict[str, str] = field(default_factory=dict)
    in_flight: set[str] = field(default_factory=set)
    cancelled: set[str] = field(default_factory=set)
    heartbeats: dict[str, datetime] = field(default_factory=dict)


class Phase1WorkerRuntime:
    def __init__(
        self,
        *,
        artifact_store: LocalArtifactStore,
        producer: ProducerMetadata,
        now: Callable[[], datetime],
        terminal_event_publisher: Callable[
            [WorkerCompletedEvent | WorkerFailedEvent | WorkerCancelledEvent], None
        ] = lambda _event: None,
        telemetry: Telemetry | None = None,
    ) -> None:
        self._artifacts = artifact_store
        self._producer = producer
        self._now = now
        self._publish_terminal = terminal_event_publisher
        self._ledger = _Ledger()
        self._lock = RLock()
        self._telemetry = telemetry

    def request_cancellation(self, idempotency_key: str) -> None:
        with self._lock:
            self._ledger.cancelled.add(idempotency_key)

    def is_cancellation_requested(self, idempotency_key: str) -> bool:
        with self._lock:
            return idempotency_key in self._ledger.cancelled

    def record_heartbeat(self, idempotency_key: str) -> None:
        with self._lock:
            if idempotency_key not in self._ledger.in_flight:
                raise ValueError("heartbeat does not belong to an active Worker execution")
            self._ledger.heartbeats[idempotency_key] = self._now()

    def execute(
        self,
        *,
        worker: WorkerKind,
        command: Phase1WorkerCommand,
        handler: Callable[[Phase1WorkerCommand], tuple[ArtifactRef, ...]],
    ) -> WorkerExecutionResult:
        if self._telemetry is None:
            return self._execute(worker=worker, command=command, handler=handler)
        retention = RetentionReason.FAILURE if command.attempt > 1 else RetentionReason.NORMAL
        with self._telemetry.span(
            SpanName.WORKER,
            attributes={
                "tenant.id": str(command.tenant_id),
                "task.id": str(command.task_id),
                "worker.name": worker.value,
                "workflow.version": command.workflow_version,
                "outcome": "execute",
            },
            retention=retention,
        ):
            return self._execute(worker=worker, command=command, handler=handler)

    def _execute(
        self,
        *,
        worker: WorkerKind,
        command: Phase1WorkerCommand,
        handler: Callable[[Phase1WorkerCommand], tuple[ArtifactRef, ...]],
    ) -> WorkerExecutionResult:
        key = str(command.idempotency_key)
        command_fingerprint = _command_fingerprint(command)
        _validate_worker_command(worker, CommandType(command.data.command_type))
        with self._lock:
            existing = self._ledger.results.get(key)
            if existing is not None:
                self._assert_same_command(key, command_fingerprint)
                return existing
            pending = self._ledger.pending_results.get(key)
            if pending is not None:
                self._assert_same_command(key, command_fingerprint)
                return self._publish_pending(key, pending)
            if key in self._ledger.in_flight:
                self._assert_same_command(key, command_fingerprint)
                raise WorkerExecutionInProgressError(
                    "idempotent Worker execution is already in progress"
                )
            self._ledger.command_fingerprints[key] = command_fingerprint
            self._ledger.in_flight.add(key)
        started_at = self._now()
        with self._lock:
            self._ledger.heartbeats[key] = started_at
        run_id = WorkerRunId(_stable_uuid(f"run:{command.tenant_id}:{key}"))
        started = WorkerStartedEvent(
            event_id=EventId(_stable_uuid(f"event:{key}:started")),
            schema_artifact_version="1.0.0",
            source="/workers/phase1-runtime",
            subject="worker-run",
            occurred_at=started_at,
            tenant_id=command.tenant_id,
            task_id=command.task_id,
            sequence=1,
            producer=self._producer,
            correlation_id=command.task_id,
            causation_id=command.command_id,
            trace_context=command.trace_context,
            data=WorkerStartedData(
                worker=worker,
                worker_run_id=run_id,
                command_type=CommandType(command.data.command_type),
                attempt=command.attempt,
                lease_expires_at=started_at + timedelta(seconds=command.lease_seconds),
            ),
        )
        terminal: WorkerCompletedEvent | WorkerFailedEvent | WorkerCancelledEvent
        try:
            if started_at >= command.deadline:
                raise TimeoutError("command deadline was exceeded")
            if self.is_cancellation_requested(key):
                terminal = WorkerCancelledEvent(
                    event_id=EventId(_stable_uuid(f"event:{key}:cancelled")),
                    schema_artifact_version="1.0.0",
                    source="/workers/runtime",
                    subject="worker-run",
                    occurred_at=self._now(),
                    tenant_id=command.tenant_id,
                    task_id=command.task_id,
                    sequence=2,
                    producer=self._producer,
                    correlation_id=command.task_id,
                    causation_id=started.event_id,
                    trace_context=command.trace_context,
                    data=WorkerCancelledData(
                        worker=worker,
                        worker_run_id=run_id,
                        reason="Worker command was cancelled before execution.",
                    ),
                )
                result = WorkerExecutionResult(started=started, terminal=terminal)
                return self._commit_result(key, result)
            outputs = handler(command)
            finished_at = self._now()
            if self.is_cancellation_requested(key):
                terminal = WorkerCancelledEvent(
                    event_id=EventId(_stable_uuid(f"event:{key}:cancelled")),
                    schema_artifact_version="1.0.0",
                    source="/workers/runtime",
                    subject="worker-run",
                    occurred_at=finished_at,
                    tenant_id=command.tenant_id,
                    task_id=command.task_id,
                    sequence=2,
                    producer=self._producer,
                    correlation_id=command.task_id,
                    causation_id=started.event_id,
                    trace_context=command.trace_context,
                    data=WorkerCancelledData(
                        worker=worker,
                        worker_run_id=run_id,
                        reason="Worker command was cancelled during execution.",
                    ),
                )
                result = WorkerExecutionResult(started=started, terminal=terminal)
                return self._commit_result(key, result)
            if finished_at >= command.deadline:
                raise TimeoutError("Worker result arrived after the command deadline")
            with self._lock:
                last_heartbeat = self._ledger.heartbeats[key]
            if finished_at >= last_heartbeat + timedelta(seconds=command.lease_seconds):
                raise HeartbeatExpiredError("Worker result arrived after its heartbeat lease")
            if not outputs:
                raise ValueError("successful Worker must produce at least one Artifact")
            for artifact in outputs:
                if artifact.tenant_id != command.tenant_id:
                    raise ValueError("Worker output Artifact belongs to another tenant")
                self._artifacts.get_bytes(artifact)
            terminal = WorkerCompletedEvent(
                event_id=EventId(_stable_uuid(f"event:{key}:completed")),
                schema_artifact_version="1.0.0",
                source="/workers/phase1-runtime",
                subject="worker-run",
                occurred_at=self._now(),
                tenant_id=command.tenant_id,
                task_id=command.task_id,
                sequence=2,
                producer=self._producer,
                correlation_id=command.task_id,
                causation_id=started.event_id,
                trace_context=command.trace_context,
                artifact_refs=outputs,
                data=WorkerCompletedData(
                    worker=worker,
                    worker_run_id=run_id,
                    output_artifact_refs=outputs,
                ),
            )
        except (
            ArtifactIntegrityError,
            ArtifactNotFoundError,
            TimeoutError,
            ValueError,
            RuntimeError,
        ) as error:
            code = (
                WorkerErrorCode.POLICY_DENIED
                if isinstance(error, PolicyDeniedError)
                else WorkerErrorCode.HEARTBEAT_EXPIRED
                if isinstance(error, HeartbeatExpiredError)
                else WorkerErrorCode.DEADLINE_EXCEEDED
                if isinstance(error, TimeoutError)
                else WorkerErrorCode.ARTIFACT_NOT_FOUND
                if isinstance(error, (ArtifactIntegrityError, ArtifactNotFoundError))
                else WorkerErrorCode.TOOL_FAILURE
                if isinstance(error, RuntimeError)
                else WorkerErrorCode.INVALID_INPUT
            )
            retryable = isinstance(error, RetryableWorkerError)
            terminal = WorkerFailedEvent(
                event_id=EventId(_stable_uuid(f"event:{key}:failed:{code}")),
                schema_artifact_version="1.0.0",
                source="/workers/phase1-runtime",
                subject="worker-run",
                occurred_at=self._now(),
                tenant_id=command.tenant_id,
                task_id=command.task_id,
                sequence=2,
                producer=self._producer,
                correlation_id=command.task_id,
                causation_id=started.event_id,
                trace_context=command.trace_context,
                data=WorkerFailedData(
                    worker=worker,
                    worker_run_id=run_id,
                    outcome=WorkerOutcome.FAILED,
                    error=ErrorDetail(
                        code=code,
                        message=str(error),
                        retry=RetryAdvice(
                            retryable=retryable,
                            max_attempts=3 if retryable else 1,
                        ),
                    ),
                ),
            )
        result = WorkerExecutionResult(started=started, terminal=terminal)
        return self._commit_result(key, result)

    def _assert_same_command(self, key: str, command_fingerprint: str) -> None:
        if self._ledger.command_fingerprints[key] != command_fingerprint:
            raise ValueError("idempotency key was reused with different command content")

    def _publish_pending(self, key: str, result: WorkerExecutionResult) -> WorkerExecutionResult:
        try:
            self._publish_terminal(result.terminal)
        except Exception as error:
            raise EventPublishError("terminal Worker event publication failed") from error
        self._ledger.pending_results.pop(key, None)
        self._ledger.results[key] = result
        return result

    def _commit_result(self, key: str, result: WorkerExecutionResult) -> WorkerExecutionResult:
        try:
            self._publish_terminal(result.terminal)
        except Exception as error:
            with self._lock:
                self._ledger.pending_results[key] = result
                self._release_claim(key)
            raise EventPublishError("terminal Worker event publication failed") from error
        with self._lock:
            self._ledger.results[key] = result
            self._release_claim(key)
        return result

    def _release_claim(self, key: str) -> None:
        self._ledger.in_flight.discard(key)
        self._ledger.heartbeats.pop(key, None)


def deny_phase1_execution(_command: Phase1WorkerCommand) -> tuple[ArtifactRef, ...]:
    raise PolicyDeniedError("Patch and Verification execution are disabled in Phase 1")


Phase2WorkerRuntime = Phase1WorkerRuntime


def _sha(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _command_fingerprint(command: Phase1WorkerCommand) -> str:
    """Hash stable business inputs, excluding per-delivery retry metadata."""

    payload = command.model_dump(
        mode="json",
        exclude={"command_id", "attempt", "deadline", "lease_seconds", "trace_context"},
    )
    return _sha(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode())


def _stable_uuid(value: str) -> UUID:
    return UUID(bytes=hashlib.sha256(value.encode()).digest()[:16], version=4)


_WORKER_COMMANDS: dict[WorkerKind, CommandType] = {
    WorkerKind.CHANGE_INTELLIGENCE: CommandType.ANALYZE_CHANGES,
    WorkerKind.REVIEW: CommandType.REVIEW_CONTEXT,
    WorkerKind.ISSUE_JUDGE: CommandType.JUDGE_ISSUES,
    WorkerKind.PATCH_SYNTHESIS: CommandType.SYNTHESIZE_PATCH,
    WorkerKind.VERIFICATION: CommandType.VERIFY_PATCH,
    WorkerKind.REPORT: CommandType.BUILD_REPORT,
}


def _validate_worker_command(worker: WorkerKind, command_type: CommandType) -> None:
    if _WORKER_COMMANDS[worker] is not command_type:
        raise ValueError(f"{worker} is not permitted to execute {command_type}")
