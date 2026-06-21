"""Lifecycle wrapper; handlers remain separately deployable and least-privileged."""

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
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


class PolicyDeniedError(RuntimeError):
    pass


class HeartbeatExpiredError(TimeoutError):
    pass


@dataclass(frozen=True)
class WorkerExecutionResult:
    started: WorkerStartedEvent
    terminal: WorkerCompletedEvent | WorkerFailedEvent | WorkerCancelledEvent


@dataclass
class _Ledger:
    results: dict[str, WorkerExecutionResult] = field(default_factory=dict)
    command_fingerprints: dict[str, str] = field(default_factory=dict)
    cancelled: set[str] = field(default_factory=set)


class Phase1WorkerRuntime:
    def __init__(
        self,
        *,
        artifact_store: LocalArtifactStore,
        producer: ProducerMetadata,
        now: Callable[[], datetime],
    ) -> None:
        self._artifacts = artifact_store
        self._producer = producer
        self._now = now
        self._ledger = _Ledger()

    def request_cancellation(self, idempotency_key: str) -> None:
        self._ledger.cancelled.add(idempotency_key)

    def execute(
        self,
        *,
        worker: WorkerKind,
        command: Phase1WorkerCommand,
        handler: Callable[[Phase1WorkerCommand], tuple[ArtifactRef, ...]],
    ) -> WorkerExecutionResult:
        key = str(command.idempotency_key)
        command_fingerprint = _command_fingerprint(command)
        existing = self._ledger.results.get(key)
        if existing is not None:
            if self._ledger.command_fingerprints[key] != command_fingerprint:
                raise ValueError("idempotency key was reused with different command content")
            return existing
        started_at = self._now()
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
            if key in self._ledger.cancelled:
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
                self._ledger.command_fingerprints[key] = command_fingerprint
                self._ledger.results[key] = result
                return result
            outputs = handler(command)
            finished_at = self._now()
            if finished_at >= command.deadline:
                raise TimeoutError("Worker result arrived after the command deadline")
            if finished_at >= started_at + timedelta(seconds=command.lease_seconds):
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
            PolicyDeniedError,
            TimeoutError,
            ValueError,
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
                else WorkerErrorCode.INVALID_INPUT
            )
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
                        retry=RetryAdvice(retryable=False, max_attempts=1),
                    ),
                ),
            )
        result = WorkerExecutionResult(started=started, terminal=terminal)
        self._ledger.command_fingerprints[key] = command_fingerprint
        self._ledger.results[key] = result
        return result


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
