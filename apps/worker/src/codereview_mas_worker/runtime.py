"""Lifecycle wrapper; handlers remain separately deployable and least-privileged."""

import hashlib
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
    WorkerCompletedData,
    WorkerCompletedEvent,
    WorkerFailedData,
    WorkerFailedEvent,
    WorkerStartedData,
    WorkerStartedEvent,
)


class PolicyDeniedError(RuntimeError):
    pass


@dataclass(frozen=True)
class WorkerExecutionResult:
    started: WorkerStartedEvent
    terminal: WorkerCompletedEvent | WorkerFailedEvent


@dataclass
class _Ledger:
    results: dict[str, WorkerExecutionResult] = field(default_factory=dict)
    command_hashes: dict[str, str] = field(default_factory=dict)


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

    def execute(
        self,
        *,
        worker: WorkerKind,
        command: Phase1WorkerCommand,
        handler: Callable[[Phase1WorkerCommand], tuple[ArtifactRef, ...]],
    ) -> WorkerExecutionResult:
        key = str(command.idempotency_key)
        command_hash = _sha(command.model_dump_json().encode())
        existing = self._ledger.results.get(key)
        if existing is not None:
            if self._ledger.command_hashes[key] != command_hash:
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
        try:
            if started_at >= command.deadline:
                raise TimeoutError("command deadline was exceeded")
            outputs = handler(command)
            if not outputs:
                raise ValueError("successful Worker must produce at least one Artifact")
            for artifact in outputs:
                if artifact.tenant_id != command.tenant_id:
                    raise ValueError("Worker output Artifact belongs to another tenant")
                self._artifacts.get_bytes(artifact)
            terminal: WorkerCompletedEvent | WorkerFailedEvent = WorkerCompletedEvent(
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
        self._ledger.command_hashes[key] = command_hash
        self._ledger.results[key] = result
        return result


def deny_phase1_execution(_command: Phase1WorkerCommand) -> tuple[ArtifactRef, ...]:
    raise PolicyDeniedError("Patch and Verification execution are disabled in Phase 1")


def _sha(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _stable_uuid(value: str) -> UUID:
    return UUID(bytes=hashlib.sha256(value.encode()).digest()[:16], version=4)
