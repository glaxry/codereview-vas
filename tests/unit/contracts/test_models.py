from datetime import UTC, datetime

import pytest
from codereview_mas_contracts.common import ArtifactRef, Budget, CodeLocation, TraceContext
from codereview_mas_contracts.domain import Evidence
from codereview_mas_contracts.enums import (
    ArtifactKind,
    ConflictStatus,
    EvidenceKind,
    Sensitivity,
)
from codereview_mas_contracts.ids import (
    ArtifactId,
    CommandId,
    EvidenceId,
    TaskId,
    TenantId,
)
from codereview_mas_contracts.messages import CommandEnvelope, StartReviewData
from pydantic import ValidationError

from tools.sample_contracts import CONFLICT, MEMORY, RELATED_MEMORY_ID

HASH = "sha256:" + "a" * 64
GIT_SHA = "b" * 40


def test_command_envelope_round_trips_with_strong_ids() -> None:
    tenant_id = TenantId.new()
    task_id = TaskId.new()
    command = CommandEnvelope[StartReviewData](
        command_id=CommandId.new(),
        tenant_id=tenant_id,
        task_id=task_id,
        idempotency_key="review:12345678",
        attempt=1,
        deadline=datetime(2026, 6, 20, 12, 0, tzinfo=UTC),
        lease_seconds=60,
        trace_context=TraceContext(traceparent="00-" + "1" * 32 + "-" + "2" * 16 + "-01"),
        workflow_version="review-workflow-1",
        budget=Budget(
            max_model_tokens=0,
            max_tool_calls=0,
            max_cost_microusd=0,
            timeout_seconds=300,
        ),
        data=StartReviewData(base_sha=GIT_SHA, head_sha="c" * 40),
    )

    payload = command.model_dump_json()
    restored = CommandEnvelope[StartReviewData].model_validate_json(payload)

    assert restored == command
    assert restored.task_id == task_id


def test_strict_models_reject_unknown_fields_and_naive_time() -> None:
    with pytest.raises(ValidationError):
        TraceContext(
            traceparent="00-" + "1" * 32 + "-" + "2" * 16 + "-01",
            unexpected="rejected",  # type: ignore[call-arg]
        )

    with pytest.raises(ValidationError, match="timezone-aware"):
        CommandEnvelope[StartReviewData](
            command_id=CommandId.new(),
            tenant_id=TenantId.new(),
            task_id=TaskId.new(),
            idempotency_key="review:12345678",
            attempt=1,
            deadline=datetime(2026, 6, 20, 12, 0),
            lease_seconds=60,
            trace_context=TraceContext(traceparent="00-" + "1" * 32 + "-" + "2" * 16 + "-01"),
            workflow_version="review-workflow-1",
            budget=Budget(
                max_model_tokens=0,
                max_tool_calls=0,
                max_cost_microusd=0,
                timeout_seconds=300,
            ),
            data=StartReviewData(base_sha=GIT_SHA, head_sha="c" * 40),
        )


def test_code_location_rejects_path_traversal() -> None:
    with pytest.raises(ValidationError, match="traversal-free"):
        CodeLocation(path="../secret", start_line=1, end_line=2, content_hash=HASH)


def test_evidence_rejects_cross_tenant_artifact() -> None:
    with pytest.raises(ValidationError, match="tenant_id must match"):
        Evidence(
            evidence_id=EvidenceId.new(),
            tenant_id=TenantId.new(),
            task_id=TaskId.new(),
            kind=EvidenceKind.CODE,
            summary="Relevant changed line",
            artifact=ArtifactRef(
                tenant_id=TenantId.new(),
                artifact_id=ArtifactId.new(),
                kind=ArtifactKind.TOOL_OUTPUT,
                content_hash=HASH,
                media_type="application/json",
                size_bytes=12,
                sensitivity=Sensitivity.INTERNAL,
            ),
            strength=0.8,
        )


def test_memory_rejects_cross_tenant_artifact() -> None:
    payload = MEMORY.model_dump(mode="json")
    payload["source_artifacts"][0]["tenant_id"] = str(TenantId.new())

    with pytest.raises(ValidationError, match="same tenant"):
        MEMORY.__class__.model_validate(payload)


def test_conflict_resolution_must_reference_a_member() -> None:
    payload = CONFLICT.model_dump(mode="json")
    payload.update(
        {
            "status": ConflictStatus.RESOLVED,
            "resolution_memory_id": str(TenantId.new()),
            "resolved_at": "2026-06-20T09:00:00Z",
        }
    )

    with pytest.raises(ValidationError, match="must belong"):
        CONFLICT.__class__.model_validate(payload)

    valid = CONFLICT.model_copy(
        update={
            "status": ConflictStatus.RESOLVED,
            "resolution_memory_id": RELATED_MEMORY_ID,
            "resolved_at": datetime(2026, 6, 20, 9, 0, tzinfo=UTC),
        }
    )
    assert valid.status is ConflictStatus.RESOLVED
