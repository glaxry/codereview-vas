from datetime import timedelta

import pytest
from codereview_mas_contracts.domain import ConflictSet
from codereview_mas_contracts.enums import (
    ConflictStatus,
    MemorySourceKind,
    MemoryVerificationStatus,
)
from codereview_mas_contracts.phase4 import MemoryVerification, SupersedesEdge
from pydantic import ValidationError

from tools.sample_contracts import (
    ARTIFACT,
    BASE_TIME,
    CONFLICT,
    MEMORY_ID,
    SEMANTIC_FACT,
    SUPERSEDES_EDGE,
)


def test_phase4_fact_has_commit_scope_and_verified_provenance() -> None:
    assert SEMANTIC_FACT.validity.branch_scope == "main"
    assert SEMANTIC_FACT.verification.status is MemoryVerificationStatus.VERIFIED
    assert SEMANTIC_FACT.source_artifacts
    assert SEMANTIC_FACT.subject_fingerprints


def test_verification_method_and_source_cannot_disagree() -> None:
    payload = SEMANTIC_FACT.verification.model_dump()
    payload["source_kind"] = MemorySourceKind.RAW_PROMPT
    with pytest.raises(ValidationError, match="must agree"):
        MemoryVerification.model_validate(payload)


def test_resolved_conflict_requires_human_audit_fields() -> None:
    payload = CONFLICT.model_dump()
    payload.update(
        {
            "status": ConflictStatus.RESOLVED,
            "resolution_memory_id": MEMORY_ID,
            "resolved_at": BASE_TIME + timedelta(minutes=1),
        }
    )
    with pytest.raises(ValidationError, match="actor, reason and source"):
        ConflictSet.model_validate(payload)

    payload.update(
        {
            "resolution_actor": "maintainer:fixture",
            "resolution_reason": "Reviewed both immutable sources.",
            "resolution_source_artifact": ARTIFACT.model_dump(),
        }
    )
    resolved = ConflictSet.model_validate(payload)
    assert resolved.status is ConflictStatus.RESOLVED


def test_supersedes_edge_rejects_self_cycle() -> None:
    payload = SUPERSEDES_EDGE.model_dump()
    payload["superseded_memory_id"] = payload["superseding_memory_id"]
    with pytest.raises(ValidationError, match="cannot supersede itself"):
        SupersedesEdge.model_validate(payload)

    assert SUPERSEDES_EDGE.superseded_memory_id == MEMORY_ID
