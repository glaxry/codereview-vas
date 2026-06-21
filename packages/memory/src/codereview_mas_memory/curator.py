"""Verified-only memory curation, invalidation and conflict resolution."""

import hashlib
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from codereview_mas_contracts.common import ArtifactRef
from codereview_mas_contracts.domain import ConflictSet
from codereview_mas_contracts.enums import (
    ConflictStatus,
    IssueStatus,
    MemoryChangeKind,
    MemoryLifecycleState,
    MemorySourceKind,
    MemoryVerificationStatus,
)
from codereview_mas_contracts.ids import (
    ConflictSetId,
    MemoryId,
    RepositoryId,
    SupersedesEdgeId,
    TenantId,
)
from codereview_mas_contracts.phase4 import (
    EpisodicCase,
    ProceduralPolicy,
    SemanticFact,
    SupersedesEdge,
)

MemoryObject = SemanticFact | EpisodicCase | ProceduralPolicy


class MemoryWriteDenied(ValueError):
    """A candidate failed the verified-only or tenant boundary."""


class MemoryConflictError(ValueError):
    """A conflict or supersedes operation violates the auditable DAG."""


@dataclass(frozen=True)
class WriteResult:
    memory: MemoryObject
    conflict: ConflictSet | None
    duplicate: bool


def _stable_uuid4(value: str) -> UUID:
    raw = bytearray(hashlib.sha256(value.encode("utf-8")).digest()[:16])
    return UUID(bytes=bytes(raw), version=4)


def _subject_digest(subject: str) -> str:
    return "sha256:" + hashlib.sha256(subject.encode("utf-8")).hexdigest()


class MemoryCurator:
    """Deterministic in-process domain service; persistence is an outer adapter."""

    def __init__(self) -> None:
        self._memories: dict[UUID, MemoryObject] = {}
        self._conflicts: dict[UUID, ConflictSet] = {}
        self._edges: dict[UUID, SupersedesEdge] = {}

    @property
    def memories(self) -> tuple[MemoryObject, ...]:
        return tuple(self._memories.values())

    @property
    def conflicts(self) -> tuple[ConflictSet, ...]:
        return tuple(self._conflicts.values())

    @property
    def supersedes_edges(self) -> tuple[SupersedesEdge, ...]:
        return tuple(self._edges.values())

    def write(
        self,
        memory: MemoryObject,
        *,
        tenant_id: TenantId,
        repository_id: RepositoryId,
        issue_status: IssueStatus | None = None,
        contradicts: tuple[MemoryId, ...] = (),
    ) -> WriteResult:
        if memory.tenant_id != tenant_id or memory.repository_id != repository_id:
            raise MemoryWriteDenied("memory scope does not match the requested tenant/repository")
        if memory.verification.status is not MemoryVerificationStatus.VERIFIED:
            raise MemoryWriteDenied("long-term memory requires verified evidence")
        prohibited = {
            MemorySourceKind.MODEL_HYPOTHESIS,
            MemorySourceKind.REJECTED_ISSUE,
            MemorySourceKind.RAW_AGENT_LOG,
            MemorySourceKind.RAW_PROMPT,
        }
        if memory.verification.source_kind in prohibited:
            raise MemoryWriteDenied(
                "unverified model, rejected Issue, log or Prompt cannot be stored"
            )
        if issue_status in {IssueStatus.HYPOTHESIS, IssueStatus.REJECTED}:
            raise MemoryWriteDenied("hypothesis and rejected Issues cannot enter long-term memory")

        key = memory.memory_id.root
        existing = self._memories.get(key)
        if existing is not None:
            if existing != memory:
                raise MemoryWriteDenied("memory_id is already bound to different content")
            return WriteResult(memory=existing, conflict=None, duplicate=True)

        contradicted = tuple(
            self._require_memory(item, tenant_id, repository_id) for item in contradicts
        )
        if contradicted:
            new_subjects = set(memory.subject_fingerprints)
            if not any(
                new_subjects.intersection(item.subject_fingerprints) for item in contradicted
            ):
                raise MemoryConflictError("contradictory memories must share a subject")
            memory = memory.model_copy(update={"freshness": MemoryLifecycleState.CONFLICTED})
            for item in contradicted:
                self._memories[item.memory_id.root] = item.model_copy(
                    update={"freshness": MemoryLifecycleState.CONFLICTED}
                )

        self._memories[key] = memory
        conflict = self._create_conflict(memory, contradicted) if contradicted else None
        return WriteResult(memory=memory, conflict=conflict, duplicate=False)

    def invalidate(
        self,
        memory_id: MemoryId,
        *,
        tenant_id: TenantId,
        repository_id: RepositoryId,
        change: MemoryChangeKind,
        changed_at: datetime,
        last_valid_commit: str | None = None,
        contradicts: tuple[MemoryId, ...] = (),
    ) -> MemoryObject:
        memory = self._require_memory(memory_id, tenant_id, repository_id)
        target = {
            MemoryChangeKind.UNCHANGED: MemoryLifecycleState.CURRENT,
            MemoryChangeKind.COMPATIBLE_CHANGE: MemoryLifecycleState.NEEDS_REVALIDATION,
            MemoryChangeKind.DELETED: MemoryLifecycleState.STALE,
            MemoryChangeKind.CONTRACT_CHANGED: MemoryLifecycleState.STALE,
            MemoryChangeKind.CONTRADICTORY_EVIDENCE: MemoryLifecycleState.CONFLICTED,
        }[change]
        updates: dict[str, object] = {"freshness": target}
        if target is MemoryLifecycleState.STALE:
            if last_valid_commit is None:
                raise MemoryConflictError("stale transition requires the last valid commit")
            updates["validity"] = memory.validity.model_copy(
                update={"valid_to_commit": last_valid_commit}
            )
        updated = memory.model_copy(update=updates)
        self._memories[memory_id.root] = updated
        if change is MemoryChangeKind.CONTRADICTORY_EVIDENCE:
            others = tuple(
                self._require_memory(item, tenant_id, repository_id) for item in contradicts
            )
            if not others:
                raise MemoryConflictError("contradictory evidence requires conflicting memory IDs")
            self._create_conflict(updated, others)
        _ = changed_at  # caller persists the audit timestamp; domain result is deterministic.
        return updated

    def resolve_conflict(
        self,
        conflict_set_id: ConflictSetId,
        *,
        selected_memory_id: MemoryId,
        actor_identity: str,
        reason: str,
        source_artifact: ArtifactRef,
        resolved_at: datetime,
        supersede: tuple[MemoryId, ...],
    ) -> ConflictSet:
        conflict = self._conflicts.get(conflict_set_id.root)
        if conflict is None:
            raise MemoryConflictError("unknown conflict set")
        if conflict.status is ConflictStatus.RESOLVED:
            raise MemoryConflictError("conflict set is already resolved")
        if selected_memory_id not in conflict.memory_ids:
            raise MemoryConflictError("selected memory must belong to the conflict set")
        if source_artifact.tenant_id != conflict.tenant_id:
            raise MemoryConflictError("resolution artifact crosses the tenant boundary")
        selected = self._require_memory(
            selected_memory_id, conflict.tenant_id, conflict.repository_id
        )
        for old_id in supersede:
            if old_id not in conflict.memory_ids or old_id == selected_memory_id:
                raise MemoryConflictError("superseded memory must be another conflict member")
            edge = SupersedesEdge(
                edge_id=SupersedesEdgeId(
                    _stable_uuid4(f"{conflict_set_id}:{selected_memory_id}:{old_id}")
                ),
                tenant_id=conflict.tenant_id,
                repository_id=conflict.repository_id,
                superseding_memory_id=selected_memory_id,
                superseded_memory_id=old_id,
                actor_identity=actor_identity,
                reason=reason,
                source_artifact=source_artifact,
                created_at=resolved_at,
            )
            self.add_supersedes(edge)
            old = self._require_memory(old_id, conflict.tenant_id, conflict.repository_id)
            self._memories[old_id.root] = old.model_copy(
                update={"freshness": MemoryLifecycleState.STALE}
            )
        self._memories[selected_memory_id.root] = selected.model_copy(
            update={"freshness": MemoryLifecycleState.CURRENT}
        )
        resolved = conflict.model_copy(
            update={
                "status": ConflictStatus.RESOLVED,
                "resolution_memory_id": selected_memory_id,
                "resolved_at": resolved_at,
                "resolution_actor": actor_identity,
                "resolution_reason": reason,
                "resolution_source_artifact": source_artifact,
            }
        )
        resolved = ConflictSet.model_validate(resolved.model_dump())
        self._conflicts[conflict_set_id.root] = resolved
        return resolved

    def add_supersedes(self, edge: SupersedesEdge) -> None:
        self._require_memory(edge.superseding_memory_id, edge.tenant_id, edge.repository_id)
        self._require_memory(edge.superseded_memory_id, edge.tenant_id, edge.repository_id)
        self._add_edge(edge)

    def _require_memory(
        self, memory_id: MemoryId, tenant_id: TenantId, repository_id: RepositoryId
    ) -> MemoryObject:
        memory = self._memories.get(memory_id.root)
        if memory is None:
            raise MemoryWriteDenied("unknown memory")
        if memory.tenant_id != tenant_id or memory.repository_id != repository_id:
            raise MemoryWriteDenied("memory lookup crosses tenant/repository boundary")
        return memory

    def _create_conflict(
        self, memory: MemoryObject, contradicted: tuple[MemoryObject, ...]
    ) -> ConflictSet:
        subject = next(
            subject
            for subject in memory.subject_fingerprints
            if any(subject in item.subject_fingerprints for item in contradicted)
        )
        ids_list: list[MemoryId] = []
        seen: set[UUID] = set()
        for memory_id in (memory.memory_id, *(item.memory_id for item in contradicted)):
            if memory_id.root not in seen:
                seen.add(memory_id.root)
                ids_list.append(memory_id)
        ids = tuple(ids_list)
        conflict = ConflictSet(
            conflict_set_id=ConflictSetId(
                _stable_uuid4("conflict:" + ":".join(sorted(str(item) for item in ids)))
            ),
            tenant_id=memory.tenant_id,
            repository_id=memory.repository_id,
            subject_fingerprint=_subject_digest(subject),
            memory_ids=ids,
            status=ConflictStatus.OPEN,
        )
        self._conflicts[conflict.conflict_set_id.root] = conflict
        return conflict

    def _add_edge(self, edge: SupersedesEdge) -> None:
        graph: dict[UUID, set[UUID]] = {}
        for existing in (*self._edges.values(), edge):
            graph.setdefault(existing.superseding_memory_id.root, set()).add(
                existing.superseded_memory_id.root
            )

        def reaches(start: UUID, target: UUID, seen: set[UUID]) -> bool:
            if start == target:
                return True
            if start in seen:
                return False
            seen.add(start)
            return any(reaches(item, target, seen) for item in graph.get(start, set()))

        if reaches(edge.superseded_memory_id.root, edge.superseding_memory_id.root, set()):
            raise MemoryConflictError("supersedes chain must be acyclic")
        self._edges[edge.edge_id.root] = edge
