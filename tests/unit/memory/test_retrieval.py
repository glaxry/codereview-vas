from codereview_mas_contracts.enums import MemoryLifecycleState
from codereview_mas_contracts.ids import MemoryId, RepositoryId, TaskId, TenantId
from codereview_mas_contracts.phase4 import SemanticFact
from codereview_mas_memory import MemoryRetriever, UsageTrace

from tools.sample_contracts import HEAD_SHA, SEMANTIC_FACT


def _fact(
    number: int, statement: str, *, subject: str = "symbol:src/auth.py::verify"
) -> SemanticFact:
    return SEMANTIC_FACT.model_copy(
        update={
            "memory_id": MemoryId.new(),
            "statement": statement,
            "subject_fingerprints": (subject,),
            "confidence": 1.0,
        }
    )


def test_hard_filters_run_before_lexical_and_vector_ranking() -> None:
    current = _fact(1, "Empty authentication token validation regression")
    stale = _fact(2, "Empty authentication token", subject="symbol:other").model_copy(
        update={"freshness": MemoryLifecycleState.STALE}
    )
    other_tenant = _fact(3, "Empty authentication token").model_copy(
        update={"tenant_id": TenantId.new()}
    )
    retriever = MemoryRetriever()
    retriever.rebuild_vectors(((current.memory_id, (1.0, 0.0)), (stale.memory_id, (1.0, 0.0))))
    hits = retriever.retrieve(
        (current, stale, other_tenant),
        tenant_id=current.tenant_id,
        repository_id=current.repository_id,
        branch_scope="main",
        commit_sha=HEAD_SHA,
        symbols=frozenset({"symbol:src/auth.py::verify"}),
        query="authentication token",
        is_ancestor=lambda left, right: left == right,
        open_conflict_memory_ids=frozenset(),
        query_vector=(1.0, 0.0),
        top_k=10,
    )
    assert [hit.memory.memory_id for hit in hits] == [current.memory_id]


def test_open_conflict_is_zero_tolerance_excluded() -> None:
    fact = _fact(1, "Authentication fact")
    hits = MemoryRetriever().retrieve(
        (fact,),
        tenant_id=fact.tenant_id,
        repository_id=fact.repository_id,
        branch_scope="main",
        commit_sha=HEAD_SHA,
        symbols=frozenset(),
        query="authentication",
        is_ancestor=lambda left, right: left == right,
        open_conflict_memory_ids=frozenset({fact.memory_id.root}),
    )
    assert hits == ()


def test_usage_trace_supports_memory_and_index_impact_queries() -> None:
    retriever = MemoryRetriever()
    fact = _fact(1, "Authentication fact")
    trace = UsageTrace(
        tenant_id=fact.tenant_id,
        repository_id=fact.repository_id,
        task_id=TaskId.new(),
        memory_ids=(fact.memory_id,),
        index_artifact_hash="sha256:" + "1" * 64,
    )
    retriever.record_usage(trace)
    retriever.record_usage(trace)
    assert retriever.tasks_affected_by_memory(
        fact.memory_id, tenant_id=fact.tenant_id, repository_id=fact.repository_id
    ) == (trace.task_id,)
    assert retriever.tasks_using_index(
        trace.index_artifact_hash,
        tenant_id=fact.tenant_id,
        repository_id=fact.repository_id,
    ) == (trace.task_id,)
    assert (
        retriever.tasks_affected_by_memory(
            fact.memory_id, tenant_id=TenantId.new(), repository_id=RepositoryId.new()
        )
        == ()
    )
