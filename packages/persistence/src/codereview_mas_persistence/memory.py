"""PostgreSQL adapter for verified Memory facts and usage provenance."""

from datetime import datetime

from codereview_mas_contracts.enums import MemoryVerificationStatus
from codereview_mas_contracts.ids import (
    ArtifactId,
    IndexVersionId,
    MemoryId,
    RepositoryId,
    TaskId,
    TenantId,
)
from codereview_mas_contracts.phase4 import EpisodicCase, ProceduralPolicy, SemanticFact
from sqlalchemy import Connection, select
from sqlalchemy.dialects.postgresql import insert

from .schema import memories, memory_sources, memory_subjects, task_index_usages, task_memory_usages

MemoryObject = SemanticFact | EpisodicCase | ProceduralPolicy


def persist_verified_memory(connection: Connection, memory: MemoryObject) -> bool:
    if memory.verification.status is not MemoryVerificationStatus.VERIFIED:
        raise ValueError("persistence accepts verified Memory only")
    typed: dict[str, object | None] = {
        "fact_kind": memory.fact_kind if isinstance(memory, SemanticFact) else None,
        "task_id": memory.task_id.root if isinstance(memory, EpisodicCase) else None,
        "issue_id": memory.issue_id.root if isinstance(memory, EpisodicCase) else None,
        "verification_id": (
            memory.verification_id.root if isinstance(memory, EpisodicCase) else None
        ),
        "policy_key": memory.policy_key if isinstance(memory, ProceduralPolicy) else None,
        "policy_version": (memory.policy_version if isinstance(memory, ProceduralPolicy) else None),
        "approved_by": memory.approved_by if isinstance(memory, ProceduralPolicy) else None,
    }
    memory_type = (
        "semantic_fact"
        if isinstance(memory, SemanticFact)
        else "episodic_case"
        if isinstance(memory, EpisodicCase)
        else "procedural_policy"
    )
    result = connection.execute(
        insert(memories)
        .values(
            id=memory.memory_id.root,
            tenant_id=memory.tenant_id.root,
            repository_id=memory.repository_id.root,
            memory_type=memory_type,
            branch_scope=memory.validity.branch_scope,
            valid_from_commit=memory.validity.valid_from_commit,
            valid_to_commit=memory.validity.valid_to_commit,
            statement=memory.statement,
            verification_status=memory.verification.status,
            verification_method=memory.verification.method,
            source_kind=memory.verification.source_kind,
            verifier_identity=memory.verification.verifier_identity,
            verified_at=memory.verification.verified_at,
            confidence=memory.confidence,
            freshness=memory.freshness,
            created_by=memory.created_by,
            schema_version=memory.schema_version,
            created_at=memory.created_at,
            **typed,
        )
        .on_conflict_do_nothing(index_elements=[memories.c.id])
    )
    inserted = bool(result.rowcount)
    if not inserted:
        return False
    connection.execute(
        insert(memory_subjects),
        [
            {
                "tenant_id": memory.tenant_id.root,
                "repository_id": memory.repository_id.root,
                "memory_id": memory.memory_id.root,
                "subject_fingerprint": subject,
            }
            for subject in memory.subject_fingerprints
        ],
    )
    artifact_roles: dict[object, str] = {
        artifact.artifact_id.root: "source" for artifact in memory.source_artifacts
    }
    artifact_roles.update(
        {
            artifact.artifact_id.root: "verification"
            for artifact in memory.verification.evidence_artifacts
        }
    )
    connection.execute(
        insert(memory_sources),
        [
            {
                "tenant_id": memory.tenant_id.root,
                "repository_id": memory.repository_id.root,
                "memory_id": memory.memory_id.root,
                "artifact_id": artifact_id,
                "source_role": role,
            }
            for artifact_id, role in artifact_roles.items()
        ],
    )
    return True


def record_memory_usage(
    connection: Connection,
    *,
    tenant_id: TenantId,
    task_id: TaskId,
    memory_ids: tuple[MemoryId, ...],
    selection_artifact_id: ArtifactId,
    used_at: datetime,
) -> None:
    if not memory_ids:
        return
    connection.execute(
        insert(task_memory_usages).on_conflict_do_nothing(),
        [
            {
                "tenant_id": tenant_id.root,
                "task_id": task_id.root,
                "memory_id": memory_id.root,
                "selection_artifact_id": selection_artifact_id.root,
                "used_at": used_at,
            }
            for memory_id in memory_ids
        ],
    )


def record_index_usage(
    connection: Connection,
    *,
    tenant_id: TenantId,
    repository_id: RepositoryId,
    task_id: TaskId,
    index_version_id: IndexVersionId,
    index_artifact_id: ArtifactId,
    used_at: datetime,
) -> None:
    connection.execute(
        insert(task_index_usages)
        .values(
            tenant_id=tenant_id.root,
            repository_id=repository_id.root,
            task_id=task_id.root,
            index_version_id=index_version_id.root,
            index_artifact_id=index_artifact_id.root,
            used_at=used_at,
        )
        .on_conflict_do_nothing()
    )


def tasks_affected_by_memory(
    connection: Connection, *, tenant_id: TenantId, memory_id: MemoryId
) -> tuple[TaskId, ...]:
    rows = connection.execute(
        select(task_memory_usages.c.task_id).where(
            task_memory_usages.c.tenant_id == tenant_id.root,
            task_memory_usages.c.memory_id == memory_id.root,
        )
    )
    return tuple(TaskId(row.task_id) for row in rows)


def tasks_using_index(
    connection: Connection, *, tenant_id: TenantId, index_version_id: IndexVersionId
) -> tuple[TaskId, ...]:
    rows = connection.execute(
        select(task_index_usages.c.task_id).where(
            task_index_usages.c.tenant_id == tenant_id.root,
            task_index_usages.c.index_version_id == index_version_id.root,
        )
    )
    return tuple(TaskId(row.task_id) for row in rows)
