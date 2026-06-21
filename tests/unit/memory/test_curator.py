from datetime import timedelta

import pytest
from codereview_mas_contracts.enums import (
    IssueStatus,
    MemoryChangeKind,
    MemoryLifecycleState,
    MemorySourceKind,
    MemoryVerificationStatus,
)
from codereview_mas_contracts.ids import MemoryId, SupersedesEdgeId, TenantId
from codereview_mas_contracts.phase4 import SemanticFact, SupersedesEdge
from codereview_mas_memory import MemoryConflictError, MemoryCurator, MemoryWriteDenied

from tools.sample_contracts import ARTIFACT, BASE_TIME, SEMANTIC_FACT


def _fact(number: int, *, statement: str = "Verified fact.") -> SemanticFact:
    return SEMANTIC_FACT.model_copy(
        update={
            "memory_id": MemoryId.new(),
            "statement": f"{statement} {number}",
            "subject_fingerprints": ("symbol:src/auth.py::verify",),
        }
    )


def test_verified_only_write_is_idempotent_and_scope_safe() -> None:
    curator = MemoryCurator()
    result = curator.write(
        SEMANTIC_FACT,
        tenant_id=SEMANTIC_FACT.tenant_id,
        repository_id=SEMANTIC_FACT.repository_id,
        issue_status=IssueStatus.ACCEPTED,
    )
    duplicate = curator.write(
        SEMANTIC_FACT,
        tenant_id=SEMANTIC_FACT.tenant_id,
        repository_id=SEMANTIC_FACT.repository_id,
        issue_status=IssueStatus.ACCEPTED,
    )
    assert result.duplicate is False
    assert duplicate.duplicate is True
    with pytest.raises(MemoryWriteDenied, match="scope"):
        curator.write(
            _fact(1),
            tenant_id=TenantId.new(),
            repository_id=SEMANTIC_FACT.repository_id,
        )


@pytest.mark.parametrize("status", [IssueStatus.HYPOTHESIS, IssueStatus.REJECTED])
def test_hypothesis_and_rejected_issue_are_denied(status: IssueStatus) -> None:
    with pytest.raises(MemoryWriteDenied, match="cannot enter"):
        MemoryCurator().write(
            SEMANTIC_FACT,
            tenant_id=SEMANTIC_FACT.tenant_id,
            repository_id=SEMANTIC_FACT.repository_id,
            issue_status=status,
        )


def test_unverified_and_raw_prompt_sources_are_denied() -> None:
    unverified = SEMANTIC_FACT.model_copy(
        update={
            "verification": SEMANTIC_FACT.verification.model_copy(
                update={"status": MemoryVerificationStatus.UNVERIFIED}
            )
        }
    )
    raw_prompt = SEMANTIC_FACT.model_copy(
        update={
            "verification": SEMANTIC_FACT.verification.model_copy(
                update={"source_kind": MemorySourceKind.RAW_PROMPT}
            )
        }
    )
    for candidate in (unverified, raw_prompt):
        with pytest.raises(MemoryWriteDenied):
            MemoryCurator().write(
                candidate,
                tenant_id=candidate.tenant_id,
                repository_id=candidate.repository_id,
            )


def test_change_mapping_and_conflict_resolution_are_auditable() -> None:
    curator = MemoryCurator()
    first = _fact(1)
    second = _fact(2, statement="Contradictory verified fact.")
    curator.write(first, tenant_id=first.tenant_id, repository_id=first.repository_id)
    assert (
        curator.invalidate(
            first.memory_id,
            tenant_id=first.tenant_id,
            repository_id=first.repository_id,
            change=MemoryChangeKind.COMPATIBLE_CHANGE,
            changed_at=BASE_TIME,
        ).freshness
        is MemoryLifecycleState.NEEDS_REVALIDATION
    )
    result = curator.write(
        second,
        tenant_id=second.tenant_id,
        repository_id=second.repository_id,
        contradicts=(first.memory_id,),
    )
    assert result.conflict is not None
    assert result.memory.freshness is MemoryLifecycleState.CONFLICTED
    resolved = curator.resolve_conflict(
        result.conflict.conflict_set_id,
        selected_memory_id=second.memory_id,
        actor_identity="maintainer:fixture",
        reason="The newer tool evidence matches the current contract.",
        source_artifact=ARTIFACT,
        resolved_at=BASE_TIME + timedelta(minutes=2),
        supersede=(first.memory_id,),
    )
    assert resolved.resolution_actor == "maintainer:fixture"
    assert curator.memories[0].freshness is MemoryLifecycleState.STALE


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (MemoryChangeKind.UNCHANGED, MemoryLifecycleState.CURRENT),
        (MemoryChangeKind.COMPATIBLE_CHANGE, MemoryLifecycleState.NEEDS_REVALIDATION),
        (MemoryChangeKind.DELETED, MemoryLifecycleState.STALE),
        (MemoryChangeKind.CONTRACT_CHANGED, MemoryLifecycleState.STALE),
    ],
)
def test_memory_change_state_machine(
    change: MemoryChangeKind, expected: MemoryLifecycleState
) -> None:
    curator = MemoryCurator()
    fact = _fact(10)
    curator.write(fact, tenant_id=fact.tenant_id, repository_id=fact.repository_id)
    updated = curator.invalidate(
        fact.memory_id,
        tenant_id=fact.tenant_id,
        repository_id=fact.repository_id,
        change=change,
        changed_at=BASE_TIME,
        last_valid_commit="b" * 40 if expected is MemoryLifecycleState.STALE else None,
    )
    assert updated.freshness is expected
    if expected is MemoryLifecycleState.STALE:
        assert updated.validity.valid_to_commit == "b" * 40


def test_supersedes_chain_rejects_cycles() -> None:
    curator = MemoryCurator()
    facts = tuple(_fact(index) for index in range(3))
    for fact in facts:
        curator.write(fact, tenant_id=fact.tenant_id, repository_id=fact.repository_id)

    def edge(new: int, old: int) -> SupersedesEdge:
        return SupersedesEdge(
            edge_id=SupersedesEdgeId.new(),
            tenant_id=facts[0].tenant_id,
            repository_id=facts[0].repository_id,
            superseding_memory_id=facts[new].memory_id,
            superseded_memory_id=facts[old].memory_id,
            actor_identity="maintainer:fixture",
            reason="Verified replacement chain.",
            source_artifact=ARTIFACT,
            created_at=BASE_TIME,
        )

    curator.add_supersedes(edge(1, 0))
    curator.add_supersedes(edge(2, 1))
    with pytest.raises(MemoryConflictError, match="acyclic"):
        curator.add_supersedes(edge(0, 2))
