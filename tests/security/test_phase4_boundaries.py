import pytest
from codereview_mas_contracts.enums import IssueStatus, MemoryLifecycleState, MemorySourceKind
from codereview_mas_contracts.ids import TenantId
from codereview_mas_memory import MemoryCurator, MemoryRetriever, MemoryWriteDenied

from tools.sample_contracts import HEAD_SHA, SEMANTIC_FACT


def test_raw_prompt_and_cross_tenant_memory_are_rejected() -> None:
    raw_prompt = SEMANTIC_FACT.model_copy(
        update={
            "verification": SEMANTIC_FACT.verification.model_copy(
                update={"source_kind": MemorySourceKind.RAW_PROMPT}
            )
        }
    )
    curator = MemoryCurator()
    with pytest.raises(MemoryWriteDenied):
        curator.write(
            raw_prompt,
            tenant_id=raw_prompt.tenant_id,
            repository_id=raw_prompt.repository_id,
        )
    with pytest.raises(MemoryWriteDenied):
        curator.write(
            SEMANTIC_FACT,
            tenant_id=TenantId.new(),
            repository_id=SEMANTIC_FACT.repository_id,
            issue_status=IssueStatus.ACCEPTED,
        )


def test_stale_and_conflicted_memory_never_reach_prompt_selection() -> None:
    retriever = MemoryRetriever()
    stale = SEMANTIC_FACT.model_copy(update={"freshness": MemoryLifecycleState.STALE})
    conflicted = SEMANTIC_FACT.model_copy(update={"freshness": MemoryLifecycleState.CONFLICTED})
    hits = retriever.retrieve(
        (stale, conflicted),
        tenant_id=SEMANTIC_FACT.tenant_id,
        repository_id=SEMANTIC_FACT.repository_id,
        branch_scope="main",
        commit_sha=HEAD_SHA,
        symbols=frozenset(),
        query="authentication",
        is_ancestor=lambda left, right: left == right,
        open_conflict_memory_ids=frozenset({conflicted.memory_id.root}),
    )
    assert hits == ()
