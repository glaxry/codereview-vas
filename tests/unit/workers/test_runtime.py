from datetime import UTC, datetime
from pathlib import Path

from codereview_mas_artifacts import LocalArtifactStore
from codereview_mas_contracts.common import ArtifactRef, ProducerMetadata
from codereview_mas_contracts.enums import ArtifactKind, Sensitivity, WorkerKind
from codereview_mas_contracts.ids import ArtifactId
from codereview_mas_contracts.worker_messages import Phase1WorkerCommand, WorkerFailedEvent
from codereview_mas_worker import Phase1WorkerRuntime, deny_phase1_execution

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
