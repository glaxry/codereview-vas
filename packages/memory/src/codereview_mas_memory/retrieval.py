"""Hard-filtered memory retrieval with rebuildable lexical/vector ranking."""

import math
import re
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from uuid import UUID

from codereview_mas_contracts.enums import ConflictStatus, MemoryLifecycleState
from codereview_mas_contracts.ids import MemoryId, RepositoryId, TaskId, TenantId
from codereview_mas_contracts.phase4 import ProceduralPolicy, SemanticFact

from .curator import MemoryObject

_TOKEN = re.compile(r"[A-Za-z_][A-Za-z0-9_]{1,63}")


@dataclass(frozen=True)
class RetrievalHit:
    memory: MemoryObject
    bm25_score: float
    vector_score: float
    score: float


@dataclass(frozen=True)
class UsageTrace:
    tenant_id: TenantId
    repository_id: RepositoryId
    task_id: TaskId
    memory_ids: tuple[MemoryId, ...]
    index_artifact_hash: str


class MemoryRetriever:
    def __init__(self) -> None:
        self._vectors: dict[UUID, tuple[float, ...]] = {}
        self._usages: list[UsageTrace] = []

    def rebuild_vectors(self, vectors: Iterable[tuple[MemoryId, tuple[float, ...]]]) -> None:
        entries = tuple(vectors)
        dimensions = {len(vector) for _, vector in entries}
        if len(dimensions) > 1 or (dimensions and next(iter(dimensions)) == 0):
            raise ValueError("all derived vectors must have one non-zero dimension")
        self._vectors = {memory_id.root: vector for memory_id, vector in entries}

    def retrieve(
        self,
        memories: Iterable[MemoryObject],
        *,
        tenant_id: TenantId,
        repository_id: RepositoryId,
        branch_scope: str,
        commit_sha: str,
        symbols: frozenset[str],
        query: str,
        is_ancestor: Callable[[str, str], bool],
        open_conflict_memory_ids: frozenset[UUID],
        query_vector: tuple[float, ...] | None = None,
        top_k: int = 10,
    ) -> tuple[RetrievalHit, ...]:
        if top_k < 1 or top_k > 100:
            raise ValueError("top_k must be between 1 and 100")
        candidates = [
            memory
            for memory in memories
            if self._eligible(
                memory,
                tenant_id=tenant_id,
                repository_id=repository_id,
                branch_scope=branch_scope,
                commit_sha=commit_sha,
                symbols=symbols,
                is_ancestor=is_ancestor,
                open_conflict_memory_ids=open_conflict_memory_ids,
            )
        ]
        lexical = _bm25(query, [memory.statement for memory in candidates])
        hits: list[RetrievalHit] = []
        for index, memory in enumerate(candidates):
            vector_score = 0.0
            vector = self._vectors.get(memory.memory_id.root)
            if query_vector is not None and vector is not None:
                vector_score = _cosine(query_vector, vector)
            verification_weight = 1.0
            type_weight = 1.0 if isinstance(memory, SemanticFact | ProceduralPolicy) else 0.95
            score = (0.75 * lexical[index] + 0.25 * max(vector_score, 0.0)) * (
                verification_weight * type_weight * memory.confidence
            )
            hits.append(RetrievalHit(memory, lexical[index], vector_score, score))
        return tuple(
            sorted(hits, key=lambda item: (-item.score, str(item.memory.memory_id)))[:top_k]
        )

    def record_usage(self, trace: UsageTrace) -> None:
        if trace not in self._usages:
            self._usages.append(trace)

    def tasks_affected_by_memory(
        self, memory_id: MemoryId, *, tenant_id: TenantId, repository_id: RepositoryId
    ) -> tuple[TaskId, ...]:
        return tuple(
            trace.task_id
            for trace in self._usages
            if trace.tenant_id == tenant_id
            and trace.repository_id == repository_id
            and memory_id in trace.memory_ids
        )

    def tasks_using_index(
        self, index_artifact_hash: str, *, tenant_id: TenantId, repository_id: RepositoryId
    ) -> tuple[TaskId, ...]:
        return tuple(
            trace.task_id
            for trace in self._usages
            if trace.tenant_id == tenant_id
            and trace.repository_id == repository_id
            and trace.index_artifact_hash == index_artifact_hash
        )

    @staticmethod
    def open_conflict_ids(conflicts: Iterable[object]) -> frozenset[UUID]:
        result: set[UUID] = set()
        for conflict in conflicts:
            status = getattr(conflict, "status", None)
            if status is ConflictStatus.OPEN:
                result.update(item.root for item in getattr(conflict, "memory_ids", ()))
        return frozenset(result)

    @staticmethod
    def _eligible(
        memory: MemoryObject,
        *,
        tenant_id: TenantId,
        repository_id: RepositoryId,
        branch_scope: str,
        commit_sha: str,
        symbols: frozenset[str],
        is_ancestor: Callable[[str, str], bool],
        open_conflict_memory_ids: frozenset[UUID],
    ) -> bool:
        if memory.tenant_id != tenant_id or memory.repository_id != repository_id:
            return False
        if memory.validity.branch_scope != branch_scope:
            return False
        if memory.freshness is not MemoryLifecycleState.CURRENT:
            return False
        if memory.memory_id.root in open_conflict_memory_ids:
            return False
        if not is_ancestor(memory.validity.valid_from_commit, commit_sha):
            return False
        valid_to = memory.validity.valid_to_commit
        if valid_to is not None and commit_sha != valid_to and is_ancestor(valid_to, commit_sha):
            return False
        if symbols and not symbols.intersection(memory.subject_fingerprints):
            return False
        return True


def _tokens(value: str) -> list[str]:
    return [match.group(0).lower() for match in _TOKEN.finditer(value)]


def _bm25(query: str, documents: Sequence[str]) -> tuple[float, ...]:
    if not documents:
        return ()
    query_terms = set(_tokens(query))
    tokenized = [_tokens(document) for document in documents]
    average_length = sum(len(document) for document in tokenized) / len(tokenized) or 1.0
    frequencies = Counter(term for term in query_terms for doc in tokenized if term in doc)
    scores: list[float] = []
    for document in tokenized:
        counts = Counter(document)
        score = 0.0
        for term in query_terms:
            document_frequency = frequencies[term]
            inverse = math.log(
                1 + (len(documents) - document_frequency + 0.5) / (document_frequency + 0.5)
            )
            frequency = counts[term]
            denominator = frequency + 1.2 * (0.25 + 0.75 * len(document) / average_length)
            if denominator:
                score += inverse * frequency * 2.2 / denominator
        scores.append(score)
    maximum = max(scores, default=0.0)
    return tuple(score / maximum if maximum else 0.0 for score in scores)


def _cosine(left: tuple[float, ...], right: tuple[float, ...]) -> float:
    if len(left) != len(right) or not left:
        raise ValueError("query and stored vectors must have the same non-zero dimension")
    numerator = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    return numerator / (left_norm * right_norm) if left_norm and right_norm else 0.0
