from datetime import UTC, datetime
from pathlib import Path

import pytest
from codereview_mas_artifacts import LocalArtifactStore
from codereview_mas_contracts.common import ArtifactRef, ProducerMetadata
from codereview_mas_contracts.enums import ArtifactKind, Sensitivity, WorkerKind
from codereview_mas_contracts.ids import ArtifactId
from codereview_mas_contracts.worker_messages import (
    Phase1WorkerCommand,
    WorkerCancelledEvent,
    WorkerFailedEvent,
)
from codereview_mas_worker import (
    EventPublishError,
    Phase1WorkerRuntime,
    RetryableWorkerError,
    WorkerExecutionInProgressError,
    deny_phase1_execution,
)

from tools.sample_contracts import ANALYZE_COMMAND, SYNTHESIZE_PATCH_COMMAND

NOW = datetime(2026, 6, 20, 8, 0, 1, tzinfo=UTC)


def test_runtime_is_duplicate_safe_and_verifies_artifact_before_completed_event(
    tmp_path: Path,
) -> None:
    artifacts = LocalArtifactStore(tmp_path / "artifacts")
    output = artifacts.put_json(
        tenant_id=ANALYZE_COMMAND.tenant_id,
        kind=ArtifactKind.TOOL_OUTPUT,
        sensitivity=Sensitivity.INTERNAL,
        value={"ok": True},
    )
    runtime = Phase1WorkerRuntime(
        artifact_store=artifacts,
        producer=ProducerMetadata(name="worker-test", version="1.0.0", instance_id="test"),
        now=lambda: NOW,
    )
    calls = 0

    def handler(_command: Phase1WorkerCommand) -> tuple[ArtifactRef, ...]:
        nonlocal calls
        calls += 1
        return (output,)

    first = runtime.execute(
        worker=WorkerKind.CHANGE_INTELLIGENCE,
        command=ANALYZE_COMMAND,
        handler=handler,
    )
    duplicate = runtime.execute(
        worker=WorkerKind.CHANGE_INTELLIGENCE,
        command=ANALYZE_COMMAND,
        handler=handler,
    )

    assert first == duplicate
    assert calls == 1
    assert first.terminal.artifact_refs == (output,)


def test_patch_contract_runtime_is_deny_by_default(tmp_path: Path) -> None:
    runtime = Phase1WorkerRuntime(
        artifact_store=LocalArtifactStore(tmp_path / "artifacts"),
        producer=ProducerMetadata(name="worker-test", version="1.0.0", instance_id="test"),
        now=lambda: NOW,
    )

    result = runtime.execute(
        worker=WorkerKind.PATCH_SYNTHESIS,
        command=SYNTHESIZE_PATCH_COMMAND,
        handler=deny_phase1_execution,
    )

    assert isinstance(result.terminal, WorkerFailedEvent)
    assert result.terminal.data.error.code == "WORKER_POLICY_DENIED"


def test_runtime_rejects_uncommitted_artifact_before_completed_event(tmp_path: Path) -> None:
    artifacts = LocalArtifactStore(tmp_path / "artifacts")
    committed = artifacts.put_json(
        tenant_id=ANALYZE_COMMAND.tenant_id,
        kind=ArtifactKind.TOOL_OUTPUT,
        sensitivity=Sensitivity.INTERNAL,
        value={"ok": True},
    )
    forged = committed.model_copy(update={"artifact_id": ArtifactId.new()})
    runtime = Phase1WorkerRuntime(
        artifact_store=artifacts,
        producer=ProducerMetadata(name="worker-test", version="1.0.0", instance_id="test"),
        now=lambda: NOW,
    )

    result = runtime.execute(
        worker=WorkerKind.CHANGE_INTELLIGENCE,
        command=ANALYZE_COMMAND.model_copy(update={"idempotency_key": "worker:forged:1"}),
        handler=lambda _command: (forged,),
    )

    assert isinstance(result.terminal, WorkerFailedEvent)
    assert result.terminal.data.error.code == "WORKER_ARTIFACT_NOT_FOUND"


def test_runtime_cancels_result_requested_during_handler(tmp_path: Path) -> None:
    artifacts = LocalArtifactStore(tmp_path / "artifacts")
    output = artifacts.put_json(
        tenant_id=ANALYZE_COMMAND.tenant_id,
        kind=ArtifactKind.TOOL_OUTPUT,
        sensitivity=Sensitivity.INTERNAL,
        value={"ok": True},
    )
    runtime = Phase1WorkerRuntime(
        artifact_store=artifacts,
        producer=ProducerMetadata(name="worker-test", version="1.0.0", instance_id="test"),
        now=lambda: NOW,
    )
    command = ANALYZE_COMMAND.model_copy(update={"idempotency_key": "worker:cancel:1"})

    def handler(_command: Phase1WorkerCommand) -> tuple[ArtifactRef, ...]:
        runtime.request_cancellation(str(command.idempotency_key))
        return (output,)

    result = runtime.execute(
        worker=WorkerKind.CHANGE_INTELLIGENCE,
        command=command,
        handler=handler,
    )

    assert isinstance(result.terminal, WorkerCancelledEvent)


def test_runtime_heartbeat_renews_lease(tmp_path: Path) -> None:
    artifacts = LocalArtifactStore(tmp_path / "artifacts")
    output = artifacts.put_json(
        tenant_id=ANALYZE_COMMAND.tenant_id,
        kind=ArtifactKind.TOOL_OUTPUT,
        sensitivity=Sensitivity.INTERNAL,
        value={"ok": True},
    )
    clock = [NOW]
    runtime = Phase1WorkerRuntime(
        artifact_store=artifacts,
        producer=ProducerMetadata(name="worker-test", version="1.0.0", instance_id="test"),
        now=lambda: clock[0],
    )
    command = ANALYZE_COMMAND.model_copy(
        update={"idempotency_key": "worker:heartbeat:1", "lease_seconds": 10}
    )

    def handler(_command: Phase1WorkerCommand) -> tuple[ArtifactRef, ...]:
        clock[0] = NOW.replace(second=9)
        runtime.record_heartbeat(str(command.idempotency_key))
        clock[0] = NOW.replace(second=17)
        return (output,)

    result = runtime.execute(
        worker=WorkerKind.CHANGE_INTELLIGENCE,
        command=command,
        handler=handler,
    )

    assert not isinstance(result.terminal, WorkerFailedEvent)


def test_runtime_classifies_retryable_and_nonretryable_failures(tmp_path: Path) -> None:
    runtime = Phase1WorkerRuntime(
        artifact_store=LocalArtifactStore(tmp_path / "artifacts"),
        producer=ProducerMetadata(name="worker-test", version="1.0.0", instance_id="test"),
        now=lambda: NOW,
    )
    transient = runtime.execute(
        worker=WorkerKind.CHANGE_INTELLIGENCE,
        command=ANALYZE_COMMAND.model_copy(update={"idempotency_key": "worker:transient:1"}),
        handler=lambda _command: (_ for _ in ()).throw(
            RetryableWorkerError("temporary tool failure")
        ),
    )
    permanent = runtime.execute(
        worker=WorkerKind.CHANGE_INTELLIGENCE,
        command=ANALYZE_COMMAND.model_copy(update={"idempotency_key": "worker:permanent:1"}),
        handler=lambda _command: (_ for _ in ()).throw(ValueError("invalid input")),
    )
    unknown_tool_failure = runtime.execute(
        worker=WorkerKind.CHANGE_INTELLIGENCE,
        command=ANALYZE_COMMAND.model_copy(
            update={"idempotency_key": "worker:unknown-tool-failure:1"}
        ),
        handler=lambda _command: (_ for _ in ()).throw(RuntimeError("tool crashed")),
    )

    assert isinstance(transient.terminal, WorkerFailedEvent)
    assert transient.terminal.data.error.code == "WORKER_TOOL_FAILURE"
    assert transient.terminal.data.error.retry.retryable is True
    assert isinstance(permanent.terminal, WorkerFailedEvent)
    assert permanent.terminal.data.error.retry.retryable is False
    assert isinstance(unknown_tool_failure.terminal, WorkerFailedEvent)
    assert unknown_tool_failure.terminal.data.error.code == "WORKER_TOOL_FAILURE"
    assert unknown_tool_failure.terminal.data.error.retry.retryable is False


def test_runtime_retries_terminal_publish_without_repeating_handler(tmp_path: Path) -> None:
    artifacts = LocalArtifactStore(tmp_path / "artifacts")
    output = artifacts.put_json(
        tenant_id=ANALYZE_COMMAND.tenant_id,
        kind=ArtifactKind.TOOL_OUTPUT,
        sensitivity=Sensitivity.INTERNAL,
        value={"ok": True},
    )
    publish_calls = 0
    handler_calls = 0

    def publish(_event: object) -> None:
        nonlocal publish_calls
        publish_calls += 1
        if publish_calls == 1:
            raise RuntimeError("outbox temporarily unavailable")

    runtime = Phase1WorkerRuntime(
        artifact_store=artifacts,
        producer=ProducerMetadata(name="worker-test", version="1.0.0", instance_id="test"),
        now=lambda: NOW,
        terminal_event_publisher=publish,
    )
    command = ANALYZE_COMMAND.model_copy(update={"idempotency_key": "worker:publish:1"})

    def handler(_command: Phase1WorkerCommand) -> tuple[ArtifactRef, ...]:
        nonlocal handler_calls
        handler_calls += 1
        return (output,)

    with pytest.raises(EventPublishError):
        runtime.execute(
            worker=WorkerKind.CHANGE_INTELLIGENCE,
            command=command,
            handler=handler,
        )
    result = runtime.execute(
        worker=WorkerKind.CHANGE_INTELLIGENCE,
        command=command,
        handler=handler,
    )

    assert handler_calls == 1
    assert publish_calls == 2
    assert result.terminal.artifact_refs == (output,)


def test_runtime_claims_idempotency_before_handler_and_checks_permission(tmp_path: Path) -> None:
    artifacts = LocalArtifactStore(tmp_path / "artifacts")
    output = artifacts.put_json(
        tenant_id=ANALYZE_COMMAND.tenant_id,
        kind=ArtifactKind.TOOL_OUTPUT,
        sensitivity=Sensitivity.INTERNAL,
        value={"ok": True},
    )
    runtime = Phase1WorkerRuntime(
        artifact_store=artifacts,
        producer=ProducerMetadata(name="worker-test", version="1.0.0", instance_id="test"),
        now=lambda: NOW,
    )
    handler_called = False
    with pytest.raises(ValueError):
        runtime.execute(
            worker=WorkerKind.REPORT,
            command=ANALYZE_COMMAND,
            handler=lambda _command: (output,),
        )

    def handler(_command: Phase1WorkerCommand) -> tuple[ArtifactRef, ...]:
        nonlocal handler_called
        handler_called = True
        with pytest.raises(WorkerExecutionInProgressError):
            runtime.execute(
                worker=WorkerKind.CHANGE_INTELLIGENCE,
                command=ANALYZE_COMMAND,
                handler=lambda _duplicate: (output,),
            )
        return (output,)

    runtime.execute(
        worker=WorkerKind.CHANGE_INTELLIGENCE,
        command=ANALYZE_COMMAND,
        handler=handler,
    )
    assert handler_called is True
