from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from codereview_mas_artifacts import LocalArtifactStore
from codereview_mas_contracts import (
    ArtifactKind,
    ArtifactRef,
    ProducerMetadata,
    Sensitivity,
    WorkerKind,
)
from codereview_mas_contracts.worker_messages import (
    Phase1WorkerCommand,
    WorkerCancelledEvent,
    WorkerFailedEvent,
)
from codereview_mas_worker import Phase1WorkerRuntime, Phase2WorkerRuntime

from tools.sample_contracts import VERIFY_PATCH_COMMAND

NOW = datetime(2026, 6, 20, 8, 0, 1, tzinfo=UTC)


def _runtime(tmp_path: Path, clock: list[datetime]) -> tuple[Phase1WorkerRuntime, ArtifactRef]:
    artifacts = LocalArtifactStore(tmp_path / "artifacts")
    output = artifacts.put_json(
        tenant_id=VERIFY_PATCH_COMMAND.tenant_id,
        kind=ArtifactKind.VERIFICATION,
        sensitivity=Sensitivity.INTERNAL,
        value={"verified": True},
    )
    runtime = Phase2WorkerRuntime(
        artifact_store=artifacts,
        producer=ProducerMetadata(name="phase2-worker", version="1.0.0", instance_id="test"),
        now=lambda: clock.pop(0) if len(clock) > 1 else clock[0],
    )
    return runtime, output


def test_duplicate_verification_command_has_one_side_effect(tmp_path: Path) -> None:
    runtime, output = _runtime(tmp_path, [NOW])
    calls = 0

    def handler(_command: Phase1WorkerCommand) -> tuple[ArtifactRef, ...]:
        nonlocal calls
        calls += 1
        return (output,)

    first = runtime.execute(
        worker=WorkerKind.VERIFICATION,
        command=VERIFY_PATCH_COMMAND,
        handler=handler,
    )
    duplicate = runtime.execute(
        worker=WorkerKind.VERIFICATION,
        command=VERIFY_PATCH_COMMAND,
        handler=handler,
    )

    assert first == duplicate
    assert calls == 1


def test_retry_delivery_uses_stable_business_identity(tmp_path: Path) -> None:
    runtime, output = _runtime(tmp_path, [NOW])
    calls = 0

    def handler(_command: Phase1WorkerCommand) -> tuple[ArtifactRef, ...]:
        nonlocal calls
        calls += 1
        return (output,)

    first = runtime.execute(
        worker=WorkerKind.VERIFICATION,
        command=VERIFY_PATCH_COMMAND,
        handler=handler,
    )
    retry = VERIFY_PATCH_COMMAND.model_copy(
        update={"command_id": VERIFY_PATCH_COMMAND.command_id.new(), "attempt": 2}
    )
    repeated = runtime.execute(
        worker=WorkerKind.VERIFICATION,
        command=retry,
        handler=handler,
    )

    assert repeated == first
    assert calls == 1

    changed_input = retry.model_copy(
        update={"data": retry.data.model_copy(update={"sandbox_profile": "different-profile"})}
    )
    with pytest.raises(ValueError, match="different command content"):
        runtime.execute(
            worker=WorkerKind.VERIFICATION,
            command=changed_input,
            handler=handler,
        )


def test_cancelled_and_late_results_are_terminal_once(tmp_path: Path) -> None:
    runtime, output = _runtime(tmp_path, [NOW])
    runtime.request_cancellation(str(VERIFY_PATCH_COMMAND.idempotency_key))
    cancelled = runtime.execute(
        worker=WorkerKind.VERIFICATION,
        command=VERIFY_PATCH_COMMAND,
        handler=lambda _command: (output,),
    )
    assert isinstance(cancelled.terminal, WorkerCancelledEvent)

    command = VERIFY_PATCH_COMMAND.model_copy(
        update={"idempotency_key": "phase2:verification:late", "lease_seconds": 1}
    )
    late_runtime, late_output = _runtime(tmp_path / "late", [NOW, NOW + timedelta(seconds=2)])
    late = late_runtime.execute(
        worker=WorkerKind.VERIFICATION,
        command=command,
        handler=lambda _command: (late_output,),
    )
    assert isinstance(late.terminal, WorkerFailedEvent)
    assert late.terminal.data.error.code == "WORKER_HEARTBEAT_EXPIRED"
